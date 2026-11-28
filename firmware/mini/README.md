# Sentinel Mini firmware migration

Status: migration boundary and hardware contract only. **No Nordic executable or flashable firmware is implemented here yet.** Existing ESP32 firmware remains in `../src`, with unchanged PlatformIO target names and provisioning flow.

The A0 PCB uses nRF9151 as both application processor and cellular modem; it has no ESP32 or SIM7000. Its separate MAX-M10S supplies GNSS. This choice consolidates the processor/modem for the compact board but requires a platform port. Keeping ESP32 would require revising the PCB and layout, not selecting another build flag.

Use Nordic's [nRF Connect SDK/Zephyr support for nRF91](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/app_dev/device_guides/nrf91/index.html). Select and pin a supported stable SDK/toolchain/modem-firmware combination before implementation. The nRF9151 DK board target is not the custom A0 board; it cannot be flashed unchanged as the final Mini configuration.

## Split

| Area | Keep/share | Implement separately for Mini |
| --- | --- | --- |
| Tracking | `../common/include/tracker_core.h` cadence and geofence logic | Hardware time, fix acquisition and scheduling |
| Cellular | Existing HTTPS API and authentication contract | Nordic modem initialization, LTE-M/APN registration and sockets; no SIM7000 UART/PWRKEY sequence |
| GNSS | Event fields and validity policy | MAX-M10S UART parsing, fix quality/time and PPS; do not use Nordic internal GNSS accidentally |
| Queue | Event IDs, acknowledgment semantics, filename helpers | External SPI NOR filesystem, atomic persistence, authenticated encryption and power-cut recovery |
| TLS/identity | Certificate/hostname/time validation; separate device identity | Replace ESP_SSLClient, Preferences/NVS and ESP32 security gates with verified Nordic mechanisms |
| Power | No unvalidated deep sleep | GNSS enable, battery ADC, charger status, brownout behavior and measured sleep policy |
| Provisioning | Credential schema can remain compatible | New protected transport/storage; USB-C on A0 is charging-only |
| Backend/UI | Preserve existing ingestion/dashboard contracts | No backend rewrite required solely for the processor change; provision a distinct device identity |

The shared `h6` C++ namespace is retained for source compatibility; it does not select hardware.

## A0 pin contract (review against CAD before device-tree implementation)

| MCU signal | nRF9151 GPIO | Direction from MCU |
| --- | --- | --- |
| GPS_TX (receiver TX) | P0.00 | UART RX input |
| GPS_RX (receiver RX) | P0.01 | UART TX output |
| GPS_PPS | P0.02 | Input |
| FLASH_CS / CLK / MOSI / MISO | P0.03 / .04 / .05 / .06 | Output / output / output / input |
| GPS_ENABLE | P0.07 | Output; keep low until rails/configuration are ready |
| UART_TX / UART_RX service | P0.08 / .09 | Output / input |
| CHARGE_N / USB_GOOD_N | P0.10 / .11 | Active-low status inputs |
| BAT_SENSE | P0.13 | Analog input; confirm SAADC channel in product specification |

Battery divider is 1 MΩ over 330 kΩ: nominal multiplier 4.0303, **not the ESP32 firmware's 2.0**. Validate acquisition time, ADC reference/gain and calibration; percentage is not reliable without a selected cell and load characterization. GPIO rails are 3.0 V.

SWD is on TP6/TP7, reference voltage TP5, ground TP4, reset TP8; service UART TX/RX TP9/TP10. USB-C does not expose serial or a USB bootloader. Use an appropriate SWD probe and 3.0 V-compatible UART interface; agree a non-echoing provisioning procedure. Never drive the board from a 5 V UART.

The supervisor controls SYSTEM_ENABLE externally. Firmware cannot keep running below that cutoff to finish a write, so persistence must tolerate abrupt loss. When switching GNSS off, configure UART/PPS pins to avoid back-powering the receiver.

## Implementation sequence and acceptance

1. Pin supported SDK/toolchain; implement custom board description and SWD/UART-only bring-up. Verify rail/pin contract on first hardware before enabling radio or charging assumptions.
2. Bring up MAX-M10S, SPI NOR and calibrated ADC independently. Prove power-cut-safe storage and protected identity before saving real locations.
3. Implement cellular/TLS transport, negative certificate tests and cold-boot time policy. Never add an insecure fallback for no-fix startup.
4. Integrate shared tracking policy, replay-safe uploads and per-event acknowledgment. Test outage/reboot, queue full, retry and stale-fix behavior.
5. Add validated low-power behavior, secure boot/update/recovery and manufacturing procedures. Run the Mini section of `../../docs/HARDWARE_VALIDATION.md`.

No current device was flashed, no credentials were migrated and no physical tests establish Mini support.

## Verification of the split — 2026-11-02

- Shared header implementations match their previously tracked contents exactly (line-ending normalization only); compatibility wrappers are the only existing source edits.
- `pio test -e native`: all five tests passed using the installed MinGW compiler.
- `pio run -e h6-dev`: passed, 24,040 bytes RAM and 506,033 bytes flash. Used the existing external build directory `C:/Users/tutuw/.cache/h6-firmware-build`; an earlier redundant in-repository build was interrupted.
- `git diff --check`: passed. No Nordic build, release ESP32 build or physical flash/test was performed.
