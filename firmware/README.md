# LILYGO T-SIM7000G firmware

This remains the existing **ESP32 + SIM7000G** application. The custom Sentinel Mini PCB instead uses **nRF9151 + MAX-M10S** and needs a separate port; see [Mini migration](mini/README.md). Hardware-independent logic now lives in [common/](common/README.md), with compatibility includes preserving this application's build paths. No Mini firmware image exists yet.

Target: ESP32-WROVER-B with SIM7000G. Verify your PCB revision against the [LILYGO schematic](https://github.com/Xinyuan-LilyGO/LilyGO-T-SIM7000G/tree/master/schematic). The firmware assumes modem RX/TX 26/27, power key 4, active-low LED 12, battery ADC 35, and GNSS antenna power through modem GPIO4. USB serial is 115200 baud.

Modem DTR is held low on GPIO25 to keep its UART awake. Startup probes AT before pulsing the power key, then initializes the modem and SIM. Serial status distinguishes no UART response from initialization failure; neither alone proves insufficient USB power. Startup follows the pin mapping and DTR guidance in [LILYGO ATdebug](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/tree/main/examples/ATdebug).

## Bench setup

Install Python 3.13 and `pip install platformio==6.2.0 pyserial`. Attach LTE and GNSS antennas, a suitable SIM with active LTE-M service, and a properly oriented supported backup cell. Use a regulated supply designed for modem current peaks. Do not connect the H6 traction battery directly; choose a fused, protected DC-DC supply rated for its actual pack voltage and transients. Consult a qualified installer for bike wiring.

```sh
pio run -e h6-dev
# On a NEW board only: initialize the filesystem before storing any offline data.
mkdir data
pio run -e h6-dev -t uploadfs
pio run -e h6-dev -t upload
pio device monitor -b 115200
```

Run these commands in `firmware/`. Close the serial monitor before provisioning. `uploadfs` replaces the entire queue; never run it on a tracker with unsynchronized data. Empty `data/` is intentionally ignored. A mount failure halts and never auto-formats.

Use `backend/scripts/provision_device.py` first to generate `provision-h6.json`, then obtain the current public root CA for your API endpoint from the CA's official source. For a normal AWS API Gateway endpoint, inspect the chain and select the matching [Amazon Trust Services root](https://www.amazontrust.com/repository/). Verify its fingerprint independently. Public root certificates are not secrets, but this repository ignores PEM files to reduce the chance of private-key commits.

```sh
python scripts/provision.py --port COM5 --file ../provision-h6.json \
  --host API_ID.execute-api.us-west-2.amazonaws.com --apn YOUR_CARRIER_APN --ca /path/to/root-ca.pem
```

On Linux use the actual `/dev/ttyUSB*` port. Reset the board after the script starts if necessary. Provisioning sends a single JSON object with `device_id`, `token`, `host` (hostname only, max 63 characters), `apn`, and `root_ca`. The firmware never echoes it. Credentials are only accepted when the dedicated credential namespace is empty/invalid. Treat the generated file as a secret; Windows requires restricting its NTFS ACL in addition to the script's Unix mode setting. Delete it once safely provisioned.

To rotate: disable the device, generate a new credential with `--rotate` after removing the old local credential file, and clear **only** the `tracker` namespace in the `secure` NVS partition through a trusted maintenance build or secure manufacturing process. Do not erase the full chip or LittleFS queue. Reprovision over physically controlled USB and restore service. Firmware does not expose an unauthenticated remote provisioning endpoint.

## Release security gate

`pio run -e h6` compiles the release gate with the stock framework; that binary deliberately halts because the prebuilt framework lacks `CONFIG_NVS_ENCRYPTION` and secure-boot configuration. **A secured board alone is insufficient: rebuild the framework and bootloader with the matching ESP-IDF security configuration before producing a usable release image.** The source then uses encrypted NVS in a dedicated partition and an encrypted LittleFS partition, and checks hardware secure boot/flash encryption. Build/configure a signed bootloader using the appropriate ESP-IDF + Arduino-as-component toolchain, provision and protect NVS keys, sign/encrypt compatible application and filesystem images, and validate upgrade/recovery before irreversible eFuse changes. Enabling security can make normal serial uploads unavailable. This repository never burns eFuses automatically. Keep `h6-dev` off deployed bikes. Secure manufacturing is an outstanding hardware release task, not completed by this application build.

TLS 1.2 is performed on ESP32 with ESP_SSLClient over TinyGSM's TCP connection. The configured CA, hostname, and certificate dates are validated. A valid GNSS UTC fix is required after cold boot before HTTPS. No `setInsecure` or plaintext API fallback is used. Test an incorrect CA, wrong hostname and invalid date; all must fail without deleting the offline queue.

## Runtime behavior

- GNSS probe target: 2 seconds. Capture target: 10 seconds moving, 5 minutes stationary, 60-second motion hold after the last ≥3 km/h fix.
- Cellular: LTE only, CAT-M preferred. Validate carrier support, bands, APN, SIM PIN requirements and roaming. This v1 expects an unlocked SIM and an APN without username/password.
- Queue: up to 2048 immutable samples, atomic files, oldest first, batches of 20. Acknowledgments and explicit expiration release files. HTTP errors, malformed responses and unknown acknowledgments retain data. Full storage signals a fault and retains older data. Backoff doubles to five minutes; successful connections drain the backlog.
- Queue filenames fit existing LittleFS images with a 32-character name limit. Pending records recover into compact 31-character names without changing their JSON or event IDs; legacy `.json` names remain readable. Corrupt queued records move to `/quarantine/`. Do not use `uploadfs` to repair a pending-file error.
- Configuration is cached in NVS and evaluated locally. Backend generates authoritative alerts. Apply acknowledgment is reported on the following synchronization.
- Battery is an approximate backup-cell percentage. Calibrate ADC divider/attenuation and cell curve; TinyGSM's GNSS HDOP is converted to estimated meters using 5 m UERE. Neither is a measured precision guarantee.
- Blocking modem connection attempts can extend sampling intervals. GNSS, modem and TLS share a serial path; no real-time guarantee is claimed during outages. Future work can move to nonblocking modem state machines.
- Deep sleep is disabled. Motion sensor interface is present, but there is no accelerometer on this implementation.

Run `pio test -e native` for timing/geofence core tests on a host with GCC. Native tests do not validate modem commands, filesystem power-fail safety, flash encryption or electrical behavior. Complete [the hardware checklist](../docs/HARDWARE_VALIDATION.md) before deployment.

Tracking policy v1 (`include/tracking_policy.h`) adds saver and UTC-expiring live sessions to the ESP32 application. It changes sample/upload timing, not GNSS power or sleep. Complete the new checklist in `docs/HARDWARE_VALIDATION.md` before field release. Firmware advertises capability independently from its applied config version so older firmware does not expose unsupported portal controls.
