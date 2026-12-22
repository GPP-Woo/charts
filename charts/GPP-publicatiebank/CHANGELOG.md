# Changelog

## 3.1.0-rc.0 (2026-12-22)

- Set appVersion to 3.1.0-rc.0, which adds the reuse API (`/hergebruik/`). **Make a backup of the database before upgrading:** the migrations replace the API keys with their hash, which can't be reversed. See the [3.1.0-rc.0 release notes](https://github.com/GPP-Woo/GPP-publicatiebank/blob/3.1.0-rc.0/CHANGELOG.rst).
- The app limits anonymous reuse per client IP address, which it derives from `X-Forwarded-For` and `NUM_PROXIES` (default 1, set it with `extraEnvVars`). Don't count this chart's nginx as a proxy: it passes `X-Forwarded-For` on without adding to it. Count only the proxies in front of it that do add to it, such as your ingress controller.
- Added `nginx.reuseLimits` (off by default): when the web pods run out of threads, nginx refuses anonymous reuse (`/hergebruik/`) first, then reuse with a key, and never regular use. A refused request gets a 503 with `Retry-After`. The thresholds follow from the number of web threads, so `settings.uwsgi.processes` and `settings.uwsgi.threads` must be set. Starts in dry-run mode: set `nginx.reuseLimits.dryRun: false` to really refuse requests.
- `nginx.reuseLimits.enabled` also creates a NetworkPolicy that lets only nginx reach the web pods. Before enabling it, make sure that `settings.gppPublicatiebank.baseUrl` of GPP-app and GPP-burgerportaal, and any `extraIngress`, point at the ingress or the nginx Service, not at the web Service. This also applies in dry-run mode.
- With `nginx.reuseLimits.enabled` the access log of `/hergebruik/` has the priority, key id and number of bytes per request, and no IP address. The key id stays empty until GPP-publicatiebank sends it (`X-Hergebruik-Sleutel`).
- With `nginx.reuseLimits.enabled` nginx refuses uploads to `/hergebruik/` (413). That API is read-only, but nginx would write a body of up to `nginx.config.clientMaxBodySize` to disk before the app could refuse it.
- Only `/hergebruik/` has to be reachable from the internet. The `ingress` example now has a public hostname for just that path, and the `extraIngress` example a restricted one for the admin. An existing ingress with path `/` also exposes the reuse API, the regular API and the admin.
- The app now also accepts the hostname of the nginx Service (`ALLOWED_HOSTS`), so GPP-app and GPP-burgerportaal can use it as `settings.gppPublicatiebank.baseUrl`. GPP-zoeken downloads documents from the hostname that GPP-app or the admin used, so it must be able to reach that hostname.
- Corrected the `extraIngress` example: it pointed at the web Service on port 8000, which that Service doesn't have. It now points at the nginx Service.

## 3.0.0 (2026-12-09)

- Final release of the 3.0.0 line: everything from 3.0.0-rc.0 to 3.0.0-rc.3 below, plus the changes listed here.
- Security fix: nginx `1.30.7` -> `1.30.8@sha256:dbd5e3eb...` (`nginx.image.tag`). nginx 1.30.8 fixes CVE-2026-132779 (excessive CPU usage with `ssl_early_data`) and a CPU hog with SSL connections to backends. The chart's nginx serves plain HTTP and is not affected by either, but the image is rebuilt on an updated base. Releases that override `nginx.image.tag` must update their override themselves.
- Redis `8.0.6` -> `8.2.13@sha256:6958cfe3...` (`redis.image.tag`). The 8.0 line no longer receives fixes: the security release of 2026-12-08 (ACL: commands of a deleted or de-authenticated user ran as `default`) shipped for 8.2 and later only. With `auth.enabled: false` this chart is not affected by that fix, but 8.2 is the oldest supported line. Redis persistence is enabled: 8.2 loads the data written by 8.0, but 8.0 cannot load data written by 8.2, so rolling back to an older chart means starting with an empty Redis. Releases that override `redis.image.tag` must update their override themselves.

## 3.0.0-rc.3 (2026-12-08)

- Set appVersion to 3.0.1, a bugfix release: publications with an inspection procedure are no longer revoked a day early, inspection procedures can have "Anders / Geen" as available legal procedure, and Pillow is upgraded for security fixes (GHSA-8g5g-8vmr-9782, GHSA-5x8w-8jj5-q52h). See the [3.0.1 release notes](https://github.com/GPP-Woo/GPP-publicatiebank/blob/3.0.1/CHANGELOG.rst). The app reads no new or changed environment variables, so templates and values are unchanged.
- On startup the app migrates its database (two migrations: new indexes for documents, publications and topics, and the new `ander` choice for an inspection procedure's available legal procedure).

## 3.0.0-rc.2 (2026-11-20)

- Security fix: nginx `1.28.2` -> `1.30.7@sha256:18414dbd...`, which fixes the reported nginx vulnerability. The image moved from `nginxinc/nginx-unprivileged` to `nginx/nginx-unprivileged` (`nginx.image.repository`); the old repository no longer receives updates and has no 1.30.7. Releases that override `nginx.image.repository` or `nginx.image.tag` must update their override themselves.

## 3.0.0-rc.1 (2026-11-11)

- Pin the nginx and Redis images to exact versions with immutable digests instead of floating tags: nginx `stable` -> `1.28.2@sha256:0b31859f...` and redis `8.0` -> `8.0.6@sha256:ae471bdc...`. The `<version>@<digest>` form keeps the refs reproducible and lets Renovate update both.
- Patch-level dependency bump, no template or values changes: redis 22.0.1 -> 22.0.7.

## 3.0.0-rc.0 (2026-10-26)

- Set appVersion to 3.0.0. The app reads one new environment variable, `DOCUMENTS_API_SLOW_OPERATIONS_TIMEOUT`, which `settings.documentsApiSlowOperationsTimeout` (2.4.0) already sets.
- `beat.enabled` now defaults to `true`: GPP-publicatiebank 3.0 needs exactly one Celery beat, which revokes publications whose inspection period has ended. Releases that already set `beat.enabled: true` render unchanged.
- Upgrading the app from 2.x needs manual steps in GPP-publicatiebank and Open Zaak (Catalogi API, scopes `catalogi.lezen` and `catalogi.schrijven`); document uploads fail until the Catalogi API is configured. See the [3.0.0 upgrade procedure](https://github.com/GPP-Woo/GPP-publicatiebank/blob/3.0.0/CHANGELOG.rst). The app's `setup_catalogi_api` management command can do the setup.

## 2.6.0 (2026-10-14)

- Mount a writable `emptyDir` at `/app/log` in the web, worker, beat and Flower containers by default (`logVolume.enabled`, `logVolume.mountPath`, `logVolume.sizeLimit`). open-api-framework always creates its rotating log files there, also when logging to stdout, so the app failed to start wherever the image's `/app/log` is not writable: under a `readOnlyRootFilesystem`, or with an arbitrary UID such as OpenShift's restricted-v2 SCC assigns. A release that already mounts something at that path through `extraVolumeMounts` keeps its own mount and gets no second one.

## 2.5.0 (2026-10-13)

- Expose the Deployment update strategy per component: `strategy` (web), `worker.strategy`, `nginx.strategy` and `flower.strategy`, rendered verbatim as `.spec.strategy` when set. Empty (the default) keeps the Kubernetes default, so existing releases render unchanged. Typical use: `{type: RollingUpdate, rollingUpdate: {maxSurge: 0, maxUnavailable: 1}}` on the worker, so a rollout no longer briefly runs two worker pods, which counts double against a namespace ResourceQuota.

## 2.4.0 (2026-10-13)

- Add an optional Celery beat Deployment (`beat.enabled`, default `false`), always one replica with the `Recreate` strategy. App version 3.0.0 needs it to automatically revoke publications whose inspection period has ended (GPP-Woo/GPP-publicatiebank#460).
- Expose `settings.documentsApiSlowOperationsTimeout`, rendered as `DOCUMENTS_API_SLOW_OPERATIONS_TIMEOUT` (app version 3.0.0+, GPP-Woo/GPP-publicatiebank#470).
- Expose `worker.maxTasksPerChild`, rendered as `CELERY_WORKER_MAX_TASKS_PER_CHILD` on the celery worker container only (GPP-Woo/GPP-publicatiebank#469).

## 2.3.0 (2026-09-10)

- Expose `worker.maxMemoryPerChildKiB`, rendered as `CELERY_WORKER_MAX_MEMORY_PER_CHILD` on the celery worker container only.

## 2.2.0 (2026-08-26)

- Allow the web container's `livenessProbe`/`readinessProbe` handler to be overridden via Helm values. Supplying `exec`, `httpGet`, `tcpSocket` or `grpc` now replaces the hardcoded `httpGet: /` default instead of being rendered alongside it (which the API server rejected as more than one handler type). Probes that set only timing fields are unaffected.

## 2.1.0 (2026-06-03)

- Expose nginx settings `nginx.config.clientMaxBodySize`, `nginx.config.proxyConnectTimeoutSeconds` and `nginx.config.proxyReadTimeoutSeconds` for configuration via Helm values.

## 2.0.8 (2026-04-22)

- Set appVersion to 2.1.0
- update chart dependencies
- move to offical redis image


## 2.0.7 (2026-01-21)

- Allow any api version in the regex for the bestandsdelen route in the nginx proxy that sets the `client_max_body_size` to `Values.documentMaxBodySize` 

## 2.0.6 (2025-09-03)

- Set appVersion to 2.0.0

## 2.0.5 (2025-07-18)

- Set appVersion to 2.0.0-rc.0

## 2.0.4 (2025-04-23)

- Serve media files directly from nginx.
- Add location `/.well-known/security.txt` in nginx.

## 2.0.3 (2025-04-16)

- Add explicit persistence.enabled value.
- Improve persistence documentation.

## 2.0.2 (2025-03-26)

- Use the correct appname in the celery command/

## 2.0.1 (2025-03-25)

- Allow leaving the ingress backend empty.

## 2.0.0 (2025-03-21)

- Added Flower
- Fixed the fact that Nginx was being deployed but the traffic was going directly from the ingress to the 
  application pods. This means that when upgrading the ingress needs to be deleted and re-added.

## 1.1.0 (2025-02-21)

- Added celery workers.