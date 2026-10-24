# Sentinel handoff — 2026-10-24

## Where we left off

The physical tracker successfully completed **GPS → durable queue → Hologram cellular → AWS → published dashboard** on USB-only power. The user will obtain a compatible battery and return for mobile testing.

- Dashboard: https://sentinelwebapp.netlify.app/
- Hardware: LILYGO T-SIM7000G marked `20-4-15`, SIM7000G modem, USB serial COM3 at 115200 baud during this session.
- Installed firmware: current `h6-dev` application, bench use only. No battery was installed.
- APN: `hologram`, blank username and password. Provisioning is persisted; normal application updates do not require reprovisioning.
- Final serial evidence: `Queue pending record recovered.`, `GPS position saved to queue.`, and `Sync OK; sent=2 accepted=2 expired=0; 0 queued.`
- Signed-in production dashboard verified online status, acquired GPS, reported accuracy ±5 m, stationary speed, and a newly updated location at approximately 11:25 AM America/Los_Angeles. No precise coordinates are recorded here.

## What changed

1. Modem startup now holds DTR GPIO25 low, checks AT before pulsing PWRKEY, and initializes without a forced modem restart. This resolved startup on the connected USB-powered board; the combined change does not isolate one cause.
2. The existing LittleFS image has a 32-character filename limit. Old queue names were 48 characters, so a valid pending GPS record could not be committed or recovered. New names are 31 characters and preserve all timestamp/ID information. Legacy names remain readable and pending data recovers without formatting.
3. Serial diagnostics distinguish queue failures and report sent, accepted, expired, and remaining counts. Corrupt records can be quarantined without exceeding filename limits.
4. Added native regression tests and updated architecture/hardware records. No backend or dashboard application change was needed for this fix.

## Checks actually completed

- Five native firmware tests passed (including filename encoding, ID preservation, and legacy ordering).
- Independent round-trip test of 1,000 C++ filenames passed.
- Reproduced the original filename error in an in-memory copy of the physical filesystem backup, then recovered the pending JSON unchanged using the compact name.
- Final `h6-dev` build passed. Application-only USB flash passed hash verification.
- Physical modem startup, GPS fix, recovery of one pending event, AWS acceptance of two positions, and fresh production-dashboard data were observed.
- No full release-security, battery, motion, outage, negative-TLS, or endurance validation is implied. See [the detailed hardware log](HARDWARE_VALIDATION.md).

## Resume with a battery and a ride

1. Verify the battery type, dimensions, polarity, and connection against the exact board's manufacturer documentation before installing it. Power down before installation. No specific battery was selected or validated in this session.
2. Keep the board and connections protected, attach both antennas, then verify startup on USB plus battery and battery-only power. Record resets or modem failures. The dashboard battery percentage is an uncalibrated tracker-cell estimate, not the bike's traction battery; 0% during this session reflected no installed cell.
3. Obtain an outdoor GPS fix and confirm `GPS position saved to queue.` followed by `Sync OK` with nonzero accepted positions. In the dashboard, check the fresh timestamp and use **Locate bike** to center the map.
4. Take a short safe ride, then inspect **Ride history**. Sampling targets are every 10 seconds while moving and for 60 seconds afterward, otherwise every 5 minutes. Dashboard refresh is every 60 seconds; **Refresh** requests an immediate read. Blocking modem operations can delay these targets.
5. Test arm/disarm acknowledgment, controlled geofence exit, loss of connectivity and backlog recovery. Never format storage to resolve a queue error. Record results in the hardware checklist; do not tick off untested items.

## Future updates

- Backend: deploy through the existing AWS/Terraform process. Preserve device/dashboard authentication boundaries and API compatibility. A compatible backend update does not require reflashing.
- Dashboard: deploy separately to Netlify; `VITE_*` values are public and must never contain credentials.
- Firmware: build and flash over physically controlled USB. Remote OTA is not implemented. Preserve the existing partition layout and upload only the application for routine updates; **never run `uploadfs`, erase-flash, or reprovision merely to update code**.
- Existing arm/disarm and geofence settings sync through the backend without firmware changes.
- The stock `h6` release image deliberately halts without secure manufacturing support. `h6-dev` is not a production-secured bike deployment.

### Local Windows build commands

From the repository root, using the toolchain installed during development:

```powershell
$env:PATH = "$env:USERPROFILE/.platformio/packages/toolchain-gccmingw32/bin;" + $env:PATH
$env:PLATFORMIO_BUILD_DIR = "$env:USERPROFILE/.cache/h6-native-build"
& "$env:USERPROFILE/.platformio/penv/Scripts/python.exe" -m platformio test -d firmware -e native

$env:PLATFORMIO_BUILD_DIR = "$env:USERPROFILE/.cache/h6-firmware-build"
& "$env:USERPROFILE/.platformio/penv/Scripts/python.exe" -m platformio run -d firmware -e h6-dev
```

Use separate build directories for host tests and firmware builds to avoid unnecessary rebuilds; keep generated outputs outside OneDrive. The firmware README describes upload and provisioning prerequisites. Close any serial monitor before flashing.

## Private local artifacts

Provisioning JSON, the downloaded CA PEM, raw flash backup, and dashboard screenshot are intentionally not committed. Device credentials remain on the tracker. The queue backup and verification screenshot are under `%LOCALAPPDATA%\SentinelBench` with restricted NTFS permissions. Keep that backup private: it contains location data. Do not paste tokens into chat or Git.
