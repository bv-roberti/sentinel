# Sentinel project constitution

Updated 2026-11-28. Read AGENTS.md first. Record architecture, security, UX and
scope choices in DECISIONS.md. This summary does not override subsystem contracts
or validation records. The requested filename constituition.md is intentional.

## Purpose and implemented product

Sentinel is a cellular GPS tracker and theft-awareness portal, originally for a
HiKNiGHT H6 electric bike using a LILYGO T-SIM7000G (ESP32/SIM7000G).
The portal provides account-owned tracker lists, setup-code claiming, renaming,
a map, telemetry/freshness, route history, inferred trips, arm/disarm, one circular
safe zone per tracker and dashboard alert history. Tracking policies support
everyday, saver and expiring live sessions; delivery waits for device sync.
QR scanning, address search, multiple zones and email/SMS/push are not implemented.

## Architecture and code map

- firmware/: PlatformIO ESP32 application, cellular/GNSS, TLS, provisioning and
  durable offline queue. common/include holds portable C++11 tracking and queue
  filename helpers; include retains compatible wrappers. mini/ describes the
  outstanding Nordic port; it contains no runnable Nordic application.
- backend/: Python 3.13 Lambda handlers, replay-safe ingestion, ownership,
  protection/history, provisioning, simulator and local API.
- frontend/: TypeScript React/Vite/MapLibre dashboard, Cognito PKCE and polling.
- infrastructure/: Terraform HTTP API, Lambda, Cognito, on-demand DynamoDB and IAM.
- hardware/sentinel-mini/: KiCad design/libraries, mechanical studies, models,
  routing inputs, engineering exports, reports and manufacturing release gates.
- docs/: API contract, production handoff and physical acceptance checklist.

Keep these subsystems independently understandable. Begin with README.md,
DECISIONS.md, VALIDATION.md and each subsystem README. Device HTTPS ingestion
and owner JWT API requests reach separate Lambda authentication boundaries;
DynamoDB keeps durable current device state separate from expiring history.
Prefer low-cost managed services; no VPC/NAT, WebSocket service or always-on
server without documented need.

## Security and durability invariants

Authorize device ownership on every dashboard request. Device tokens and owner
Cognito JWTs are separate trust boundaries. Keep ingestion replay-safe, latest
position monotonic and history visibility limited to 30 days independently of
TTL deletion. Retain offline records durably until acknowledged; preserve event
identity and deployed queue filenames.

Validate TLS server certificates and hostnames without insecure fallback.
Never commit tokens, .env files, provisioning/claim files, private keys, AWS
credentials or Terraform state/plans. Examples contain placeholders only.
VITE_* variables are public browser configuration. Protect credentials and
storage using the target platform's actual security mechanisms.

## Sentinel Mini status and next work

Mini is an engineering prototype for 1–5 integrated units, with PCBWay the
manufacturer target. A 30 x 40 mm four-layer PCB combines nRF9151, MAX-M10S GNSS,
nano-SIM, 8 MiB SPI flash and BQ24074 charging. The latest enclosure fit study is
48 x 70 x 28.5 mm with a protected 500 mAh battery allowance and internal cabled
antennas. See hardware/sentinel-mini/INTEGRATED_PROTOTYPE.md for current detail;
it updates older audit findings. All 55 fitted positions have proposed MPNs,
which does not establish component qualification or supplier availability.

Release remains HOLD / DO NOT ORDER. Resolve charger NTC thresholds and timer
for the actual cell, battery pulse-current margin, capacitor DC-bias margins,
RF stack-up/50-ohm geometry, footprint/power review, antenna/enclosure fit and
GNSS backup behavior. Confirm a qualified battery and exact sourcing.

ESP32 firmware cannot run on Mini. Implement Nordic board support, GNSS/modem,
secure provisioning, durable encrypted external-flash queue, TLS, replay-safe
acknowledgments, low-power operation, secure boot/update/recovery and tests.
A0 USB-C is charging-only; planned service access is SWD/UART. Existing ESP32
bench evidence and CAD checks do not validate Mini. No measured Mini runtime,
RF performance, weather resistance or manufacturing readiness is established.

## Collaboration and validation

Shared origin: https://github.com/bv-roberti/sentinel.git. Fetch before work,
use isolated branches/worktrees for concurrent edits, and share branch names
and commit IDs. Separate clones do not share uncommitted changes. Preserve
other agents' work. Commit source, decisions and relevant review artifacts;
exclude local nested CAD history, downloaded tools, caches and secrets.
Publishing code does not authorize deployment or fabrication.

Run relevant checks and report actual results:

- Frontend: pnpm install --frozen-lockfile, pnpm build, pnpm test.
- Backend: install backend/requirements-dev.txt; run python -m pytest -q and
  python -m ruff check . from backend/.
- Infrastructure: terraform -chdir=infrastructure validate and test.
- Firmware: pio test -e native; pio run -e h6 -e h6-dev from firmware/.
- Mini: check_procurement.py checks source/BOM/CPL consistency; exit 2 means
  deliberate HOLD. Review exports/hashes and rerun KiCad ERC/DRC for CAD changes.
  Regeneration scripts can overwrite routing; read the hardware README first.
- All changes: git diff --check and staged secret/local-file inspection.

Changes affecting pins, modem commands, power, timing, flash durability, TLS or
sleep require docs/HARDWARE_VALIDATION.md. Mocked cloud checks are not live AWS
validation and builds are not hardware tests. Keep release gates explicit and
never describe historical reports as newly run checks.

## Publication checks — 2026-11-28

- Six native firmware tests passed after adding the installed MinGW compiler to
  PATH. Both h6 and h6-dev ESP32 builds passed using an external build cache.
  Builds/tests ran in the original Windows checkout; shared implementations
  were verified identical in the WSL repository being published.
- Shared-header implementations match their previous committed contents.
- Staged Python syntax, JSON parsing, ZIP integrity and known credential-pattern
  checks passed; no nested Git repository is staged.
- Source/documentation git diff whitespace checks passed. Generated CAD models,
  drawings and routing exports retain tool-produced whitespace warnings.
- Procurement consistency has 55 fitted parts, no missing MPNs and no consistency
  errors; its expected exit 2 reports HOLD for the remaining release gates.
- No new KiCad ERC/DRC, hardware, Nordic firmware, live cloud, frontend, backend
  or infrastructure execution was performed for this publication. Saved CAD
  reports are historical evidence, not newly executed validation.
