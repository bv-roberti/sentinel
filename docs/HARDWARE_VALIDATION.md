# Hardware acceptance checklist

## Sentinel Mini A0 migration — 2026-11-02

Mini is a different board (nRF9151/MAX-M10S); ESP32 bench results below do not validate it. The shared-header relocation changes no pins, power, timing, queue algorithms, modem commands, TLS or sleep behavior. The Nordic port is not implemented or flashed.

- [ ] Verify custom board description, SWD/UART access, 3.0 V I/O and GPS UART direction against A0 CAD; USB-C is charging-only.
- [ ] Verify GNSS enable sequencing and no back-power through UART/PPS when its supply is off.
- [ ] Calibrate the 1 MΩ/330 kΩ ADC divider and validate supervisor cutoff, restart behavior and USB100/battery burst margin.
- [ ] Prove external flash durability, authenticated encryption, unique IDs and replay-safe per-event acknowledgment through sudden power loss.
- [ ] Validate Nordic TLS chain/hostname/time rejection and independent device provisioning; exercise no-GNSS cold boot without insecure fallback.
- [ ] Validate MAX-M10S acquisition and LTE coexistence with the actual battery, antennas and enclosure.
- [ ] Complete secure boot/debug restrictions/update recovery and a 72-hour soak before release; do not inherit ESP32 eFuse/NVS assumptions.

See `firmware/mini/README.md` and `hardware/sentinel-mini/VALIDATION.md` for migration and fabrication gates.

## Existing ESP32 board

All items below are **unverified on physical hardware** until an operator records board revision, modem firmware (`ATI`), carrier, date and measured results. A successful compile is not a substitute.

- [ ] Confirm exact T-SIM7000G PCB, WROVER module, pin mapping, flash size and antennas.
- [ ] Confirm regulated bike supply input limits, polarity, fusing, transient protection and safe installation; measure modem startup/transmit current and brownout margin.
- [ ] Register on actual LTE-M service; verify APN, roaming, signal loss, weak signal, modem restart, prolonged outage and recovery.
- [ ] Verify GNSS antenna bias command and outdoor cold/warm fix times. Compare CGNSINF speed units to measured movement and SIMCom documentation for installed firmware (TinyGSM comments are not sufficient). Calibrate HDOP-to-meter estimate.
- [ ] Measure capture intervals while moving and stationary, including successful TLS uploads and failed network registration; record worst-case gaps.
- [ ] Test GNSS jitter near geofence, motion threshold, boundary margin, delayed offline points, arm/disarm acknowledgment and configuration changes while uploading.
- [ ] Disconnect connectivity, record fixes, reboot and restore service; verify every durable event is uploaded exactly once in history. Retry the same batch and test an ambiguous HTTP timeout.
- [ ] Cut power during every queue phase: temporary write, flush, rename, response, configuration save, acknowledgment deletion. Confirm recovery/quarantine without erasing valid queued data.
- [ ] Fill queue and filesystem; verify explicit fault indication, retained old data, no destructive auto-format, successful backlog draining and bounded RAM usage.
- [ ] Reject incorrect CA, hostname mismatch, expired/not-yet-valid certificate and invalid clock; verify queued data retained. Exercise CA rotation before root expiry.
- [ ] Confirm cold boot without GNSS fix cannot bypass TLS time validation. Document how long telemetry can be unavailable indoors.
- [ ] Measure ADC readings against a multimeter at several cell voltages and load conditions; calibrate percentage curve. Dashboard must not label it traction-pack battery.
- [ ] Produce secure manufacturing bootloader/application images for the exact ESP32 revision; provision signing keys and flash/NVS encryption with a recovery plan. Verify release gate, physical flash dump confidentiality, no secret logging, and disabled unauthorized reflashing/debug paths.
- [ ] Verify LittleFS encryption and protected credential partition on the secured device; preserve queue through authorized credential rotation.
- [ ] Conduct a 72-hour soak, monitor heap/flash wear, modem stalls and power stability, and inspect missed fix/alert counts.
- [ ] Test weatherproofing, vibration, mounting, antenna placement, and service access on the bike.

Deep sleep, accelerometer interrupts, remote OTA, remote notification dispatch and recovery from physical tampering are not implemented or claimed in v1.

## Bench observation — 2026-10-24

- Connected USB serial: COM3, 115200 baud. Firmware identified itself as an unencrypted development build.
- Sent initial provisioning for device `h6` with Hologram APN `hologram`, empty cellular username/password, and the production API hostname. No credentials are included in this record.
- Verified Amazon Root CA 1 against the certificate SHA-256 published by Amazon Trust Services; a host-side TLS connection validated the API certificate chain and hostname. This does not establish on-device TLS success.
- Firmware advanced past provisioning and reported `Modem startup failed; inspect power, antenna, SIM and board revision.` A subsequent ESP32 reset again reached that failure without requesting provisioning, consistent with persisted settings.
- APN use, LTE-M registration, GNSS, on-device TLS, and cloud ingestion remain unverified because modem initialization failed. Exact PCB revision, modem firmware, and electrical measurements have not been established; no acceptance checkbox is completed by this observation.
- No firmware upload, filesystem initialization, or queue erase was performed.

### Follow-up USB-only startup test

- User photo shows T-SIM7000G marked `20-4-15`, with both antenna leads attached; user confirmed USB-only power and no battery.
- Updated startup to hold GPIO25 DTR low, probe AT before pulsing PWRKEY, and use modem initialization without a forced software restart. These changes were tested together; the result does not isolate a single root cause.
- `pio run -e h6-dev` passed. Uploaded only the application at `0x10000` with esptool; flash hash verification passed. Credential and LittleFS partitions were not written or erased.
- Live COM3 output after reset: initial AT probe received no response, PWRKEY was pulsed, then `Modem AT response OK; initializing modem and SIM.`, `Modem initialization OK.`, and `Tracker started. Credentials are never printed.` No provisioning prompt occurred.
- `pio test -e native` was attempted but could not build because host GCC/G++ were unavailable on PATH. No native test pass is claimed. `git diff --check` passed.
- UART communication and tracker startup now work on this USB supply. LTE-M registration, APN data connection, GNSS fix, on-device TLS, ingestion, and transmit power margin remain unverified. The hardware acceptance checklist remains open.

### Outdoor observation after startup fix

- User moved the USB-powered tracker outdoors. Passive COM3 observation (no intentional reset) showed repeated `Queue full or unavailable: retained old data; new fix not saved.` This message is emitted after a GNSS fix passes the firmware's validity checks, so valid GPS fixes were observed indirectly.
- Two `Sync OK; 0 queued.` messages confirmed successful cellular data and authenticated HTTPS application exchanges with the configured backend. They do not establish that any location was uploaded: position saving continued to fail, and the acknowledged batch contents were not inspected.
- Queue persistence is now the outstanding failure. The generic message can mean capacity, free space, a retained pending file, or a file operation failure; no specific cause is established. No data was erased or filesystem formatted during this observation. Power margin, outage recovery, location ingestion, and the full hardware checklist remain open.

### Queue diagnosis and recovery validation

- Backed up the complete LittleFS partition (`0x217000`, length `0x1e9000`) to a private local directory outside the repository before repair. The backup contains one complete pending event and an empty queue.
- Inspection with LittleFS reported `name_max=32`. Reproduced `LFS_ERR_NAMETOOLONG` when committing the original 48-character basename in an in-memory copy of that backup. A 31-character timestamp/base64url-ID name successfully recovered the exact same JSON. The original backup was unchanged.
- The reboot's generic `LittleFS mount failed` message covered queue recovery as well as mounting: the backup mounts correctly, and the pending-file rename is the failing operation. No filesystem initialization or reformat is required.
- Native firmware suite passed all five tests after adding the already installed MinGW compiler to this process's PATH, including compact-name encoding, preservation of ID bits, maximum timestamp, legacy ordering, and exclusion of quarantine/temp names.
- An independent check decoded 1,000 generated C++ filenames with Python's base64url decoder: all were 31 characters, unique for the test IDs, and preserved all 128 ID bits.

### Live recovery, ingestion, and dashboard verification

- Final `h6-dev` build passed using the external build directory `C:\Users\tutuw\.cache\h6-firmware-build`. Application-only flash at `0x10000` passed esptool hash verification; no credential or filesystem partition was flashed. Earlier redundant builds were interrupted; no final release (`h6`) build is claimed for this queue change.
- Physical serial output confirmed `Queue pending record recovered.`, successful modem initialization, `GPS position saved to queue.`, and `Sync OK; sent=2 accepted=2 expired=0; 0 queued.` The recovered pending event and one new position were accepted by AWS.
- On 2026-10-24 at approximately 11:25 AM America/Los_Angeles, the signed-in production dashboard at https://sentinelwebapp.netlify.app/ showed `Tracker online`, `GPS signal Acquired`, reported accuracy ±5 m, current speed 0 km/h, and a fresh last-contact/location timestamp. Coordinates changed from the old stored location to the new physical-device fix. The Locate bike control was used to center the map. Exact coordinates are omitted from this public record.
- Battery displayed 0% with no battery installed; this is not evidence of a failed cellular connection. No ride was yet listed for this stationary check. Motion/ride history, geofence alerts, prolonged outages, power-fail recovery, negative TLS cases, and the full release checklist remain unverified.

## Tracking policy v1 checklist — 2026-11-08 (not physically run)

The portal introduces configurable sample/upload timing and fixed UTC live-session expiry. Complete these checks before releasing the updated firmware to customers; native tests and successful builds do not satisfy them.

- [ ] Verify Everyday moving/stationary targets (10 s / 5 min), saver (15 min), and live (10 s), including modem stalls and retry backoff. Record observed timing rather than treating targets as deadlines.
- [ ] Request live while stationary/in saver; verify next-sync delivery, subsequent config acknowledgment, 15/30/60-minute expiry and return to the prior regular mode. Verify expiry over reset and prolonged outage; an expired request must not restart a session.
- [ ] Verify protection motion/geofence override in saver; check GPS uncertainty and delayed-upload behavior. Explain that this is not a guaranteed immediate alert or remote wake.
- [ ] Measure current draw and usable runtime for each mode with the actual battery and SIM/carrier. GNSS continues probing; deep sleep remains disabled. Do not infer battery savings from fewer uploads alone.
- [ ] Interrupt power during configuration persistence and queued uploads; confirm previously stored fixes survive until acknowledged and last applied configuration recovers.
- [ ] Repeat certificate-chain, hostname and validity negative tests; confirm TLS has no insecure fallback after a mode change or reboot.
- [ ] Verify old firmware remains usable for basic protection and reports no mode capability; test downgrade with a previously saved saver/live configuration.
