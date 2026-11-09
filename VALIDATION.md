# Validation and release status

## Current physical-device status — 2026-10-24

USB-only GPS ingestion and the production dashboard were verified on the physical T-SIM7000G after modem-startup and queue-filename repairs. AWS accepted two positions, including a recovered pending fix, and the signed-in dashboard displayed a fresh location. The final `h6-dev` build and five native tests passed. This remains a bench development build, not a fully validated secure release.

Start with [the session handoff](docs/SESSION_HANDOFF.md) to resume battery and ride testing. [The hardware log](docs/HARDWARE_VALIDATION.md) separates observed results from outstanding checks.

## Historical local validation — 2026-10-13

| Check | Result |
| --- | --- |
| Backend `pytest` | 18 tests passed |
| Backend Ruff | Passed |
| Dashboard TypeScript + Vite production build | Passed |
| Dashboard Vitest | 2 tests passed |
| Terraform initialization | Passed with signed HashiCorp AWS 6.68.0 and Archive 2.8.1 providers; lockfile committed with source |
| Terraform formatting and validation | Passed |
| Terraform mocked tests | 3 runs passed: security boundaries, rejection of insecure origins, runtime IAM constraints |
| PlatformIO `h6` build | Passed; stock-framework binary deliberately halts at the release security gate |
| PlatformIO `h6-dev` build | Passed; bench-only plaintext credential storage is explicitly enabled |
| Native firmware tests | 3 tests passed: adaptive timing/rollover, geofence math/accuracy, future motion sensor seam |
| Local API/simulator/browser vertical slice | Simulated GPS ingestion returned 200; map, route history, arm/disarm, geofence save, pending configuration acknowledgment, and geofence alert history inspected |
| Responsive browser inspection | Desktop and 390px mobile layouts inspected; no horizontal document overflow at the mobile breakpoint |

Total: **26 automated tests/test runs passed**. Terraform tests use the mocked AWS provider and plan operations; they create no real AWS resources. The initially passing CDK scaffold was subsequently replaced with Terraform at the owner's request and is no longer the deployment implementation.

Local toolchain: Python **3.12.14**, Node.js **24.19.0**, pnpm **11.25.0**, Terraform **1.13.5**, PlatformIO **6.2.0**, Espressif32 platform **6.12.0**. Deployment and CI target Python **3.13**; the local Python tests do not independently establish that CI has run on 3.13.

Firmware artifacts were built outside OneDrive in `C:\Users\tutuw\.cache\h6-firmware-build` to avoid competing build/test directory cleanup. Native test output used `C:\Users\tutuw\.cache\h6-native-build`. These cache paths are local validation artifacts, not required repository configuration. CI builds in the standard `.pio/` directory, running native tests before board builds.

The dashboard emits a Vite size warning for its approximately 1.06 MB uncompressed MapLibre chunk (286 KB gzipped). The map is loaded lazily; the main application chunk is approximately 315 KB (95 KB gzipped). This is an acknowledged performance limit, not a failed build.

## Original release checklist (historical; consult current hardware log)

1. Owner runs an authenticated Terraform plan/apply in the chosen AWS account and region. No AWS resources have been provisioned by this work.
2. Create a Cognito owner, provision a device secret, configure Netlify environment variables, and verify real Cognito login, CORS, IAM, ingestion replay, history and geofence alerts. No Netlify publication or GitHub Actions run is claimed.
3. Rebuild the Arduino/ESP-IDF framework and bootloader with NVS encryption and the appropriate secure-boot configuration, manufacture/provision the device securely, and verify its encrypted partitions. The stock `h6` build is a fail-closed release gate, not a usable secured production image.
4. Complete [docs/HARDWARE_VALIDATION.md](docs/HARDWARE_VALIDATION.md) on the actual LILYGO board, SIM/carrier and bike installation. Modem commands, HTTPS against the real endpoint, ADC calibration, power-fail durability, timing during modem stalls and flash endurance are unverified physically.

Deep sleep, accelerometer hardware, OTA updates and SMS/push/email delivery remain future features. V1 provides in-dashboard theft alerts and extension seams for motion sensors and power policy.

Implementation is maintained on `codex/initial-v1`; consult Git history for commit and publication status. No deployed AWS/Netlify release is claimed.

## Customer portal validation — 2026-11-08

- Backend: 23 pytest tests passed under local Python 3.12.14 with Moto, including single-use claims, cross-owner denial, private-field exclusion, profile validation, capability-gated tracking, fixed live expiry and saver heartbeat freshness. Ruff passed. These are not live AWS/IAM or Python 3.13 CI results.
- Frontend: 5 Vitest tests passed. TypeScript/Vite production build passed; the existing lazy MapLibre chunk-size warning remains.
- Browser: headless Edge/Playwright against the local Vite app with mocked API responses passed empty-account onboarding, setup-code claim/naming, safe-zone map placement/radius, saver selection, live request/acknowledgment, renaming, adding a second tag and state isolation when switching. Desktop and 390 px mobile screenshots were visually inspected; mobile had no horizontal document overflow. Escape closed the native modal; no page errors were observed. This does not establish live Cognito signup or physical GPS behavior.
- Infrastructure: Terraform format, validate and all 3 mocked test runs passed. The provider emitted a hash_key deprecation warning. No plan against a live account or apply occurred.
- Firmware: all 6 native tests passed, including saver cadence, live expiry, invalid-clock behavior and protection override. Hardware timing, power/runtime, persistent-config interruption and live cloud checks remain outstanding in docs/HARDWARE_VALIDATION.md.
- Release sequence: owner reviews/applies Terraform (new owner index, routes, self-registration), waits for index activation, deploys backend/frontend, and validates the updated ESP32 firmware before release. Older firmware keeps basic protection but cannot enable tracking controls. No site was published and no physical device was flashed during this work.
- Final ESP32 builds: both `h6` and `h6-dev` succeeded. The stock-framework `h6` release gate still deliberately fails closed on hardware; `h6-dev` is bench-only. Build success does not validate battery runtime, real modem timing, flash durability, TLS failure cases or the Nordic Mini port.
