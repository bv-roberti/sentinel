# Hardware acceptance checklist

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
