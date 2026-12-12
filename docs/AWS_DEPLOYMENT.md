# AWS deployment runbook - prepared, not deployed

The target is EC2 hosting Docker, RDS PostgreSQL, Bedrock, EBS, S3, IAM, Secrets Manager, CloudWatch and ECR. No AWS resources have been purchased or provisioned by this project. Agree the region, monthly budget, model, DNS hostname and account before applying infrastructure changes.

## Network and storage

Use one EC2 backend instance initially. PostgreSQL is durable truth; NetworkX is reconstructed, and FAISS is a rebuildable cache. Keep RDS private, allowing port 5432 only from the application's security group. Require database TLS (`sslmode=verify-full` and the current RDS CA bundle). Use encrypted EBS and RDS storage. Restrict public ingress to HTTPS/HTTP at the gateway; use Systems Manager for administrative access.

Attach an EC2 instance role scoped to the chosen Bedrock model/inference profile, the exact Secrets Manager secret, application S3 prefix, ECR pulls and CloudWatch logging. Require IMDSv2; container access to instance-role credentials may require an appropriate metadata hop limit. Do not embed long-lived AWS keys into the image.

## Release procedure

1. Run local tests and model-enabled integration checks; select instance sizes from observed memory/startup results.
2. Build and push immutable API and web images to separate ECR repositories. Select the ML build argument for the full semantic profile. The ML image needs cached model artifacts before it is ready.
3. Configure the instance role, RDS networking, backups, CloudWatch alarms, S3 artifact bucket and AWS Budget notifications. Budget alerts are not a hard spending cap.
4. Obtain application configuration from Secrets Manager into `/opt/graphrag/runtime.env` with restrictive file permissions. Set DATABASE_URL, ADMIN_TOKEN, AWS_REGION, BEDROCK_MODEL_ID, EMBEDDING_MODE, API_IMAGE, WEB_IMAGE and APP_DOMAIN. Keep this file out of source control and command output.
5. Prepare `/opt/graphrag/data` owned by the container application user. Copy `deploy/` to the instance. Log Docker into ECR using the instance role and short-lived ECR authorization.
6. Point the chosen DNS name at the host. Start `docker compose --env-file /opt/graphrag/runtime.env -f deploy/compose.aws.yml up -d`. Caddy obtains HTTPS certificates after DNS and ingress are correct.
7. Run migrations and seed only the dedicated demo database. Verify UI/API readiness and all five investigations using real Bedrock responses.
8. Verify restart persistence, administrator authentication, usage limits, model unavailability, log redaction and a restore from backup into a separate database.

## Operational limits

One worker and one application instance own the in-memory graph/index and demo rate limiter. The reverse proxy means the backend's current limiter groups visitors behind the proxy; it also imposes a global hourly cap. Introduce a trusted-proxy-aware shared limiter before scaling. Expensive ingestion remains administrator-only. CloudWatch should record request/run identifiers, errors and timings, without raw credentials or unrestricted memo logging.

Use RDS automated backups and periodically test restoration. Version fixture/evaluation artifacts in S3; a cache can be rebuilt from PostgreSQL. Record the live URL, deployment revision and observed costs in PROJECT_PLAN.md only after deployment succeeds. Shutting down EC2 alone does not stop charges for RDS, storage, snapshots, public IPs or other resources; maintain a resource inventory and explicit teardown procedure.
