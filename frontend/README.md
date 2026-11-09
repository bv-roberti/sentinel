# Portal frontend

React/TypeScript with MapLibre. Run `pnpm --filter @h6/dashboard dev`, `test`, or `build` from the repository root. Copy `.env.example` for local development only; every `VITE_*` variable is public. Production auth uses Cognito authorization-code + PKCE.

- `App.tsx`: account device list, selection, per-device polling, connection checklist, location/history/protection views. Selecting another tracker remounts its detail state and cancels previous requests.
- `Editors.tsx`: setup-code claiming and naming, rename, regular/live mode requests, named safe-zone map/radius editing.
- `Dialog.tsx`: native modal dialog with focus containment and Escape dismissal.
- `presentation.ts`: freshness, contact and accuracy-aware last-location labels.
- `api.ts`: explicit per-request device identity; follows history pagination. There is no build-time fixed tracker ID.

The API must supply account routes `GET /v1/devices` and `POST /v1/devices/claim`, plus each owned device's status, profile, config, positions and alerts routes. A saved configuration is desired cloud state; only `reported_config_version` confirms tracker application. `tracking_policy_version >= 1` enables mode requests. Refresh fetches stored data and does not wake a tracker.

One safe zone per tracker is supported. External notifications, QR scanning and address search are not included. Mode timing and battery life depend on firmware/hardware validation; do not substitute UI tests for those checks.
