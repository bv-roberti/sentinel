# Sentinel production deployment

The owner reported a successful Terraform apply on 2026-10-16: **29 added, 0 changed, 0 destroyed**. These are deployment outputs supplied by the owner, not independently verified live AWS results. Region: `us-west-2`. Dashboard: https://sentinelwebapp.netlify.app.

## Public infrastructure metadata

| Output | Value |
| --- | --- |
| API URL | `https://e7ul35itb6.execute-api.us-west-2.amazonaws.com` |
| Cognito domain | `https://h6-production-806544525513-us-west-2.auth.us-west-2.amazoncognito.com` |
| User pool ID | `us-west-2_JEQtzUITu` |
| Public user pool client ID | `7i8776c19fq2hvtpo11net93i2` |
| Devices table | `h6-production-devices` |
| Positions table | `h6-production-positions` |
| Alerts table | `h6-production-alerts` |

These identifiers are not credentials. Keep AWS credentials, device tokens, provisioning JSON, Terraform state/plans, and private keys out of Git. Terraform remains the authority for future output changes.

## Connect the dashboard

Set these public build variables in the Netlify project, then rebuild/redeploy the dashboard:

```dotenv
VITE_API_URL=https://e7ul35itb6.execute-api.us-west-2.amazonaws.com
VITE_COGNITO_AUTHORITY=https://cognito-idp.us-west-2.amazonaws.com/us-west-2_JEQtzUITu
VITE_COGNITO_CLIENT_ID=7i8776c19fq2hvtpo11net93i2
VITE_COGNITO_DOMAIN=https://h6-production-806544525513-us-west-2.auth.us-west-2.amazoncognito.com
VITE_DEVICE_ID=h6
VITE_LOCAL_AUTH=false
```

For the manual GitHub **Deploy dashboard** workflow, configure the same values as GitHub environment variables in the `production` environment, plus `NETLIFY_SITE_ID`; store `NETLIFY_AUTH_TOKEN` only as an environment secret. Choose either Netlify Git integration or the manual workflow. Publishing this document does not configure either service or rebuild the site.

For local development against AWS, place these values in the ignored `frontend/.env.local`. The production Cognito callback is the Netlify site; local login requires explicitly configuring a localhost callback and API CORS separately. Use the deployed site for production login verification.

Terraform's ignored `infrastructure/terraform.tfvars` must contain `dashboard_origin = "https://sentinelwebapp.netlify.app"`. Cognito callback/logout URLs use `https://sentinelwebapp.netlify.app/`.

## Create the owner and device

Run from the repository root in PowerShell with authorized AWS credentials and the backend Python dependencies installed. If the owner already exists, skip creation.

```powershell
$env:AWS_DEFAULT_REGION = "us-west-2"
$ownerEmail = Read-Host "Owner email"
aws cognito-idp admin-create-user --user-pool-id us-west-2_JEQtzUITu --username $ownerEmail --user-attributes "Name=email,Value=$ownerEmail" "Name=email_verified,Value=true"
aws cognito-idp admin-get-user --user-pool-id us-west-2_JEQtzUITu --username $ownerEmail --query "UserAttributes[?Name=='sub'].Value | [0]" --output text
```

Complete the invitation/password flow. Use the returned `sub`, not the email or client ID, to associate a new device with its owner:

```powershell
$ownerSub = Read-Host "Owner sub from the preceding command"
python backend/scripts/provision_device.py --table h6-production-devices --device h6 --owner-sub $ownerSub
```

Proceed only after each command succeeds. Provisioning creates the ignored `provision-h6.json` containing the device token. Restrict its Windows file ACL and never commit it. For an existing device, follow the rotation procedure in the firmware README instead of overwriting its credentials.

## Connect the embedded tracker

The API hostname is supplied over USB provisioning; no firmware source edit is needed. Obtain and independently verify the matching public CA root as described in [firmware/README.md](../firmware/README.md). From the repository root:

```powershell
$serialPort = Read-Host "Tracker serial port (for example COM5)"
$carrierApn = Read-Host "Carrier APN"
$rootCaPath = Read-Host "Path to verified root CA PEM"
python firmware/scripts/provision.py --port $serialPort --file provision-h6.json --host e7ul35itb6.execute-api.us-west-2.amazonaws.com --apn $carrierApn --ca $rootCaPath
```

The host must have no `https://` prefix or path. Close any serial monitor before provisioning. The board must be running firmware and awaiting provisioning; reset when prompted if needed. An already provisioned board will not accept replacement settings: follow the firmware README's controlled reprovisioning procedure, preserving the offline queue. Delete the local credential file after successful secure provisioning.

TLS certificate, hostname, and time validation remain mandatory. Complete [HARDWARE_VALIDATION.md](HARDWARE_VALIDATION.md) before deployment. The stock `h6` release build deliberately halts until the secure framework/manufacturing requirements are met; `h6-dev` is for bench testing only. A successful AWS apply does not establish hardware readiness.

## Verify and track costs

Sign in on the deployed dashboard as the owner and confirm device status, new positions, history, and ownership rejection for a different user. Verify replay handling and real device TLS behavior using the existing hardware checklist. These checks have not been performed as part of recording these outputs.

Terraform default tags are `Project=h6-gps-tracker`, `Environment=production`, and `ManagedBy=Terraform` on supported resources. Activate `Project` and `Environment` as user-defined cost allocation tags in AWS Billing, then filter Cost Explorer by `Project=h6-gps-tracker` and group by Service. Recording this deployment does not activate billing tags.
