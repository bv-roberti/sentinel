# Sentinel · h6-gps-tracker

GPS tracking and theft awareness for a HiKNiGHT H6 electric bike, using a LILYGO T-SIM7000G. A TypeScript React dashboard, Python 3.13 serverless API, DynamoDB storage, Terraform infrastructure, and PlatformIO firmware live in one repository.

**Resume here:** [2026-10-24 session handoff](docs/SESSION_HANDOFF.md) — live GPS uploads and dashboard updates verified on USB power; battery and ride testing next.

**V1 provides:** a map, telemetry/freshness status, historical routes and inferred trips, arm/disarm, circular geofences, alert history, separate device/owner authentication, offline batch replay, and deployment workflows. Hardware acceptance and an authenticated live AWS deployment are separate release gates; see [VALIDATION.md](VALIDATION.md).

```text
SIM7000G + ESP32 ── verified HTTPS / device token ──┐
                                                  HTTP API → Lambda → DynamoDB
Netlify / React ── Cognito PKCE / owner JWT ───────┘              ├ Devices (durable latest)
                                                               ├ Positions + dedup (30d)
                                                               └ Alerts (30d)
```

| Directory | Responsibility |
| --- | --- |
| `firmware/` | Cellular/GNSS, durable offline queue, TLS, secure provisioning |
| `backend/` | Ingestion, history, protection, owner checks, simulator/local API |
| `frontend/` | React/Vite/MapLibre dashboard, Cognito PKCE, polling |
| `infrastructure/` | Terraform configuration and mocked security assertions |
| `docs/` | API contract and physical acceptance checklist |

## Run the vertical slice locally

Prerequisites: Python 3.13, Node.js 24, pnpm 11.25.0. Install pnpm through Corepack or its official installer. No AWS account or Docker is needed for local emulation.

```sh
git clone https://github.com/bv-roberti/sentinel.git
cd sentinel
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r backend/requirements-dev.txt
pnpm install --frozen-lockfile
```

In terminal 1:

```sh
cd backend
python -m scripts.local_server
```

In terminal 2, from the repository root:

```sh
python backend/scripts/simulate.py --count 12 --interval 10
```

In terminal 3:

```sh
# PowerShell: Copy-Item frontend/.env.example frontend/.env
cp frontend/.env.example frontend/.env
pnpm dev
```

Open [the local dashboard](http://localhost:5173). The simulator posts authenticated GPS fixes to the real handler, stores them in Moto's in-memory DynamoDB, and the map polls them. Local data resets with the server. It binds only to loopback and accepts the explicit local development dashboard token. `VITE_LOCAL_AUTH` has no effect in a production build. Arm protection, define a safe zone away from the simulator, then send another sample to test alerts.

## Deploy AWS

For the deployed production resource IDs and frontend/device connection steps, see [Production deployment](docs/PRODUCTION_DEPLOYMENT.md).

Use Terraform 1.13+ and AWS CLI v2 with SSO/a named profile. The tested Terraform version is 1.13.5. Choose your final Netlify HTTPS origin first. Follow [infrastructure/README.md](infrastructure/README.md) for state storage and complete deployment details.

```sh
aws sso login --profile YOUR_PROFILE
# PowerShell: $env:AWS_PROFILE='YOUR_PROFILE'
export AWS_PROFILE=YOUR_PROFILE
cd infrastructure
cp terraform.tfvars.example terraform.tfvars
# Edit dashboard_origin and aws_region.
terraform init
terraform validate
terraform test
terraform plan -out=production.tfplan
terraform apply production.tfplan
terraform output
terraform output -json frontend_environment
```

Terraform packages the Lambda source and creates the on-demand tables, two narrowly permissioned functions, HTTP API, Cognito login, and 30-day logs. Historical TTL is 30 days from capture; reads independently enforce that window. Current device state has no TTL. Data tables and the user pool have service deletion protection and Terraform `prevent_destroy` guards. Protect state and plan files; neither belongs in Git. Use a separately bootstrapped private S3 state bucket with encryption, versioning and native locking for shared/CI use.

Create the owner through Cognito (self-signup is disabled):

```sh
aws cognito-idp admin-create-user --user-pool-id USER_POOL_ID --username YOUR_EMAIL \
  --user-attributes Name=email,Value=YOUR_EMAIL Name=email_verified,Value=true
aws cognito-idp admin-get-user --user-pool-id USER_POOL_ID --username YOUR_EMAIL
```

Use the returned `sub` as `OWNER_SUB`; complete Cognito's invitation/password flow. Provision a device:

```sh
python backend/scripts/provision_device.py --table DEVICES_TABLE --device h6 --owner-sub OWNER_SUB
```

This creates a random token, saves only its digest server-side, and writes the original into the ignored `provision-h6.json`. Protect its file permissions (restrict the ACL on Windows) and delete after secure serial provisioning. To rotate, remove the old local file first and add `--rotate`; old credentials stop working. To revoke, set the device's `enabled` attribute to false with authorized administrative tooling.

Test the deployed vertical slice before hardware integration:

```sh
# Set DEVICE_TOKEN securely in your shell using the provisioned value; do not put it in command history.
python backend/scripts/simulate.py --url https://API_ID.execute-api.us-west-2.amazonaws.com --device h6
```

Sign into the deployed dashboard as the provisioned owner and confirm the position. Check history, a duplicate retry, geofence behavior, and unauthorized access. Unit tests cannot verify live AWS IAM, JWT discovery, CORS, or TLS routing.

## Deploy the dashboard to Netlify

Import this monorepo in Netlify with repository root as base directory. `netlify.toml` builds `frontend/` and publishes `frontend/dist`, with SPA routing and security headers. Set the following **public** variables from Terraform outputs:

```dotenv
VITE_API_URL=https://API_ID.execute-api.us-west-2.amazonaws.com
VITE_LOCAL_AUTH=false
VITE_COGNITO_AUTHORITY=https://cognito-idp.us-west-2.amazonaws.com/USER_POOL_ID
VITE_COGNITO_CLIENT_ID=USER_POOL_CLIENT_ID
VITE_COGNITO_DOMAIN=https://COGNITO_DOMAIN.auth.us-west-2.amazoncognito.com
VITE_MAP_STYLE_URL=https://YOUR_TILE_PROVIDER/style.json
```

Use the actual `cognito_domain` Terraform output, including `https://`. Terraform `dashboard_origin` must exactly match the dashboard origin; callback/logout URLs use its trailing `/`. Apply Terraform changes if the Netlify domain changes, then rebuild the frontend when environment variables change. Use one deployment path: Netlify Git integration **or** the manual GitHub dashboard workflow.

The default map uses attributed OpenStreetMap raster tiles for light evaluation. Production should use a provider whose terms/capacity match your use; configure `VITE_MAP_STYLE_URL` and any browser-safe, domain-restricted key. Never put private credentials into a frontend variable. External map and font services receive normal browser requests.

## Hardware and firmware

Follow [firmware/README.md](firmware/README.md) for assembly assumptions, flashing, USB credential provisioning, and release security. Both TLS validation and protected storage are mandatory for a release. The development image explicitly permits plaintext storage only for bench tests. The release application refuses to operate without secure boot and flash encryption; secure manufacturing and NVS key provisioning must be validated on the real board.

Read [docs/HARDWARE_VALIDATION.md](docs/HARDWARE_VALIDATION.md) before installing on a bike. No physical SIM7000G, carrier, power circuitry, GPS accuracy, flash endurance, secure-boot manufacturing, or battery calibration is claimed tested by software builds.

## Tests and CI/CD

```sh
pnpm build
pnpm test
terraform -chdir=infrastructure validate
terraform -chdir=infrastructure test
cd backend
python -m pytest -q
python -m ruff check .
cd ../firmware
pio test -e native
pio run -e h6 -e h6-dev
```

Native firmware tests require GCC. GitHub Actions uses Python 3.13 and Node 24, tests backend, frontend and Terraform, builds dashboard and both firmware configurations, and uploads artifacts. Manual Terraform-plan and dashboard-deploy workflows use a GitHub `production` environment; configure branch restrictions and any desired required reviewers in GitHub settings.

For AWS OIDC, create the GitHub identity provider and a role whose trust policy restricts `aud` to `sts.amazonaws.com` and `sub` to `repo:bv-roberti/sentinel:environment:production`. Grant the planning role read access to relevant AWS resources and access to its private S3 state/lock objects. Set `AWS_DEPLOY_ROLE_ARN`, `AWS_REGION`, `DASHBOARD_ORIGIN`, `TF_STATE_BUCKET`, and optionally `TF_STATE_REGION`. The manual **Plan AWS (Terraform)** workflow previews changes; you run the reviewed apply yourself. No automated AWS apply is configured. Runtime IAM is separately constrained in Terraform.

For the manual Netlify workflow, set `NETLIFY_SITE_ID` and the public `VITE_*` variables, and put `NETLIFY_AUTH_TOKEN` only in an environment secret. No credentials are included in the repository.

## Operations and limits

- **Online** means contact within seven minutes; GPS freshness is separate. A stationary device normally contacts every five minutes. A cold boot without a GNSS time fix delays TLS and telemetry.
- Cloud arm/disarm is versioned and is delivered at next device sync. The UI shows pending acknowledgment. An offline tracker continues with its cached setting.
- Alerts are visible in the dashboard, coalesced into five-minute windows. There is no SMS/push/email delivery or emergency monitoring guarantee.
- Offline queue is bounded; capacity, fault behavior and flash lifetime are documented in the firmware guide. Blocking modem operations can delay sampling.
- Estimated battery is the tracker cell, not the bike pack. GPS-based theft detection can miss movement without a fix and can be affected by drift/spoofing.
- Review CloudWatch Lambda errors/throttles and DynamoDB capacity/error metrics. API throttling limits bursts but is not a hard spending cap. Configure AWS Budgets in your account.
- On-demand storage, no NAT/VPC and no always-on backend keep the architecture small. Continuous ten-second tracking still generates thousands of writes daily, including transactional dedup markers. Costs depend on region/usage, Cognito and map provider; this is not guaranteed free-tier operation.
- Last known position and owner/device metadata are retained until an administrator deletes the device. To remove all device data immediately, revoke credentials and delete its rows from all three tables; TTL only covers history.

See [DECISIONS.md](DECISIONS.md), [API contract](docs/API.md), and [AGENTS.md](AGENTS.md) for architecture and contribution rules.

## Customer onboarding and tracking policy

The portal supports account-owned tracker lists, one-time setup-code claiming, renaming, and one named circular safe zone per tag. For a new customer tag, run `backend/scripts/provision_device.py --table <devices-table> --device <tag-id>` without `--owner-sub`. Provision only the credential file into firmware; deliver only the separate `provision-<tag-id>-claim.json` setup data to the customer. Both files are ignored secrets and must stay out of source control. Existing devices with an owner do not need to be reclaimed.

Deploy the Terraform owner index, JWT dashboard routes and self-registration setting, then backend and frontend together. Wait for the owner index to become active. Review and apply Terraform through the existing owner-managed release process; these changes do not apply themselves. The portal no longer uses `VITE_DEVICE_ID`.

Tracking controls require an ESP32 firmware build advertising tracking policy v1. The Mini Nordic firmware port remains outstanding. See `docs/HARDWARE_VALIDATION.md` before flashing/releasing new timing behavior. Everyday targets 10-second moving / 5-minute stationary updates; saver targets 15 minutes; temporary live sessions target 10 seconds and expire at a fixed UTC time. Mode changes arrive at the next successful sync. No battery runtime or immediate remote wake is guaranteed.

Manual setup-code entry and map-point safe-zone editing are available. QR scanning, address search, multiple zones per tag and email/SMS/push notifications are not implemented. Protection activity is visible in the open portal.
