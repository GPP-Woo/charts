# Changelog

## 0.5.0 (2026-12-09)

First final release since 0.3.3; it replaces the 0.4.0-rc line, which gets no final
0.4.0. It ships GPP-publicatiebank 3.0, GPP-app 4.0 and Open Zaak 1.31, and every GPP
subchart in it is a final release.

| Component | 0.3.3 | 0.5.0 |
| --- | --- | --- |
| openzaak chart (Open Zaak image) | 1.13.1 (1.26.0) | 1.16.0 (`1.31.2`, set by the umbrella) |
| gpp-app chart (app) | 0.3.2 (3.1.0) | 0.5.0 (4.0.2) |
| gpp-publicatiebank chart (app) | 2.2.0 (2.1.0) | 3.0.0 (3.0.1) |
| gpp-burgerportaal chart (app) | 2.0.2 (5.0.0) | 2.1.0 (5.1.0) |
| gpp-zoeken chart (app) | 0.2.7 (2.2.0) | 0.4.0 (2.2.2) |
| Elasticsearch | 8.19.12 | 8.19.26 |
| nginx (Open Zaak, GPP-publicatiebank) | `stable` | `1.30.8` |
| Redis (all) | `8.0` | `8.2.13` |

Changes since 0.4.0-rc.8:

- Bumped GPP-zoeken to 0.4.0 ([#125]) (`appVersion` unchanged, 2.2.2): Elasticsearch 8.19.25 ->
  8.19.26, which fixes CVE-2026-114938 (Java4Shell). The `ES_JAVA_OPTS: "-XX:-UseBASE64Intrinsics"`
  mitigation from 0.4.0-rc.7 is removed again; ECK rolls the Elasticsearch pods once.
- Bumped GPP-publicatiebank to 3.0.0 ([#124]) (`appVersion` unchanged, 3.0.1): nginx 1.30.7 ->
  1.30.8 (CVE-2026-132779; the chart's plain-HTTP nginx is not affected).
- Bumped GPP-app to 0.5.0 ([#126]) and GPP-burgerportaal to 2.1.0 ([#127]): the final releases of
  0.5.0-rc.1 and 2.1.0-rc.2, without changes.
- Open Zaak's nginx `openzaak.nginx.image.tag` `1.30.7` -> `1.30.8@sha256:dbd5e3eb...`, the same as
  GPP-publicatiebank.
- Redis `8.0.6` -> `8.2.13@sha256:6958cfe3...` in every component: GPP-publicatiebank and
  GPP-zoeken through their subcharts, Open Zaak through `openzaak.redis.image.tag`. The 8.0 line
  no longer receives fixes; 8.2 is the oldest supported line. Every Redis in the stack runs
  without authentication, so the ACL fix in Redis' 2026-12-08 security release doesn't apply.
- Unchanged: the openzaak chart stays on 1.16.0 (1.16.1 is still a release candidate), so the
  `openzaak.image.tag: 1.31.2` override stays. The ECK operator (3.3.2) and eck-elasticsearch
  (0.18.2) charts are unchanged.
- Upgrade notes, from 0.3.x (details in the 0.4.0-rc entries below):
  - GPP-publicatiebank 3.0 is a major release with manual steps in GPP-publicatiebank and Open
    Zaak: document uploads fail until the Catalogi API is configured (0.4.0-rc.4). Move GPP-app
    to 4.0 only together with GPP-publicatiebank >= 3.0.1 (0.4.0-rc.8).
  - The openzaak chart needs an Open Zaak image >= 1.30.0 (0.4.0-rc.1). After the move to Open
    Zaak 1.31, run the read-only `detect_overwritten_documents` management command (0.4.0-rc.4).
  - A values file that pins a component's `image.tag` keeps that pin and overrides the versions
    above.
  - The GPP-zoeken index Job's pod template changes; under Argo CD see 0.4.0-rc.3.
  - Releases that override `gpp-zoeken.eck-elasticsearch.nodeSets` and added the
    `-XX:-UseBASE64Intrinsics` flag (0.4.0-rc.7) can drop it only after upgrading Elasticsearch
    to 8.19.26 or later. Keep the flag if `gpp-zoeken.eck-elasticsearch.version` pins an older version.
  - Redis data written by 8.2 can't be read by 8.0: rolling GPP-publicatiebank or GPP-zoeken back
    to an older chart means starting with an empty Redis. Open Zaak's Redis has no persistence.
- Upgrade notes, from 0.4.0-rc.8: no values changes to make. Every GPP pod rolls (the
  `helm.sh/chart` label changes), as do Redis, Open Zaak's nginx and Elasticsearch (new
  images); Open Zaak's other pods don't change.

[#124]: https://github.com/GPP-Woo/charts/pull/124
[#125]: https://github.com/GPP-Woo/charts/pull/125
[#126]: https://github.com/GPP-Woo/charts/pull/126
[#127]: https://github.com/GPP-Woo/charts/pull/127

## 0.4.0-rc.8 (2026-12-08)

- Bumped GPP-app to 0.5.0-rc.1 ([#121]) (`appVersion` 4.0.2, was 4.0.0-rc.0): the rechtsmiddel
  "anders/geen" for an inzageprocedure, owner checks when creating documents and uploading
  bestandsdelen, and .NET 10 (base OS Debian 12 -> Ubuntu 24.04; user and port unchanged).
  4.0.2 differs from 4.0.1 only in its documentation.
- Bumped GPP-publicatiebank to 3.0.0-rc.3 ([#122]) (`appVersion` 3.0.1, was 3.0.0): the
  rechtsmiddel `ander`, publications with an inzageprocedure are revoked on the day after the
  inspection period instead of on its last day, and Pillow 13.0.0 (security fixes). Two
  database migrations run on startup.
- Bumped GPP-burgerportaal to 2.1.0-rc.2 ([#120]) (`appVersion` 5.1.0, was 5.1.0-rc.1): .NET 10,
  Node 24, shows the rechtsmiddel "ander", and a PDF viewer fix.
- Upgrade notes:
  - GPP-app 4.0 requires GPP-publicatiebank >= 3.0.1: with 3.0.0, saving an inzageprocedure
    with the rechtsmiddel "anders/geen" fails. This release ships both; a release that
    overrides `gpp-publicatiebank.image.tag` must use 3.0.1 or later.

[#120]: https://github.com/GPP-Woo/charts/pull/120
[#121]: https://github.com/GPP-Woo/charts/pull/121
[#122]: https://github.com/GPP-Woo/charts/pull/122

## 0.4.0-rc.7 (2026-11-20)

- Security fix: Open Zaak's nginx `openzaak.nginx.image` `1.28.2` -> `1.30.7@sha256:18414dbd...`,
  which fixes the reported nginx vulnerability. The image moved from
  `nginxinc/nginx-unprivileged` (no longer updated) to `nginx/nginx-unprivileged`.
- Bumped GPP-publicatiebank to 3.0.0-rc.2 ([#114]) (`appVersion` unchanged, 3.0.0): the same nginx
  1.30.7 image from `nginx/nginx-unprivileged`.
- Bumped GPP-zoeken to 0.4.0-rc.3 ([#115]) (`appVersion` unchanged, 2.2.2): Elasticsearch 8.19.12 ->
  8.19.25, and the default nodeSet sets `ES_JAVA_OPTS: "-XX:-UseBASE64Intrinsics"`, Elastic's
  mitigation for CVE-2026-114938 (Java4Shell) until 8.19.26 ships the fix. Releases that
  override `gpp-zoeken.eck-elasticsearch.nodeSets` must add the flag themselves.
  Remove the `-XX:-UseBASE64Intrinsics` flag again with the upgrade to Elasticsearch
  8.19.26 or later, which fixes CVE-2026-114938; doing both in one release rolls the
  Elasticsearch pods only once.
- Upgrade notes:
  - As with any GPP-zoeken bump, the index Job's pod template changes (Argo CD: see
    0.4.0-rc.3).

[#114]: https://github.com/GPP-Woo/charts/pull/114
[#115]: https://github.com/GPP-Woo/charts/pull/115

## 0.4.0-rc.6 (2026-11-16)

- Open Zaak image `1.31.2` (`openzaak.image.tag`; was `1.31.1-perftest`), the upstream
  release. It fixes a 1.31.0 regression that failed Documenten API requests larger than
  2.5 MB (open-zaak#2631), and the broken autorisaties admin form (open-zaak#2623). The
  openzaak chart's `appVersion` is 1.31.1, so the override stays.
- Bumped openzaak to 1.16.0 (`appVersion` 1.31.1, was 1.30.0), the release of 1.16.0-rc.1.
  Apart from `appVersion` it is identical to rc.1, and the umbrella's image tag overrides
  `appVersion`: only the `helm.sh/chart` and `app.kubernetes.io/version` labels change.
- Pinned Open Zaak's nginx and Redis images by digest, the same refs as GPP-publicatiebank
  and GPP-zoeken: `openzaak.nginx.image.tag` `stable` -> `1.28.2@sha256:0b31859f...` and
  `openzaak.redis.image.tag` (was the subchart's `8.0`) -> `8.0.6@sha256:ae471bdc...`.
  Every nginx and Redis container in the stack now runs the same image.
- Bumped GPP-publicatiebank to 3.0.0-rc.1 ([#107]) (`appVersion` unchanged, 3.0.0): the nginx
  and Redis images are pinned by digest (`nginx-unprivileged:1.28.2`, `redis:8.0.6`)
  instead of the floating `stable` and `8.0` tags.
- Bumped GPP-burgerportaal to 2.1.0-rc.1 ([#111]) (`appVersion` 5.1.0-rc.1, was 5.1.0-rc.0), a
  security fix: the app hardens its ODRC proxy endpoints against parameter and route
  manipulation, and returns only an allowlisted set of upstream fields on some endpoints.
  The same fix ships for the 5.0 line as 5.0.1 (chart 2.0.3). No template or values
  changes.
- Bumped GPP-zoeken to 0.4.0-rc.2 ([#106]) (`appVersion` unchanged, 2.2.2): the worker
  `livenessProbe` targets the real Celery app (`woo_search.celery`) instead of
  `openforms.celery`, which crash-looped the worker with
  `gpp-zoeken.worker.livenessProbe.enabled: true`; Redis is pinned by digest
  (`redis:8.0.6`).
- Enabled the Celery worker livenessProbe of GPP-publicatiebank and GPP-zoeken
  (`gpp-publicatiebank.worker.livenessProbe.enabled` and
  `gpp-zoeken.worker.livenessProbe.enabled`, both `true`; the subcharts default to
  `false`). The probe runs `celery inspect active` against the worker's own node every 30 s,
  starting after 60 s, and restarts a worker that doesn't answer three times in a row. The
  command and timings come from the subcharts; set either value to `false` to opt out.
- Upgrade notes:
  - As with any GPP-zoeken bump, the index Job's pod template changes (Argo CD: see
    0.4.0-rc.3).
  - The probe expects the worker's default node name `celery@<hostname>`. A release that
    sets `CELERY_WORKER_QUEUE` or `CELERY_WORKER_NAME` through `extraEnvVars` must also
    override `worker.livenessProbe.exec`, or disable the probe.

[#107]: https://github.com/GPP-Woo/charts/pull/107
[#111]: https://github.com/GPP-Woo/charts/pull/111
[#106]: https://github.com/GPP-Woo/charts/pull/106

## 0.4.0-rc.5 (2026-10-28)

- Bumped GPP-zoeken to 0.4.0-rc.1 ([#104]) (`appVersion` 2.2.2, was 2.2.1), a security release: brotli
  1.2.1 (CVE-2026-111497), Django 5.2.18, urllib3 2.8.0 and tornado 6.6. No new or changed
  settings. As with any image bump, the index Job's pod template changes (Argo CD: see
  0.4.0-rc.3).

[#104]: https://github.com/GPP-Woo/charts/pull/104

## 0.4.0-rc.4 (2026-10-26)

Fourth release candidate of the 0.4.x line, now with GPP-publicatiebank 3.0.0 and Open
Zaak 1.31. Every GPP component runs its subchart's default image (`appVersion`); only Open
Zaak's image tag comes from the umbrella.

- Bumped GPP-publicatiebank to 3.0.0-rc.0 ([#102]) (`appVersion` 3.0.0, was 2.1.0). The subchart
  now enables Celery beat itself, so the umbrella's `gpp-publicatiebank.beat.enabled: true`
  is gone; the effective default stays `true`.
- Bumped GPP-app to 0.5.0-rc.0 ([#100]) (`appVersion` 4.0.0-rc.0, was 3.1.0). GPP-app 4.0 requires
  GPP-publicatiebank >= 3.0.0, and migrates its database on startup.
- Bumped GPP-burgerportaal to 2.1.0-rc.0 ([#101]) (`appVersion` 5.1.0-rc.0, was 5.0.0).
- Bumped GPP-zoeken to 0.4.0-rc.0 ([#82]) (`appVersion` 2.2.1, was 2.2.0): the index Job waits up
  to `gpp-zoeken.settings.job.waitForElasticTimeout` (300 s) for Elasticsearch and fails
  instead of reporting success without indices; `gpp-zoeken.settings.elastic.iniIndices`
  now defaults to `false`, which keeps index initialisation in the Job (up to 2.2.0 the web
  containers ignored the old `"True"`); `gpp-zoeken.settings.uwsgi.harakiri` and
  `UWSGI_*` variables in `extraEnvVars` take effect.
- Bumped openzaak to 1.16.0-rc.1 ([maykinmedia/charts#503]) (`appVersion` unchanged, 1.30.0): a per-component
  Deployment update `strategy`, and `beat.enabled`.
- Open Zaak image `1.31.1-perftest` (`openzaak.image.tag`; was empty, i.e. 1.30.0), the
  upstream pre-release cut of 1.31.1. It contains open-zaak#2592 (1.31.0: concurrent
  unlocks of same-named uploads could overwrite each other's content) and open-zaak#2607
  (1.31.1), which GPP-publicatiebank 3.0.0 needs to re-link existing documents to its own
  informatieobjecttypen. The override goes once the openzaak chart ships a matching
  `appVersion`.
- Disabled Open Zaak's Celery beat (`openzaak.beat.enabled: false`). Its only own periodic
  task removes finished bulk imports, a feature GPP doesn't use. `false` renders no beat
  Deployment; set `true` to keep it.
- Upgrade notes:
  - A values file that pins a component's `image.tag` keeps that pin and overrides the
    versions above. Remove the pin to run the version this umbrella ships, and move
    GPP-app to 4.0 only together with GPP-publicatiebank 3.0.0.
  - GPP-publicatiebank 3.0.0 is a major release with manual steps in GPP-publicatiebank
    and Open Zaak: document uploads fail until the Catalogi API is configured. See its
    [3.0.0 upgrade procedure](https://github.com/GPP-Woo/GPP-publicatiebank/blob/3.0.0/CHANGELOG.rst);
    the app's `setup_catalogi_api` management command can do the setup.
  - After the move to Open Zaak 1.31, run the read-only
    `python src/manage.py detect_overwritten_documents` in an openzaak pod (Open Zaak's
    1.31.0 changelog).
  - Releases that stopped Open Zaak's beat with `openzaak.beat.replicaCount: 0` can drop
    that value: the beat Deployment is now removed altogether.

[#102]: https://github.com/GPP-Woo/charts/pull/102
[#100]: https://github.com/GPP-Woo/charts/pull/100
[#101]: https://github.com/GPP-Woo/charts/pull/101
[#82]: https://github.com/GPP-Woo/charts/pull/82
[maykinmedia/charts#503]: https://github.com/maykinmedia/charts/pull/503

## 0.4.0-rc.3 (2026-10-16)

- Bumped GPP-zoeken to 0.3.1 ([#94]) (`appVersion` unchanged, 2.2.0): the index Job can be turned
  off (`gpp-zoeken.settings.job.enabled: false`, e.g. when an Argo CD / Flux PostSync hook
  runs `initialize_mappings` instead) or carry extra annotations
  (`gpp-zoeken.settings.job.annotations`, e.g. `argocd.argoproj.io/sync-options:
  Replace=true,Force=true`). Under Argo CD a chart or image bump otherwise fails the sync,
  because the Job's pod template is immutable.
- Upgrade note: the Job's pod template carries the chart version label, so this bump
  changes it too. Under Argo CD, set either value in the same sync that moves to this
  version. Helm-managed releases with the default `ttlSecondsAfterFinished: 0` are
  unaffected: their finished Job is already gone.

[#94]: https://github.com/GPP-Woo/charts/pull/94

## 0.4.0-rc.2 (2026-10-14)

Second release candidate of the 0.4.x line, which targets GPP-publicatiebank 3.0.0 and
Open Zaak 1.31.

- Enabled GPP-publicatiebank's Celery beat by default (`gpp-publicatiebank.beat.enabled: true`).
  GPP-publicatiebank 3.0.0 needs exactly one beat for the daily revocation of publications
  whose inspection period has ended (GPP-Woo/GPP-publicatiebank#460); without it that task
  silently never runs. The subchart itself keeps `false` while its `appVersion` is 2.x. On a
  2.x image beat runs with an empty schedule. Set it to `false` to opt out.
- Bumped GPP-publicatiebank to 2.6.0 ([#91]) (`appVersion` unchanged, 2.1.0): a writable `emptyDir`
  at `/app/log` in the web, worker, beat and Flower containers by default (`logVolume`).
- Bumped GPP-app to 0.4.0 ([#93]) (`appVersion` unchanged, 3.1.0): `gpp-app.settings.uploadTimeoutMinutes`
  and `gpp-app.settings.downloadTimeoutMinutes` (`UPLOAD_TIMEOUT_MINUTES` /
  `DOWNLOAD_TIMEOUT_MINUTES`; empty keeps the app default of 10 minutes). The app aborts a
  file-part upload that takes longer, so slow clients need a longer timeout or smaller
  parts (Open Zaak's `DOCUMENTEN_UPLOAD_CHUNK_SIZE`, default 4 GiB = one part per file).
- Bumped GPP-zoeken to 0.3.0 ([#92]) (`appVersion` unchanged, 2.2.0): the same `/app/log` emptyDir
  in the web, worker and Flower containers and the index Job (`logVolume`), and a
  per-component Deployment update `strategy` (e.g. `worker.strategy` with `maxSurge: 0`).
- Upgrade notes:
  - Releases that already mount something at `/app/log` through `extraVolumeMounts` keep
    their own mount; the subcharts then add none. Those values can be dropped for
    GPP-publicatiebank and GPP-zoeken, but not yet for Open Zaak (below).
  - GPP-publicatiebank's and GPP-zoeken's pods roll (new volume), and a beat pod appears
    where it was not enabled yet: allow for it in namespace ResourceQuotas.
- Open Zaak stays on chart 1.15.0, which has neither a built-in `/app/log` volume nor a
  configurable update strategy yet: keep setting `openzaak.extraVolumes` /
  `openzaak.extraVolumeMounts` where `/app/log` is not writable.

[#91]: https://github.com/GPP-Woo/charts/pull/91
[#93]: https://github.com/GPP-Woo/charts/pull/93
[#92]: https://github.com/GPP-Woo/charts/pull/92

## 0.4.0-rc.1 (2026-10-13)

Release candidate bundling the subchart updates validated on a development instance
running GPP-publicatiebank `3.0.0-rc.0` and Open Zaak `1.31.0-perftest` (both set as
image tags in values; the subcharts' default `appVersion`s are listed below).

- Bumped openzaak to 1.15.0 ([maykinmedia/charts#479]) (`appVersion` 1.30.0; was 1.13.1 /
  1.26.0). **Requires an Open Zaak image >= 1.30.0.** The web probes now call `/_healthz/`,
  `/_healthz/livez/` and `/_healthz/readyz/`, and the worker gets startup and liveness
  probes (enabled by default) built on `maykin-common` and `/celery_worker_liveness_probe.sh`.
  None of these exist in older images, so a deployment that pins `openzaak.image.tag`
  (e.g. `1.26.0`) must raise it in the same upgrade. Also in 1.14.x
  ([maykinmedia/charts#371], [maykinmedia/charts#393], [maykinmedia/charts#422]) and 1.15.0:
  the configuration Job runs as a `post-install,post-upgrade` hook (`backoffLimit: 0`),
  `LOG_REQUESTS` / `LOG_OUTGOING_REQUESTS_*` are rendered explicitly (body saving off),
  `enableServiceLinks: false`, and Azure Blob / S3 Documenten API backends.
- Bumped GPP-publicatiebank to 2.5.0 ([#84], [#86], [#88]) (`appVersion` unchanged, 2.1.0):
  - optional single-replica Celery beat Deployment, `beat.enabled` (default `false`).
    GPP-publicatiebank 3.0.0 requires exactly one beat;
  - `settings.documentsApiSlowOperationsTimeout`;
  - `worker.maxTasksPerChild` and `worker.maxMemoryPerChildKiB`;
  - per-component Deployment update `strategy`.
- Bumped GPP-zoeken to 0.2.8 ([#87]) (`appVersion` unchanged, 2.2.0): the index Job honours
  `extraVolumes` / `extraVolumeMounts`.
- Removed the umbrella's `openzaak.worker.livenessProbe` and `openzaak.worker.readinessProbe`
  defaults. They were written for the old worker probe, which was disabled by default.
  openzaak 1.15.0 enables a new one (it starts a Python process and pings the broker), and
  the umbrella's `timeoutSeconds: 5` / `failureThreshold: 3` overrode the subchart's
  `15` / `6`. The subchart has no worker readiness probe at all.

[maykinmedia/charts#479]: https://github.com/maykinmedia/charts/pull/479
[maykinmedia/charts#371]: https://github.com/maykinmedia/charts/pull/371
[maykinmedia/charts#393]: https://github.com/maykinmedia/charts/pull/393
[maykinmedia/charts#422]: https://github.com/maykinmedia/charts/pull/422
[#84]: https://github.com/GPP-Woo/charts/pull/84
[#86]: https://github.com/GPP-Woo/charts/pull/86
[#88]: https://github.com/GPP-Woo/charts/pull/88
[#87]: https://github.com/GPP-Woo/charts/pull/87

## 0.3.3 (2026-08-31)
- Bumped GPP-burgerportaal to 2.0.2 (`SITEMAP_CACHE_DURATION_HOURS` and
  `DOWNLOAD_TIMEOUT_MINUTES` now render when set to `0`).

## 0.3.2 (2026-08-28)
- Bumped GPP-publicatiebank to 2.2.0 (overridable liveness/readiness probe handler).
- Bumped GPP-zoeken to 0.2.7 (overridable liveness/readiness probe handler).
- Bumped GPP-burgerportaal to 2.0.1 (tab-free `RESOURCES__*` ConfigMap keys).

## 0.3.1 (2026-06-04)
- Bumped GPP-publicatiebank to 2.1.0.
- Bumped GPP-stack appVersion to 1.0.1.

## 0.3.0 (2026-04-22)

- Bumped GPP-app to 0.3.2.
- Bumped GPP-publicatiebank to 2.0.8.
- Bumped GPP-burgerportaal to 2.0.0.
- Bumped GPP-zoeken to 0.2.6.
- Bumped openzaak to 1.13.1.

## 0.2.10 (2026-02-23)

- re-enable name overrides for eck charts

## 0.2.9 (2026-02-23)

- re-enable name overrides for redis chart

## 0.2.8 (2026-02-23)

- Keep docs up to date with github action, using values from subcharts

## 0.2.7 (2026-01-21)

- Bumped GPP-app to 0.3.1.
- Bumped GPP-publicatiebank to 2.0.7.

## 0.2.6 (2025-09-03)

- Bumped GPP-zoeken to 0.2.5.

## 0.2.5 (2025-09-03)

- Bumped GPP-app to 0.3.0.
- Bumped GPP-publicatiebank to 2.0.6.
- Bumped GPP-burgerportaal to 1.2.0.
- Bumped GPP-zoeken to 0.2.4.
- Bumped openzaak to 1.10.1.

## 0.2.4 (2025-08-13)

- Bumped GPP-zoeken to 0.2.3.

## 0.2.3 (2025-07-21)

- Bumped GPP-app to 0.2.0.
- Bumped GPP-publicatiebank to 2.0.5.
- Bumped GPP-burgerportaal to 1.1.0.
- Bumped GPP-zoeken to 0.2.2.

## 0.2.2 (2025-05-20)

- Bumped openzaak to 1.8.2.
- Bumped GPP-publicatiebank to 2.0.4.
- Bumped GPP-burgerportaal to 1.0.2.

## 0.2.1 (2025-03-26)

- Bumped GPP-publicatiebank to 2.0.2.

## 0.2.0 (2025-03-24)

- Bumped the existing charts and updated their values.
- Added gpp-zoeken to the umbrella chart.