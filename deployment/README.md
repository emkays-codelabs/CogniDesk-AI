# Deploying CogniDesk AI to Amazon Web Services (AWS) with Supabase

**Status (2026-12-10): written and validated, never deployed.** `terraform validate` passes, and the policy and workflow files are checked offline. Nothing has been planned or applied, no
AWS account or Supabase project has been connected, and the GitHub Actions deploy workflow has never run. Do not describe the cloud
environment as running until a deployment has been done and checked.

## What gets built

| Part | Service |
|---|---|
| Frontend, backend and worker | Three Elastic Container Service (ECS) Fargate services, images from Elastic Container Registry (ECR) |
| Network | Public subnets for the load balancer and the NAT gateway; **private subnets for every task and the cache** (no public addresses). Outbound traffic leaves through the NAT gateway, whose fixed address you can allow in Supabase. One NAT gateway in dev and staging, two in prod (about 33 US dollars a month each, plus data) |
| Entry point | Application Load Balancer; port 80 redirects to HTTPS (needs a domain and an issued certificate) |
| Cache and queue | ElastiCache Redis with TLS (`rediss://`), an access token and encryption at rest, in private subnets |
| Uploaded documents | S3 bucket (private, encrypted) |
| Secrets | Secrets Manager (`llm-api-key`, `jwt-secret`, `database-url`, `redis-url`) |
| Logs | CloudWatch |
| Database and vectors | **Supabase PostgreSQL with pgvector. This is outside AWS and is not created by Terraform.** |

Sign-in is password only. `DEMO_MODE` is fixed to `false` in the Terraform, and the application also refuses demo mode in any
environment other than development.

## Before you start

1. **Tools:** Terraform 1.11 or later (the state lock and write-only secrets need it), the AWS command line, Docker, Git, and `bash` (Git Bash on Windows).
2. **AWS account** with credentials that can create the resources above. Region defaults to `ap-south-1`.
3. **Terraform state:** an S3 bucket for state, created by hand once, with versioning on and public access blocked. Put its name in
   `deployment/aws/backend.hcl` (git-ignored): `bucket = "..."`, `key = "cognidesk/dev.tfstate"`, `region = "ap-south-1"`.
   Locking uses a lock object in the same bucket (`use_lockfile`), so no DynamoDB table is needed. The role that runs Terraform
   needs `s3:GetObject`, `s3:PutObject` and `s3:DeleteObject` on that bucket (the lock is a `.tflock` object).
4. **Domain and certificate:** an AWS Certificate Manager certificate for the address users will open. The listener is HTTPS only.
5. **Supabase project.** Copy the **session pooler** connection string and turn it into the application form:
   `postgresql+asyncpg://postgres.<project>:<password>@<pooler-host>:5432/postgres?sslmode=require`.
   - Use the **session pooler** (port 5432). It works over IPv4. The direct connection is IPv6 only, and the tasks have no IPv6.
   - Do not use the transaction pooler (port 6543). The workflow checkpointer and vector store need session features.
   - Session mode has a connection cap set by your Supabase plan. The backend, the worker and every extra task each keep a pool open, so check the cap before raising `desired_count`.
   - **Turn off the Supabase Data API** (Project Settings, API) for this project: the application connects directly and never uses it. Migration `0004` also revokes the `anon` and `authenticated` roles on every table, because the vector and checkpoint tables have no row-level security policy.
   - The migrations create the `cognidesk_rls` role and the application creates the `vector` extension, so connect as the default `postgres` user. **Enable the `vector` extension once in the Supabase dashboard (Database, Extensions)**: on a stock server a user who is not a superuser may not create it.
   - **Check the connection before deploying.** This runs the same privileged steps inside one transaction that is rolled back, so nothing is changed:

     ```bash
     DATABASE_URL='postgresql+asyncpg://...?sslmode=require' uv run python scripts/check_database.py
     ```

     Every line must say `ok`. It was run only against a local Postgres 16 with a non-superuser that can create roles (the same shape as Supabase's `postgres` user). **It has not been run against a real Supabase project; do that first.**
6. **Secrets** in your terminal (never in a file, never in chat). Use a **new** Euron key and a new random `JWT_SECRET` of at least 32 characters:

   ```bash
   export TF_VAR_llm_api_key=...
   export TF_VAR_jwt_secret=...
   export TF_VAR_database_url='postgresql+asyncpg://...?sslmode=require'
   export TF_VAR_secrets_version=1    # raise it whenever you change one of the three secrets above
   export TF_VAR_certificate_arn=arn:aws:acm:...
   export TF_VAR_public_url=https://desk.example.com
   ```

The three secrets are Terraform **ephemeral** variables written to Secrets Manager with write-only arguments, so they are in neither the state nor a saved plan. Because Terraform only sends a write-only value when its version changes, **raise `secrets_version` to rotate a secret**. The Redis token is generated by Terraform (it is in the state, and in a saved plan, which the pipeline encrypts).

## First deployment: the order matters

Do these once, in order. A certificate that is still pending, or a name that does not point anywhere yet, stops the deployment, and `preflight.sh` says which.

1. **Request the certificate** in AWS Certificate Manager, in the **same region** as the deployment, for the exact address users will open (`desk.example.com`, or a wildcard `*.example.com`). Choose DNS validation.
2. **Add the validation record** ACM shows to your DNS, and wait until the status is **Issued**. Nothing else can proceed before this.
3. Set `TF_VAR_certificate_arn` and `TF_VAR_public_url`. Run `deployment/scripts/preflight.sh`: it refuses a certificate that is pending, in another region, or does not cover the host.
4. Run the deployment (below or the workflow). The smoke test runs against the load balancer directly (`ALB_DNS`), keeping your host name so the certificate is still checked, so it passes **before** DNS exists.
5. **Then** create the DNS record: a `CNAME` (or an alias record) from `desk.example.com` to the `load_balancer_dns` output.
6. In Supabase, allow the `nat_public_ips` output in the project's network restrictions.
7. Create the first administrator (step 5 below).

## Deploy, step by step (dev)

Each step changes real resources and costs money. Read the plan before you type `yes`.

1. **Registry:** `cd deployment/aws && terraform init -backend-config=backend.hcl`, then
   `terraform apply -target=aws_ecr_repository.app -var-file=../environments/dev.tfvars -var image_tag=unused`.
2. **Images** (from a clean git tree; the tag is the commit):
   `NEXT_PUBLIC_API_URL=https://desk.example.com deployment/scripts/build_and_push.sh aws dev <account>.dkr.ecr.<region>.amazonaws.com`
3. **Plan, migrate and apply:** `deployment/scripts/deploy.sh aws dev`. It checks the certificate and that both images are in ECR,
   refuses a missing secret or a port 6543 database string, saves the plan, and after you type `yes` migrates the database once from the
   image being released (`migrate.sh`) and then applies **that saved plan**. Staging and prod never accept `--auto-approve`.
4. **DNS:** point the domain at the `load_balancer_dns` output (see the order above).
5. **First administrator.** A cloud database starts empty: there are no demo users and no sample tickets. Create one account with a
   one-off task (the password is visible in that command, so choose a temporary one and keep the command out of shared logs):

   ```bash
   aws ecs run-task --cluster cognidesk-dev --launch-type FARGATE --task-definition cognidesk-dev-backend \
     --network-configuration "awsvpcConfiguration={subnets=[<subnet-id>],securityGroups=[<app-security-group-id>],assignPublicIp=ENABLED}" \
     --overrides '{"containerOverrides":[{"name":"backend","command":["python","-m","app.services.user_admin","you@example.com","admin","Your Name"],"environment":[{"name":"USER_PASSWORD","value":"<12+ characters>"}]}]}'
   ```

6. **Check:** `BASE_URL=https://desk.example.com EXPECT_DEMO_LOGIN=refused deployment/scripts/smoke_test.sh`, then sign in.

The knowledge base indexes itself on first start. Sample tickets are not loaded in the cloud.

## GitHub Actions setup

1. In AWS create the OpenID Connect provider `token.actions.githubusercontent.com` (audience `sts.amazonaws.com`), then an IAM role the
   workflows assume. The files are in `deployment/iam/`; replace `<ACCOUNT_ID>`, `<REGION>` and `<STATE_BUCKET>` in them first:

   | File | Use |
   |---|---|
   | `github-oidc-trust-policy.json` | the role's trust policy: this repository only, `main` and the three environments |
   | `deploy-policy-1-network.json`, `-2-compute.json`, `-3-data-and-iam.json` | three managed policies attached to that role (each under the 6,144 character limit) |
   | `task-permissions-boundary.json` | create it as the managed policy `cognidesk-task-boundary` **first**; it is the ceiling for the two roles Terraform creates |

   The deploy role can only create or change `cognidesk-*` roles that carry that boundary, may attach only the ECS task-execution policy, and may pass roles only to ECS tasks, so a compromised pipeline cannot give itself new rights. Set the repository variable `PERMISSIONS_BOUNDARY_ARN` to the boundary's ARN. Resources are limited to the `cognidesk-` name prefix and the region; the actions that AWS cannot scope to a resource (reads, creates, registering task definitions) use `*`. **These policies have not been run against AWS**: expect to add a missing permission on the first plan, and keep it as narrow as the denial that shows it. A separate read-only role for the plan job is a sensible next step. The trust policy, as a reference:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"Federated": "arn:aws:iam::<account>:oidc-provider/token.actions.githubusercontent.com"},
       "Action": "sts:AssumeRoleWithWebIdentity",
       "Condition": {
         "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
         "StringLike": {"token.actions.githubusercontent.com:sub": [
           "repo:emkays-codelabs/CogniDesk-AI:ref:refs/heads/main",
           "repo:emkays-codelabs/CogniDesk-AI:environment:dev",
           "repo:emkays-codelabs/CogniDesk-AI:environment:staging",
           "repo:emkays-codelabs/CogniDesk-AI:environment:prod-apply"
         ]}
       }
     }]
   }
   ```

   The role needs permission to manage the resources above (ECR, ECS, EC2 networking, load balancing, ElastiCache, S3, IAM roles for the tasks, Secrets Manager, CloudWatch, SNS) and the state bucket. Start from a reviewed policy; do not attach `AdministratorAccess` to a prod role.
2. Create the GitHub Environments `dev`, `staging` and `prod-apply` (the pipeline maps `prod` to `prod-apply`). Add required reviewers to `staging` and `prod-apply`.
3. Add the repository variables and secrets listed under Operate (including `PLAN_ENCRYPTION_KEY`, a long random string).
4. Run **Actions, deploy, Run workflow** and pick an environment. The sequence is: `tests` (ruff, pytest, frontend), `preflight` (certificate), `bootstrap-registry`, `build-and-push`, `plan` (saves the plan, shows it in the job summary, stores it encrypted for one day), a reviewer approval (where the environment requires one), then `apply`: it decrypts **the same plan file**, migrates the database once from the release image, applies the plan (Terraform refuses a plan whose state has changed since it was made; ECS waits for steady state and rolls a failing release back by itself) and `smoke`.
5. Only one deployment per environment runs at a time (`concurrency`).

## Operate

| Task | Command |
|---|---|
| Roll back to an earlier commit | `deployment/scripts/rollback.sh aws dev <git-sha>` |
| Remove everything (the Supabase database is not touched) | `deployment/scripts/destroy.sh aws dev` |
| Prod | Same scripts with `prod`; it asks for typed confirmation and uses the GitHub Environment `prod-apply` with reviewers in CI |

GitHub Actions deploys with OpenID Connect (no stored AWS keys). Repository variables: `AWS_ROLE_ARN`, `AWS_REGION`, `REGISTRY_URL`,
`BASE_URL`, `CERTIFICATE_ARN`, `TF_STATE_BUCKET`, `PERMISSIONS_BOUNDARY_ARN`, `SECRETS_VERSION`, and optionally `ALARM_EMAIL`. Repository secrets: `LLM_API_KEY`, `JWT_SECRET`, `DATABASE_URL`, `PLAN_ENCRYPTION_KEY`,
and optionally `SMOKE_EMAIL` and `SMOKE_PASSWORD` (an existing account: the smoke test then also signs in, reads the database and searches the vector store).

### Rollback and recovery

- **A release that never becomes healthy** is rolled back by ECS (deployment circuit breaker); the `apply` step then fails.
- **A release that cannot use the schema** exits at startup (`RUN_MIGRATIONS=false` makes every service verify the database version), so ECS rolls it back instead of serving errors.
- **A release that starts but is wrong:** `deployment/scripts/rollback.sh aws <env> <git-sha>` re-applies an earlier image. The registry keeps the 30 newest images, so pick a recent commit. A database migration is not undone by a rollback: migrations are additive, so an older image runs against the newer schema.
- **Lost state:** the state bucket is versioned, so restore the previous object version. A stuck lock is a `.tflock` object in the bucket; delete it only when no run is active.
- **Data:** the database is Supabase, so backups and point-in-time recovery are Supabase's (check your plan). Uploaded documents are in S3 (versioned in prod). Redis holds only cache and queued jobs; losing it loses queued work but no record.
- **Alarms:** target 5xx and unhealthy hosts publish to an SNS topic. Set `ALARM_EMAIL` and confirm the subscription email AWS sends.

## Known gaps before real users

- Nothing here has run against a real AWS account or Supabase project, including row-level security and the `vector` extension there.
- Redis has a token and TLS, but the token is in the Terraform state and in the stored plan (encrypted), so protect the state bucket. Redis is a single node with no failover.
- The NAT gateway is a single point of failure outside prod, and an hourly cost. Interface endpoints for ECR, Secrets Manager and CloudWatch would cut NAT traffic but cost more per month.
- The apply job uses the same role as the plan job. A separate read-only plan role is not built.
- No web application firewall and no autoscaling. Alarms cover server errors and unhealthy hosts only (no CPU, memory or queue alarms). No database backup beyond what Supabase provides.
- Sign-in has no password reset, multi-factor step or lockout beyond the request rate limit.
- The vector and checkpoint tables have no row-level security policy: tenant isolation there is enforced by the application (a mandatory tenant filter; checkpoints are reached only through a tenant-scoped run lookup). Queued jobs carry their tenant and a job without a valid one is dropped.
- Supabase is reached over the internet with TLS. Restrict the project's network access if your plan allows it.

Folders: `aws/` (Terraform), `environments/` (non-secret sizing per environment), `scripts/` (deploy, build and push, smoke test,
rollback, destroy). The decision records are [ADR 0013](../docs/adr/0013-postgresql-pgvector-redis-and-s3.md) and
[ADR 0015](../docs/adr/0015-supabase-postgresql-as-the-cloud-database.md).
