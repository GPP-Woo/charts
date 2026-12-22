# /// script
# requires-python = ">=3.12"
# dependencies = ["pytest", "pyyaml"]
# ///
"""
`nginx.reuseLimits` of the GPP-publicatiebank chart, against the nginx image the chart pins.

Run with `uv run tests/test_publicatiebank_reuse_limits.py`. Needs docker on Linux.

With n requests in progress, nginx admits a request iff n is below the threshold of its
priority. So one check per (state, priority) covers every sequence of requests.
"""

from __future__ import annotations

import json
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal

import pytest
import yaml

type JSON = None | bool | int | float | str | list[JSON] | dict[str, JSON]
type Priority = Literal["regular", "keyed", "anonymous"]
type State = tuple[int, int, int]
"Requests in progress: regular, keyed, anonymous."

CHART: Final = Path(__file__).parent.parent / "charts" / "GPP-publicatiebank"
HELM: Final = "alpine/helm:3.19.0"
WEB: Final = "gpp-publicatiebank"

THREADS: Final = 6
KEYED: Final = 4
ANONYMOUS: Final = 2
THRESHOLD: Final[dict[Priority, float]] = {
    "regular": float("inf"),
    "keyed": KEYED,
    "anonymous": ANONYMOUS,
}
ENABLED: Final[dict[str, str]] = {
    "nginx.reuseLimits.enabled": "true",
    "nginx.reuseLimits.dryRun": "false",
    "settings.uwsgi.processes": "2",
    "settings.uwsgi.threads": "3",
}

REQUEST: Final[dict[Priority, tuple[str, str]]] = {
    "regular": ("/api/v2/publicaties", "Token app"),
    "keyed": ("/hergebruik/api/v1/publicaties", "Token abc"),
    "anonymous": ("/hergebruik/api/v1/publicaties", ""),
}

# Anonymous requests start first, then keyed, then regular: every state nginx can be in.
STATES: Final[list[State]] = [
    (regular, keyed, anonymous)
    for anonymous in range(ANONYMOUS + 1)
    for keyed in range(KEYED - anonymous + 1)
    for regular in range(THREADS - keyed - anonymous + 1)
]


# --- helm


@pytest.fixture(scope="session")
def chart(tmp_path_factory: pytest.TempPathFactory) -> Path:
    "The chart without its redis dependency, which would have to be downloaded."
    path = tmp_path_factory.mktemp("chart") / "chart"
    shutil.copytree(CHART, path, ignore=shutil.ignore_patterns("charts", "Chart.lock"))
    metadata: dict[str, JSON] = yaml.safe_load((path / "Chart.yaml").read_text())
    del metadata["dependencies"]
    (path / "Chart.yaml").write_text(yaml.safe_dump(metadata))
    return path


def helm(chart: Path, values: dict[str, str]) -> subprocess.CompletedProcess[str]:
    values = {"tags.redis": "false", "flower.enabled": "false"} | values
    sets = [arg for key, value in values.items() for arg in ("--set", f"{key}={value}")]
    return subprocess.run(
        ["docker", "run", "--rm", "-v", f"{chart}:/chart:ro", HELM]
        + ["template", WEB, "/chart", "--namespace", "test", *sets],
        capture_output=True,
        text=True,
        timeout=60,
    )


def render(chart: Path, values: dict[str, str]) -> dict[tuple[str, str], dict[str, JSON]]:
    result = helm(chart, values)
    assert result.returncode == 0, result.stderr
    return {
        (doc["kind"], doc["metadata"]["name"]): doc
        for doc in yaml.safe_load_all(result.stdout)
        if doc
    }


def nginx_config(chart: Path, values: dict[str, str]) -> dict[str, str]:
    data = render(chart, values)["ConfigMap", f"{WEB}-nginx"]["data"]
    assert isinstance(data, dict)
    return {name: str(content) for name, content in data.items()}


# --- a web pod that holds requests, behind nginx


@dataclass
class Web:
    "Answers a request at once, or with `X-Hold` only after `release`."

    server: socket.socket = field(
        default_factory=lambda: socket.create_server(("0.0.0.0", 0), backlog=64)
    )
    held: queue.Queue[socket.socket] = field(default_factory=queue.Queue)
    port: int = field(init=False)

    def __post_init__(self) -> None:
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            connection, _ = self.server.accept()
            head = b""
            while b"\r\n\r\n" not in head and (chunk := connection.recv(65536)):
                head += chunk
            if b"x-hold:" in head.lower():
                self.held.put(connection)
            elif head:
                self.answer(connection)

    @staticmethod
    def answer(connection: socket.socket) -> None:
        connection.sendall(
            b"HTTP/1.1 200 OK\r\nX-Hergebruik-Sleutel: 42\r\n"
            b"Content-Length: 3\r\nConnection: close\r\n\r\nok\n"
        )
        connection.close()


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict[str, str]


@dataclass(frozen=True)
class Nginx:
    container: str
    port: int
    web: Web

    def send(self, path: str, authorization: str, *extra: str) -> socket.socket:
        connection = socket.create_connection(("127.0.0.1", self.port), timeout=10)
        lines = [f"GET {path} HTTP/1.1", "Host: localhost", "Connection: close", *extra]
        if authorization:
            lines.append(f"Authorization: {authorization}")
        connection.sendall("\r\n".join([*lines, "", ""]).encode("latin-1"))
        return connection

    @staticmethod
    def receive(connection: socket.socket) -> Response:
        # Until end of file: nginx closes the connection after it uncounted the request.
        data = b""
        while chunk := connection.recv(65536):
            data += chunk
        connection.close()
        status, *lines = data.partition(b"\r\n\r\n")[0].decode("latin-1").split("\r\n")
        headers = (line.split(": ", 1) for line in lines)
        return Response(
            int(status.split()[1]), {name.lower(): value for name, value in headers}
        )

    def get(self, priority: Priority) -> Response:
        return self.receive(self.send(*REQUEST[priority]))

    @contextmanager
    def in_progress(self, state: State) -> Iterator[None]:
        regular, keyed, anonymous = state
        counts: dict[Priority, int] = {
            "anonymous": anonymous,
            "keyed": keyed,
            "regular": regular,
        }
        order: list[Priority] = [
            priority for priority, n in counts.items() for _ in range(n)
        ]
        clients: list[socket.socket] = []
        backends: list[socket.socket] = []
        try:
            for priority in order:
                clients.append(self.send(*REQUEST[priority], "X-Hold: 1"))
                backends.append(self.web.held.get(timeout=5))
            yield
        finally:
            for backend in backends:
                self.web.answer(backend)
            for client in clients:
                self.receive(client)

    def log(self) -> str:
        result = subprocess.run(
            ["docker", "logs", self.container],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=True,
        )
        return result.stdout


@contextmanager
def run_nginx(chart: Path, directory: Path, values: dict[str, str]) -> Iterator[Nginx]:
    web = Web()
    for name, content in nginx_config(
        chart, ENABLED | {"service.port": str(web.port)} | values
    ).items():
        (directory / name).write_text(content)
    directory.chmod(0o755)
    image = yaml.safe_load((CHART / "values.yaml").read_text())["nginx"]["image"]
    container = subprocess.run(
        ["docker", "run", "-d", "-p", "127.0.0.1::8080"]
        + ["--add-host", f"{WEB}.test:host-gateway"]
        + ["-v", f"{directory}:/etc/nginx/conf.d:ro"]
        + [f"{image['repository']}:{image['tag']}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    try:
        address = subprocess.run(
            ["docker", "port", container, "8080"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()[0]
        nginx = Nginx(container, int(address.rpartition(":")[2]), web)
        for _ in range(100):
            try:
                if nginx.receive(nginx.send("/_health/", "")).status == 200:
                    break
            except (OSError, IndexError):
                pass
            time.sleep(0.1)
        else:
            pytest.fail(f"nginx did not start:\n{nginx.log()}")
        yield nginx
    finally:
        subprocess.run(["docker", "rm", "-f", container], capture_output=True)


@pytest.fixture(scope="session")
def nginx(chart: Path, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Nginx]:
    with run_nginx(chart, tmp_path_factory.mktemp("enforce"), {}) as nginx:
        yield nginx


@pytest.fixture(scope="session")
def dry_nginx(chart: Path, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Nginx]:
    values = {"nginx.reuseLimits.dryRun": "true"}
    with run_nginx(chart, tmp_path_factory.mktemp("dry"), values) as nginx:
        yield nginx


# --- admission


@pytest.mark.parametrize("priority", THRESHOLD)
@pytest.mark.parametrize("state", STATES, ids=str)
def test_admitted_iff_in_progress_below_threshold(
    nginx: Nginx, state: State, priority: Priority
) -> None:
    with nginx.in_progress(state):
        response = nginx.get(priority)

    if sum(state) < THRESHOLD[priority]:
        assert (response.status, response.headers.get("retry-after")) == (200, None)
    else:
        assert (response.status, response.headers.get("retry-after")) == (503, "10")


def test_finished_request_frees_one_place(nginx: Nginx) -> None:
    with nginx.in_progress((1, 0, 0)):
        with nginx.in_progress((ANONYMOUS - 1, 0, 0)):
            assert nginx.get("anonymous").status == 503
        assert nginx.get("anonymous").status == 200


def test_file_parts_count_as_regular_use(nginx: Nginx) -> None:
    "They have a location of their own, so they need a counter of their own."
    uuid = "00000000-0000-4000-8000-000000000000"
    path = f"/api/v2/documenten/{uuid}/bestandsdelen/{uuid}"
    clients = [nginx.send(path, "Token app", "X-Hold: 1") for _ in range(THREADS)]
    backends = [nginx.web.held.get(timeout=5) for _ in clients]
    keyed = nginx.get("keyed")
    for backend in backends:
        nginx.web.answer(backend)

    assert keyed.status == 503
    assert [nginx.receive(client).status for client in clients] == [200] * THREADS


@pytest.mark.parametrize(
    ("authorization", "status"),
    [("", 503), (" \t ", 503), ("Token abc", 200), ("Bearer junk", 200)],
)
def test_only_a_blank_header_is_anonymous(
    nginx: Nginx, authorization: str, status: int
) -> None:
    with nginx.in_progress((ANONYMOUS, 0, 0)):
        client = nginx.send(REQUEST["keyed"][0], authorization)
        assert nginx.receive(client).status == status


@pytest.mark.parametrize("priority", ["keyed", "anonymous"])
@pytest.mark.parametrize("chunked", [False, True])
def test_reuse_refuses_uploads(nginx: Nginx, priority: Priority, chunked: bool) -> None:
    """
    nginx writes a body to disk before the app sees the request.

    It checks a declared length in the first location, a chunked body in the last one.
    """
    header = "Transfer-Encoding: chunked" if chunked else "Content-Length: 2048"
    client = nginx.send(*REQUEST[priority], header)
    client.sendall(b"800\r\n" + b"x" * 2048 + b"\r\n0\r\n\r\n" if chunked else b"x" * 2048)

    assert nginx.receive(client).status == 413


# --- dry run and log


def reuse_lines(nginx: Nginx) -> list[str]:
    return [line for line in nginx.log().splitlines() if "/hergebruik/" in line]


def reuse_log(nginx: Nginx, skip: int) -> list[dict[str, JSON]]:
    "Fails on a line in the error log, which has the client's IP address: it isn't JSON."
    return [json.loads(line) for line in reuse_lines(nginx)[skip:]]


def test_dry_run_only_logs(dry_nginx: Nginx) -> None:
    before = len(reuse_lines(dry_nginx))
    with dry_nginx.in_progress((KEYED - 1, 0, 0)):
        responses = [dry_nginx.get("keyed"), dry_nginx.get("anonymous")]

    assert [(r.status, r.headers.get("retry-after")) for r in responses] == [
        (200, None),
        (200, None),
    ]
    assert [(e["priority"], e["limit"]) for e in reuse_log(dry_nginx, before)] == [
        ("2", "PASSED"),
        ("3", "REJECTED_DRY_RUN"),
    ]


@pytest.mark.parametrize(("priority", "number"), [("keyed", "2"), ("anonymous", "3")])
def test_log_has_key_and_bytes_but_no_ip_address(
    nginx: Nginx, priority: Priority, number: str
) -> None:
    before = len(reuse_lines(nginx))
    admitted = nginx.get(priority)
    with nginx.in_progress((KEYED, 0, 0)):
        nginx.get(priority)

    assert "x-hergebruik-sleutel" not in admitted.headers
    first, second = reuse_log(nginx, before)
    # exactly these fields: none of them is an IP address
    assert first == {
        "time": first["time"],
        "priority": number,
        "key": "42",
        "limit": "PASSED",
        "status": 200,
        "bytes": 3,
        "request": "GET /hergebruik/api/v1/publicaties HTTP/1.1",
    }
    assert (second["key"], second["limit"], second["status"]) == ("", "REJECTED", 503)


# --- rendering


@pytest.mark.parametrize(
    ("values", "keyed", "anonymous"),
    [
        ({}, 4, 2),
        ({"replicaCount": "2"}, 10, 8),
        ({"replicaCount": "2", "nginx.reuseLimits.threadsLeftFree.withKey": "3"}, 9, 8),
        ({"nginx.reuseLimits.threadsLeftFree.anonymous": "5"}, 4, 1),
        # replicaCount is ignored with autoscaling
        (
            {
                "autoscaling.enabled": "true",
                "autoscaling.minReplicas": "3",
                "replicaCount": "2",
            },
            16,
            14,
        ),
    ],
)
def test_thresholds_follow_from_threads(
    chart: Path, values: dict[str, str], keyed: int, anonymous: int
) -> None:
    config = nginx_config(chart, ENABLED | values)["default.conf"]

    limits = [line.split()[2] for line in config.splitlines() if "limit_conn inflight" in line]
    assert limits == [f"{keyed};", f"{anonymous};", "10000;", "10000;"]


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"nginx.replicaCount": "2"}, "exactly one nginx pod"),
        ({"nginx.autoscaling.enabled": "true"}, "exactly one nginx pod"),
        ({"nginx.existingConfigmap": "mine"}, "existingConfigmap"),
        ({"settings.uwsgi.processes": ""}, "needs settings.uwsgi.processes"),
        ({"settings.uwsgi.threads": ""}, "needs settings.uwsgi.processes"),
        ({"nginx.reuseLimits.threadsLeftFree.anonymous": "6"}, "refuse all anonymous reuse"),
        ({"nginx.reuseLimits.threadsLeftFree.withKey": "-1"}, "can't be negative"),
        ({"nginx.reuseLimits.threadsLeftFree.anonymous": "1"}, "can't be lower than withKey"),
    ],
)
def test_refuses_values_that_break_the_limits(
    chart: Path, values: dict[str, str], message: str
) -> None:
    broken = helm(chart, ENABLED | values)
    assert broken.returncode != 0
    assert message in broken.stderr

    off = helm(chart, ENABLED | values | {"nginx.reuseLimits.enabled": "false"})
    assert off.returncode == 0, off.stderr


def test_network_policy_selects_web_and_admits_nginx(chart: Path) -> None:
    docs = render(chart, ENABLED)

    def pod_labels(name: str) -> JSON:
        return docs["Deployment", name]["spec"]["template"]["metadata"]["labels"]  # pyright: ignore

    spec = docs["NetworkPolicy", WEB]["spec"]
    assert spec == {
        "podSelector": {"matchLabels": pod_labels(WEB)},
        "policyTypes": ["Ingress"],
        "ingress": [
            {
                "from": [{"podSelector": {"matchLabels": pod_labels(f"{WEB}-nginx")}}],
                "ports": [{"port": 8000, "protocol": "TCP"}],
            }
        ],
    }


def test_app_accepts_the_hostname_of_every_service(chart: Path) -> None:
    "nginx passes the Host header on, so Django must accept its Service name too."
    docs = render(chart, {"settings.allowedHosts": "pb.example.nl"})
    services = {name for kind, name in docs if kind == "Service"}
    allowed = str(docs["ConfigMap", WEB]["data"]["ALLOWED_HOSTS"]).split(",")  # pyright: ignore

    assert services == {WEB, f"{WEB}-nginx"}
    assert set(allowed) == {"pb.example.nl", *services} | {f"{s}.test" for s in services}


def test_off_by_default(chart: Path) -> None:
    docs = render(chart, {})

    assert ("NetworkPolicy", WEB) not in docs
    assert "limit_conn" not in str(docs["ConfigMap", f"{WEB}-nginx"])


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, *sys.argv[1:]]))
