# AWS infrastructure with Terraform

This is the authoritative infrastructure implementation. Terraform replaces the initial CDK scaffold at the owner's request on 2026-10-12. No CDK stack was applied. Do not manage these resources with both tools.

Prerequisites: Terraform 1.13+ (1.13.5 validated), AWS CLI v2, and credentials for the target AWS account through SSO/profile or workload identity. Providers are pinned through the committed `.terraform.lock.hcl` after initialization.

```sh
aws sso login --profile YOUR_PROFILE
# PowerShell: $env:AWS_PROFILE='YOUR_PROFILE'
export AWS_PROFILE=YOUR_PROFILE
cd infrastructure
cp terraform.tfvars.example terraform.tfvars
# Set dashboard_origin to your final Netlify HTTPS origin, without a trailing slash.
terraform init
terraform fmt -check -recursive
terraform validate
terraform test
terraform plan -out=production.tfplan
terraform apply production.tfplan
terraform output
terraform output -json frontend_environment
```

PowerShell: use `Copy-Item` instead of `cp` if preferred. `terraform.tfvars`, state files, plans, generated ZIPs, `.terraform/`, and local backend configuration are ignored. **State and plan files can contain sensitive infrastructure information.** Store them privately and never commit them. The Terraform configuration does not create device tokens, Cognito users, private keys, or static AWS credentials.

For collaboration or CI, create a private S3 state bucket with encryption, versioning and restricted IAM, copy `backend.tf.example` to `backend.tf`, fill the bucket and region, then run `terraform init -migrate-state` if you already have local state. Native S3 lockfiles require permission to get/put/delete the `.tflock` object. Bootstrap the bucket separately so destroying the application cannot remove its state.

The manual GitHub workflow **Plan AWS (Terraform)** authenticates via AWS OIDC and previews against that existing S3 backend. Set environment variables `AWS_DEPLOY_ROLE_ARN`, `AWS_REGION`, `DASHBOARD_ORIGIN`, `TF_STATE_BUCKET`, and optionally `TF_STATE_REGION`. No workflow applies infrastructure automatically; the owner runs the reviewed apply locally as requested. Plan output goes to the restricted Actions log; no state or plan artifact is uploaded.

## Resources and protection

- Three on-demand, encrypted DynamoDB tables: devices, positions/dedup markers, and alerts. History uses `expires_at` TTL, while devices preserve latest state without TTL. Only Devices enables PITR.
- Cognito pool with email-confirmed self-registration and administrator-created owners, a public authorization-code client (PKCE handled by dashboard), and hosted login domain.
- Two Python 3.13 ARM64 Lambda functions with separate IAM roles. Ingestion can write history; dashboard can query it. Both roles can only write their own pre-created log groups, which expire after 30 days.
- HTTP API with CORS restricted to the dashboard origin, Cognito JWT authorization on owner routes, and separate device-token validation in the ingestion handler. Burst 20/rate 10 request throttles.
- No VPC, NAT gateway, WebSockets, always-on server, or notification service.

The tables and user pool have service deletion protection and Terraform `prevent_destroy`. A destroy/replacement plan therefore fails for those resources. Removing a resource block also removes its Terraform lifecycle guard, so keep service deletion protection enabled and review changes. Data deletion requires an explicit administrative procedure; do not disable guards to work around a routine deployment error.

Changing `environment` changes names and would replace protected data resources. Use a separate state/backend key for each environment. The default Cognito prefix includes environment, account and region; `cognito_domain_prefix` can override it if already in use.

`archive_file` packages only `backend/app/handler.py` as `handler.py`. Lambda supplies boto3; no native packages or secrets enter the deployment ZIP. Changing handler source updates `source_code_hash`. Build and test the backend before applying.

`terraform test` mocks the AWS provider and never creates cloud resources. It checks retention boundaries, authentication routes, public OAuth client behavior, Lambda runtime/cost choices and CORS. Real `plan`/`apply`, IAM behavior, Cognito login and API smoke tests require your authenticated AWS account.
