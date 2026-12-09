# Changelog

## 2.1.0 (2026-12-09)

- Final release of the 2.1.0 line: everything from 2.1.0-rc.0 to 2.1.0-rc.2 below. No changes since 2.1.0-rc.2.
- The rechtsmiddel "ander" needs GPP-publicatiebank >= 3.0.1 (chart 3.0.0).

## 2.1.0-rc.2 (2026-12-08)

- Set appVersion to 5.1.0. No template or values changes.
- The app backend moves to .NET 10 and the frontend build to Node 24.
- An inzageprocedure can have the rechtsmiddel "ander" ("Verzet u tegen het besluit"). This needs GPP-publicatiebank >= 3.0.1; with an older publicatiebank the portal keeps working as before.
- Fix a console error after closing the PDF viewer.

## 2.1.0-rc.1 (2026-11-16)

- Set appVersion to 5.1.0-rc.1. No template or values changes.
- The app hardens its ODRC proxy endpoints against parameter and route manipulation, and returns only an allowlisted set of fields from the upstream API on some endpoints.

## 2.1.0-rc.0 (2026-10-23)

- Set appVersion to 5.1.0-rc.0. The app reads no new or changed environment variables, so templates and values are unchanged.
- The new inzageprocedure banner needs GPP-publicatiebank >= 3.0.0. With an older publicatiebank the portal keeps working without the banner.

## 2.0.3 (2026-11-16)

- Set appVersion to 5.0.1. No template or values changes.

## 2.0.2 (2026-08-31)

- `settings.sitemapCacheDurationHours` and `settings.downloadTimeoutMinutes` are now rendered when set to `0`, instead of being dropped from the ConfigMap.

## 2.0.1 (2026-08-26)

- Remove stray tab characters from 19 `RESOURCES__*` key names in the ConfigMap template. Kubernetes trimmed them, but they made rendered manifests unparseable by stricter YAML parsers (e.g. PyYAML).

## 2.0.0 (2026-04-22)

- Add new environment variables for docker image version 5.0.0
- Add volume (mount) to allow saving images for image version 5.0.0
- use ReadWriteMany storage by default
- Remove unused values
- update appversion to 5.0.0

## 1.2.0 (2025-08-28)

- Add extraVolumes/extraVolumeMounts
- update appversion to 4.0.0

## 1.1.0 (2025-07-18)

- Add Values.settings.resources.gemeenteVideoUrl
- Set appversion to 4.0.0-rc.0


## 1.0.2 (2025-05-07)

- Set aspnetcore related env vars in config
- Set appversion to 2.0.1

## 1.0.1 (2025-03-24)

- Wrap all environment variables in quotes to prevent patch errors during helm upgrade

## 1.0.0 (2025-03-20)

- Added variables for connecting to `gpp-zoeken`
- Added variables for loading custom resources
- Removed obsolete `redirectUrl` variable