# Tracker backend

The HTTP API Lambda handler in `app/handler.py` serves two separately authorized surfaces: per-device ingestion and account-owned dashboard operations. Terraform assigns distinct runtime roles and JWT-protected dashboard routes. All dashboard device reads check ownership; config/profile writes condition on ownership too.

Run `python -m pytest` and `ruff check app scripts tests` here after installing `requirements-dev.txt`. `scripts/local_server.py` runs the real handler against in-memory Moto on loopback only. It is not a deployment entry point.

## Account and setup contract

- `GET /v1/devices`: query the keys-only `owner-devices` index by the authenticated access-token subject, then consistently recheck each base-table owner. Return only ID, display name, battery and last contact. Index propagation may briefly delay listing a newly claimed tag; the claim response lets the UI open it immediately.
- `POST /v1/devices/claim`: accept `device_id`, `claim_code`, `name`; atomically assign an enabled unowned device and remove its setup-code digest. An unknown, invalid or already-owned claim cannot transfer ownership. No provisioning/firmware secret enters this contract.
- `PUT /v1/devices/{deviceId}/profile`: validate and update the display name (1–60 characters).
- Existing status/config/history routes retain owner authorization, optimistic config versions, 30-day history visibility, replay-safe ingestion and monotonic latest position.

New tags can be manufactured without `--owner-sub` using `scripts/provision_device.py`. The separate ignored customer claim file contains only setup data; the firmware file contains the separate device credential. Never send firmware credentials to the customer portal or put either file in Git. Existing owner-assigned tags remain compatible.

## Tracking configuration

`tracking_mode` is `everyday` or `saver`. A request-only `live_minutes` of 15, 30 or 60 sets `live_until` to an absolute UTC expiry; 0 stops the temporary session. Unrelated edits preserve expiry. Firmware returns to the saved regular mode after expiry, even without another cloud connection. A live request can expire before delivery during an outage.

Device payloads advertise `tracking_policy_version: 1` when supported. Legacy payloads default to 0 and cannot enable mode changes. `config_version` is the device's acknowledgment of the applied configuration, not evidence that it currently has GPS or connectivity. A named geofence remains a single circle. Alerts are stored for the portal; external notification delivery is not implemented.
