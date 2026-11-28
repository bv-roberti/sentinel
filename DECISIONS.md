# Implementation decisions

## 3D visualization repair

- Replace unresolved U1, U2, U3 and J2 model paths with project-authored simplified VRML bodies and bundle existing KiCad library models locally. Clearly identify approximate geometry in cad/3D-MODELS.md. Electrical PCB text is verified identical apart from model paths.
- Show a provisional 500 mAh battery in a separate exploded assembly-study PCB. Its offset is illustrative, with no enclosure-fit or procurement approval implied. Manufacturing exports continue to target the main board.

## Production audit — 2026-11-08

- Hold A0 fabrication/production release. The file audit found 36 blank MPN rows out of 55 fitted components, absent Nordic firmware, provisional RF geometry and incomplete complete-product battery/antenna/enclosure integration.
- Add specific review gates for BQ24074 default fast-charge timer margin with the proposed 500 mAh pack and MAX-M10S backup-state loss when its V_IO rail is switched off. Resolve these before promising recharge time or battery-efficient tracking.
- Correct the stale project archive to include current battery/product documents and the audit. Valid Gerber syntax, net connectivity and ZIP integrity support engineering review but do not authorize manufacturing. Record findings in hardware/sentinel-mini/PRODUCTION_AUDIT.md.

## Integrated battery product scope — 2026-11-08

- User requires a small complete tracker with installed battery, SIM, antennas and enclosure, delivered ready for customer use. Separate battery procurement is acceptable upstream. Keep initial finished quantity at five or fewer.
- Adopt a 500 mAh protected 3.7 V / 4.2 V 1S LiPo with thermally attached 10 kΩ NTC as a working baseline. Specify discharge capability and qualify cellular voltage droop before approving a supplier SKU. Adafruit 1578 is documented as an unapproved sample candidate with missing NTC, 500 mA datasheet limit and current stock constraints. No battery was ordered.
- Record a provisional 40 × 55 × 16 mm enclosure study envelope, pending antenna/pack fit, and explicit measured-current runtime targets. Low-power firmware, movement wake, shipping shutdown and user status indication require further implementation. These requirements do not modify or release A0 CAD.
- Prefer a PCBWay complete-product quote because it publishes box-build capability. JLCPCB publishes PCBA-only integration scope and excludes batteries from consignment. Battery acceptance, one-to-five-unit box-build minimums and California shipping require a specific quote. See hardware/sentinel-mini/BATTERY_AND_PRODUCT.md for sources and acceptance requirements.

## Firmware platform split — 2026-11-02

- Preserve the ESP32/SIM7000 application and its PlatformIO targets. The Mini A0 design has no ESP32; nRF9151 runs the future application and cellular stack, with separate MAX-M10S GNSS. This is a platform port, not a pin-only update.
- Move only hardware-independent tracking and queue-name headers to firmware/common/include, retaining compatibility wrappers. No algorithm, durable-storage behavior, protocol or deployed-device state changes. Record Nordic migration separately in firmware/mini; no flashable Nordic image is claimed.
- Keep backend/dashboard contracts shared and device identities distinct. USB on A0 is charging-only, so use SWD/UART service access for future programming/provisioning. Nordic security and external-flash durability require their own implementation and hardware acceptance.

## Custom PCB engineering revision A0 — 2026-10-25

- Built native KiCad 10 schematic, local symbol/footprint libraries and routed 30 × 40 mm four-layer layout under hardware/sentinel-mini. Assembly uses both sides to fit nano-SIM and flash. In1.Cu is ground; RF feeds were manually laid out and other nets routed locally with Freerouting. Final ERC/DRC/parity reports have zero findings and zero unconnected items under configured rules.
- Selected nRF9151 plus separate MAX-M10S, BQ24074 USB100 charging/power path, separate 3.0 V LDOs, TPS3808 undervoltage supervision, 8 MiB SPI NOR, cabled passive GNSS/LTE antennas and protected 1S cell with 10 kΩ NTC. Cell and antennas remain external selections; size excludes them. Firmware is unchanged and requires a Nordic port.
- Generated Gerber/drill ZIP and assembly CSVs as **DRAFT—DO NOT ORDER**. Exact passive MPNs, RF impedance/stack-up, footprint/paste review, power/ground review and hardware tests remain release gates. Clean CAD checks do not establish GPS quality, runtime or readiness for manufacture. No manufacturer upload or order occurred.

## Custom PCB concept recorded 2026-10-25

- **Sentinel Mini scope.** Add an independent preliminary hardware project under `hardware/sentinel-mini/` for at most five California-delivered prototypes. User selected USB-rechargeable battery power and smallest practical size. Runtime and enclosure limits remain open; no manufacturing order or production-ready CAD is implied.
- **Size versus reception.** Propose a 30 × 40 mm four-layer target with nRF9151 cellular/application processing, separate MAX-M10S GNSS, nano-SIM and cabled antennas in a plastic enclosure. Size is an unverified placement target. Separate GNSS favors acquisition independence; antenna and battery geometry constrain the complete device. Integrated GNSS remains a smaller alternative requiring comparison tests.
- **Migration and trust boundaries.** A Nordic firmware port is required; keep current firmware working independently. Preserve verified TLS, protected device credentials, encrypted durable offline storage and existing backend/dashboard identity separation. External flash encryption is explicit work, not assumed hardware behavior. Manufacturing files must contain no production credentials.
- **Prototype release.** Deliver architecture, shortlist, quote brief and acceptance gates now; complete exact parts, schematic, layout, ERC/DRC, RF/power review and hardware validation before manufacturing release. Battery runtime, GPS accuracy and radio/carrier compliance are not claimed by the concept.

Recorded 2026-10-10. Product name: **Sentinel**; monorepo/package name: **h6-gps-tracker**. This is a production-oriented v1 with explicit deployment and hardware acceptance gates, not a claim of field-tested theft prevention.

1. **Serverless, no VPC.** HTTP API, two Python 3.13 ARM64 Lambda functions sharing the same handler source, three on-demand DynamoDB tables, Cognito, and Netlify. Separate runtime roles constrain dashboard and ingestion operations. No NAT, server, WebSocket, stream, scheduler, or notification service is required.
2. **Independent identities.** Cognito authorization-code + PKCE for dashboard owners; no self-registration. Per-device 256-bit bearer secrets, SHA-256 digests in DynamoDB, revocable through `enabled` or token rotation. Every owner API operation checks Cognito `sub`; access-token scope and `token_use` prevent ID-token substitution. No device secrets in the frontend.
3. **Retention and durable latest position.** Position/dedup/alert rows expire 30 days after capture time. API range enforcement hides stale records before asynchronous DynamoDB deletion. The Devices table separately preserves a monotonic `(timestamp,id)` latest location without TTL.
4. **Replay safety.** Unique per-sample random IDs, immutable canonical payload digests, transactionally written dedup markers and positions. An ID cannot be reused with a different timestamp. Latest state updates can be retried after a crash. Partial batches are retried whole; duplicates are acknowledged. Configuration version, enabled state, and credential digest are transaction conditions to avoid alert decisions racing an arm/disarm or rotation.
5. **Offline storage.** LittleFS atomic rename per event and deletion per acknowledgment, with interrupted writes recovered on boot. No format-on-error. Capacity 2048 events, approximately 5.7 hours continuously moving or seven days stationary (actual byte capacity may be lower). On full storage retain old records and signal a fault; do not silently overwrite evidence. Corrupt records are quarantined. Flash endurance, brownout behavior and sustained capacity require hardware tests; larger storage is a future option.
6. **Adaptive tracking.** GNSS polled every two seconds, samples every ten seconds while motion is detected and for sixty seconds afterward, otherwise every five minutes. All intervals are targets: blocking modem operations and connection failure can delay GNSS sampling. LTE-M only by default; carrier/APN/bands must be validated. No accelerometer or deep sleep is pretended to exist; interfaces are reserved and sleep remains disabled.
7. **TLS runs on ESP32.** ESP_SSLClient/BearSSL wraps TinyGSM TCP; CA chain, hostname and validity are checked with TLS 1.2. This avoids depending on uncertain modem firmware certificate behavior. A trusted CA is supplied over USB provisioning; no insecure fallback exists. GNSS UTC initializes certificate time; after a cold boot without a valid fix, network submission waits. GNSS spoofing is outside v1's threat model.
8. **Physical security is a release gate.** Credentials use a dedicated NVS partition, NVS encryption keys and release checks for secure boot/flash encryption. Encrypted LittleFS protects location flash at rest when the device is securely manufactured. Standard Arduino development bootloaders do not provision those irreversible eFuse settings. A separately named `h6-dev` environment allows plaintext bench storage, prominently logs it, and is not a release image. The stock-framework h6 binary always fails the release gate; a security-enabled framework rebuild (CONFIG_NVS_ENCRYPTION plus matching secure boot configuration), secure manufacturing, and a hardware acceptance pass remain required.
9. **Theft detection scope.** Backend-derived motion (≥3 km/h), accuracy-aware circular geofence, and five-minute alert coalescing per trigger combination (so later motion cannot erase a geofence event). Device also evaluates cached geofence to increase sampling urgency. Delayed fixes predating configuration changes do not trigger alerts for newly armed settings. GPS drift/spoofing and poor signal remain limitations. No SMS/email/push notification delivery in v1; dashboard polling only.
10. **Configuration acknowledgment.** Optimistic versioning prevents stale dashboard writes. Device reports its applied version on subsequent requests; UI distinguishes cloud intent from acknowledgment. Setting changes propagate at the next synchronization, normally up to five minutes stationary and longer offline.
11. **Battery semantics.** UI shows estimated tracker backup-cell percentage, not the H6 traction battery. ADC divider and 3.3–4.2 V linear estimate must be calibrated. Never attach traction-pack voltage directly to the development board.
12. **Map and trips.** MapLibre with an attributed OSM raster fallback for light local evaluation. Configure a tile provider suitable for production traffic. Trip segments are inferred from moving fixes, split at gaps over five minutes; distance is an estimate and does not imply road routing. Maps avoid joining long sampling gaps. All pagination is followed.
13. **Polling and honest freshness.** Status at 15 seconds; routes/alerts at 60 seconds. Seven-minute heartbeat threshold accommodates stationary cadence. API connection failure is distinct from device offline, and stale speed is hidden. Last known coordinates remain visible.
14. **Deployment posture.** Terraform protects all tables and the user pool with prevent_destroy and service deletion protection; PITR only on the small Devices table. Logs expire at 30 days. GitHub workflows are manually dispatched with a `production` environment; AWS planning uses OIDC and an existing private S3 state backend, Netlify deployment uses an environment secret. The owner performs Terraform apply. No automatic production deploy on every push. Netlify Git integration is an alternative, not a second required deployment path.
15. **Local verification.** Moto exposes the real Lambda handler through a loopback-only HTTP adapter; the simulator calls the same device API. Local auth is gated by Vite development mode. This verifies behavior against an emulated DynamoDB service, not real AWS IAM/network behavior. Python 3.13 is the deployment and CI target; the available local runtime version is recorded in VALIDATION.md.
16. **Frontend security.** PKCE handled by oidc-client-ts; tokens held in session storage, not URL or local storage. Netlify security headers deny framing and objects. CSP allows HTTPS map/auth/API endpoints because deployments supply them dynamically; operators may tighten it to their exact origins. No secret may use a `VITE_` prefix.

## Primary references

- [AWS HTTP API JWT validation and scope checks](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [LILYGO board repository and schematics](https://github.com/Xinyuan-LilyGO/LilyGO-T-SIM7000G)
- [TinyGSM SIM7000 TCP implementation](https://github.com/vshymanskyy/TinyGSM/blob/master/src/TinyGsmClientSIM7000.h)
- [ESP_SSLClient TLS configuration](https://github.com/mobizt/ESP_SSLClient)

## Change recorded 2026-10-12

17. **Owner-managed Terraform apply.** The owner chose Terraform for AWS provisioning. The initial, undeployed TypeScript CDK scaffold was replaced by native Terraform under infrastructure/. CI uses provider mocks and validation without AWS credentials. A manual OIDC workflow produces a plan against private remote state; applying remains an operator action. State, plan files and terraform.tfvars are ignored, while provider lock hashes are included with source. Terraform 1.13+ is required for the plan-time test mock configuration; the tested/pinned tool version is 1.13.5.

## Change recorded 2026-10-16

18. **Production dashboard origin.** Use https://sentinelwebapp.netlify.app as the production dashboard origin for API CORS and Cognito callback/logout URLs. Set it in the ignored infrastructure/terraform.tfvars without a trailing slash; example configuration retains placeholders.

19. **Public deployment record.** Record the owner-reported successful production apply and its public resource identifiers in docs/PRODUCTION_DEPLOYMENT.md. Configure frontend build variables through the chosen deployment service and the embedded API hostname through existing USB provisioning. Keep credentials and state out of source control; cloud smoke tests and hardware release validation remain separate from the reported apply result.

## Change recorded 2026-10-24

20. **Observable modem startup on T-SIM7000G.** Hold DTR (GPIO25) low, probe the UART before pulsing PWRKEY, and initialize a responding modem without a forced software restart. This avoids toggling an already running modem after an ESP32 reset and distinguishes UART silence from SIM/initialization failure. Keep probes bounded and log only fixed status messages and SIM status, never AT traffic or credentials. Based on LILYGO's ATdebug example and SIM7000G pin definitions; USB-only bench observations do not establish transmit power margin or hardware release readiness. Record physical results in docs/HARDWARE_VALIDATION.md.

21. **Queue names compatible with existing LittleFS images.** The connected board's filesystem records `name_max=32`; the original 48-character event filenames fail with `LFS_ERR_NAMETOOLONG`. Use 31-character names (eight hexadecimal timestamp digits, a separator, and the full 128-bit event ID encoded as 22 base64url characters). Keep IDs and event JSON unchanged, recover pending files using the new format, continue reading legacy `.json` names, and sort both formats by timestamp. Refuse to overwrite existing targets. Quarantine corrupt queue files in a separate directory without lengthening their basenames. Diagnose storage failures and report sent/accepted/expired counts without logging precise positions or credentials. Do not reformat deployed storage to fix filename incompatibility.

## Customer portal flow — 2026-11-08

- **Integrated Mini prototype:** keep the 30 x 40 mm PCB and evaluate an internal
  Taoglas FXP611 passive GNSS antenna and FXP40 cellular antenna in one plastic
  enclosure with an isolated battery cradle. Preserve the GNSS vendor's 10 mm
  metal clearance in the fit study. A 500 mAh custom protected pack needs 1 A
  discharge margin and a fully matched charging-temperature window; the existing
  BQ24074/direct B3380 NTC arrangement is not approved for 0–45 C cells. Exact
  passive MPN selection is tracked separately from electrical qualification.
  Prototype quantity remains 1–5; CAD fit-study exports do not release production.

- **Mini prototype sourcing:** user selected PCBWay for one assembled prototype,
  with an alternative quote for five maximum. Manufacturer-confirmed stack-up
  and RF geometry are required before final copper release. Select exact
  resistor MPNs without changing values/routing; retain an explicit procurement
  hold for capacitors, battery, power/RF review and assembly qualification.
  Engineering quotation is separate from fabrication authorization. No order
  or external message is implied by preparing the review package.

- Replace the fixed H6 dashboard with account-owned tracker selection, an empty-account welcome, two-step tag claiming/naming, resumable first-connection guidance, renaming, and a map-first detail view. Coordinates remain available as an accessibility/fallback input; safe zones use a map point, name and radius slider. One circular zone per tracker remains the supported scope.
- Enable Cognito self-registration with email confirmation. Add an owner-subject DynamoDB index (keys only), then consistently recheck each device's ownership before returning its public summary. No table scans or device secrets are available to the dashboard. Every device operation retains ownership checks; mutations condition on the owner as well.
- New unowned tags carry a separate random 256-bit setup code. Store only its SHA-256 digest; atomically assign ownership and consume the digest on claim. Manufacturing writes customer claim data separately from firmware credentials. Existing owner-provisioned devices remain usable without claiming. Manual setup-code entry is implemented; QR scanning and address search are deferred.
- Implement tracking policy v1 on ESP32: Everyday retains 10-second moving / 5-minute stationary targets; battery saver samples/uploads every 15 minutes; a 15/30/60-minute live request targets 10 seconds and automatically returns to the saved regular mode at UTC expiry. Local theft detection overrides saver. Existing continuous GNSS probing, retry backoff and durable acknowledged queue remain. No deep sleep or measured battery-life claim is introduced. Nordic Mini firmware is still a separate, unimplemented port.
- Expose mode controls only after firmware advertises tracking_policy_version=1. Version acknowledgments distinguish requested changes from confirmed settings; live expiry remains fixed when editing other settings. Refresh saved data does not command a new fix. Connection status accounts for saver cadence; zone status explicitly refers to the last recorded location and uncertain boundaries.
- External email/SMS/push delivery remains outside this implementation and is stated on the protection card. Dashboard activity still polls while open. This is not an unattended notification service. No cloud resources were applied, site published, or physical tracker flashed by this change.

## Shared repository handoff — 2026-11-28

- Add constituition.md as the requested project summary for collaborating agents.
  AGENTS.md and detailed subsystem contracts/validation remain authoritative.
- Share source and review artifacts; exclude local CAD history and downloaded
  tools/caches. Publication does not authorize deployment or manufacturing.
