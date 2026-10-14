# API contract (v1)

All timestamps are integer Unix UTC seconds. Coordinates use WGS84 degrees, speed km/h, radius/accuracy meters. JSON only, maximum 64 KB. IDs match `[A-Za-z0-9_-]{1,64}`. Times more than 120 seconds in the future are rejected. Poll dashboard status every 15 seconds; routes/alerts every 60 seconds.

| Endpoint | Authentication | Result |
| --- | --- | --- |
| `POST /v1/devices/{id}/positions` | Device bearer token | Batch ingestion, heartbeat, configuration |
| `GET /v1/devices/{id}/status` | Cognito access token, `openid` scope, device owner | Last known position, telemetry, configuration |
| `GET /v1/devices/{id}/positions` | Same dashboard auth | Historical fixes |
| `GET /v1/devices/{id}/alerts` | Same dashboard auth | Theft alert windows |
| `PUT /v1/devices/{id}/config` | Same dashboard auth | Optimistic versioned update |

## Ingestion

```json
{
  "positions": [{"id":"a-unique-immutable-event-id","timestamp":1791676800,"lat":37.7694,"lon":-122.4862,"speed_kph":14,"battery_pct":83,"accuracy_m":10}],
  "gps_status":"fix",
  "battery_pct":83,
  "config_version":0
}
```

An empty positions array is a heartbeat; `gps_status` is `fix`, `searching`, or `unknown`. Maximum 50 events; firmware sends 20. Each sample ID and payload must stay immutable across retries. A changed payload using an existing ID returns 409. Repeated identical events return successful acknowledgments. Markers and position writes are atomic; retries repair an interrupted latest-position update. Batches are deliberately not atomic as a whole: retry the unchanged batch after any error, including ambiguous timeouts.

Response: `{ "accepted": ["id"], "expired": [], "config": {"armed":false,"geofence":null,"version":0,"armed_since":0}, "server_time":1791676800 }`. Delete queued data only when its ID is in `accepted` or `expired`. `expired` means older than 30 days and is a terminal rejection, never a stored position. A 409 requires operator investigation; do not discard a conflicting event automatically.

Device tokens are 256-bit random secrets hashed with SHA-256 server-side. Constant-time digest comparison and device enable/revoke checks are independent of Cognito. Dashboard users cannot call the device endpoint using their dashboard token.

## History

Query: `start`, `end`, `limit` (1–1000), `cursor`. Default last 24h. Keep the same start/end while paging. Follow `cursor` until null, even when a page has zero visible items. Bounds are clamped to the last 30 days and current time, regardless of TTL cleanup. Positions are chronological; alerts are newest first. Response includes `items`, `cursor`, `start`, `end`. Cursors are validated against the authorized device and query bounds; they are not credentials.

## Protection

PUT body: `{ "armed":true,"version":0,"geofence":{"lat":37.7694,"lon":-122.4862,"radius_m":200} }`. Use `geofence:null` to remove it. A stale version returns 409; refresh first. Radius: 50–50000 m. Cloud configuration takes effect immediately for subsequent ingestions; the physical tracker receives it during its next successful synchronization. `reported_config_version` is the last version the device reported having, not proof of physical protection.

Motion threshold is 3 km/h. Geofence crossing requires distance greater than radius plus reported accuracy. Fixes with uncertainty above 100 m do not trigger alerts. Offline samples older than the most recent protection change do not trigger against new settings. One alert row per device, five-minute window, configuration version and trigger combination coalesces repeated triggers; the last ingested triggering event in that window is shown. Alerts record event time and receive time so delayed delivery is visible. These are in-dashboard records; no SMS/push dispatch is configured.

Status `online` means a heartbeat was received within seven minutes. This tolerates the stationary five-minute interval and does not imply a fresh GPS fix. The last known location is retained indefinitely until device deletion; it is not history and has no TTL.

Errors use `{ "error":"message" }` and 400/401/404/409/413/503. 503 is safe to retry with exponential backoff. API Gateway may independently return 401/403/429.
