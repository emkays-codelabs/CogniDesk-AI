"""Static checks for the remediation pass: networking, Redis, secrets, IAM, pipeline, preflight.

These read files and run `preflight.sh` against a stub `aws`. They do not plan or apply anything
and do not prove the policies work in a real account (CLAUDE.md 15.1).
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
TF = ROOT / "deployment" / "aws"
IAM = ROOT / "deployment" / "iam"
FLOW = ROOT / ".github" / "workflows" / "_deploy.yml"
BASH = shutil.which("bash")


def _tf() -> str:
    return (TF / "main.tf").read_text(encoding="utf-8").replace("\r\n", "\n")


def _vars() -> str:
    return (TF / "variables.tf").read_text(encoding="utf-8").replace("\r\n", "\n")


# ---- networking ----
def test_tasks_and_cache_are_private_and_nothing_gets_a_public_address():
    text = _tf()
    assert "assign_public_ip = true" not in text
    assert text.count("assign_public_ip = false") == 3
    assert text.count("aws_subnet.private[*].id") >= 4  # three services and the cache subnet group
    assert 'resource "aws_nat_gateway" "main"' in text
    assert "aws_subnet.public[*].id" in text  # the load balancer stays public


def test_the_load_balancer_is_the_only_public_entry_and_egress_is_narrowed():
    text = _tf()
    assert "0.0.0.0/0" in re.search(
        r'resource "aws_route_table" "public".*?\n\}', text, re.S
    ).group(0)
    app_sg = re.search(r'resource "aws_security_group" "app" \{.*?\n\}', text, re.S).group(0)
    assert "egress" not in app_sg and "cidr_blocks" not in app_sg
    assert "https = 443, postgres = 5432" in text
    assert '"aws_vpc_endpoint" "s3"' in text


def test_the_fixed_outbound_addresses_are_an_output_for_the_supabase_allow_list():
    assert "nat_public_ips" in (TF / "outputs.tf").read_text(encoding="utf-8")


# ---- redis ----
def test_redis_has_tls_a_token_and_encryption_at_rest():
    group = re.search(
        r'resource "aws_elasticache_replication_group" "redis" \{.*?\n\}', _tf(), re.S
    ).group(0)
    assert "transit_encryption_enabled = true" in group
    assert "at_rest_encryption_enabled = true" in group
    assert "auth_token                 = random_password.redis.result" in group
    assert 'resource "aws_elasticache_cluster"' not in _tf()


def test_the_tasks_get_the_redis_address_from_a_secret_not_from_plain_environment():
    text = _tf()
    assert 'name = "REDIS_URL", valueFrom' in text
    assert 'name = "REDIS_URL", value =' not in text
    assert 'secret_string = "rediss://:${random_password.redis.result}@' in text


# ---- secrets ----
@pytest.mark.parametrize("name", ["llm_api_key", "jwt_secret", "database_url"])
def test_supplied_secrets_are_ephemeral_and_validated(name):
    block = re.search(rf'variable "{name}" \{{.*?\n\}}', _vars(), re.S).group(0)
    assert "ephemeral = true" in block and "sensitive = true" in block
    assert "validation {" in block


def test_supplied_secrets_are_written_with_write_only_arguments_only():
    text = _tf()
    for resource in ["llm_api_key", "jwt_secret", "database_url"]:
        block = re.search(
            rf'resource "aws_secretsmanager_secret_version" "{resource}" \{{.*?\n\}}', text, re.S
        ).group(0)
        assert "secret_string_wo " in block and "secret_string_wo_version" in block
        assert "secret_string " not in block


# ---- migrations ----
def test_services_only_verify_the_schema_and_the_pipeline_migrates_once():
    assert '{ name = "RUN_MIGRATIONS", value = "false" }' in _tf()
    flow = FLOW.read_text(encoding="utf-8")
    assert flow.count("migrate.sh") == 1
    assert flow.index("migrate.sh") < flow.index("apply -input=false tfplan")


# ---- pipeline: the approved plan is the applied plan ----
def test_the_apply_job_applies_the_saved_encrypted_plan_without_planning_again():
    jobs = yaml.safe_load(FLOW.read_text(encoding="utf-8"))["jobs"]
    plan = json.dumps(jobs["plan"])
    apply = json.dumps(jobs["apply"])
    assert "-out=tfplan" in plan and "--symmetric" in plan and "upload-artifact" in plan
    assert "--decrypt" in apply and "download-artifact" in apply
    assert "apply -input=false tfplan" in apply
    assert "-auto-approve" not in apply and "plan -input" not in apply
    assert jobs["apply"]["needs"] == "plan"


def test_plan_and_apply_use_one_pinned_terraform_version():
    flow = FLOW.read_text(encoding="utf-8")
    assert re.search(r"TERRAFORM_VERSION: \d+\.\d+\.\d+", flow)
    assert flow.count("terraform_version: ${{ env.TERRAFORM_VERSION }}") >= 3


def test_the_pipeline_checks_the_certificate_first():
    jobs = yaml.safe_load(FLOW.read_text(encoding="utf-8"))["jobs"]
    assert jobs["bootstrap-registry"]["needs"] == "preflight"
    assert "preflight.sh" in json.dumps(jobs["preflight"])


def test_smoke_can_run_before_dns_points_at_the_load_balancer():
    assert "ALB_DNS" in FLOW.read_text(encoding="utf-8")
    assert "--connect-to" in (ROOT / "deployment" / "scripts" / "smoke_test.sh").read_text(
        encoding="utf-8"
    )


# ---- IAM ----
def _policies():
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in IAM.glob("*.json")}


def test_every_policy_document_is_valid_json_and_fits_a_managed_policy():
    for name, doc in _policies().items():
        assert doc["Version"] == "2012-10-17"
        size = len("".join((IAM / name).read_text(encoding="utf-8").split()))
        assert size < 6144, f"{name} is {size} characters; a managed policy holds 6144"


def test_deploy_policies_have_no_wildcard_actions_and_no_unscoped_dangerous_actions():
    for name in [n for n in _policies() if n.startswith("deploy-policy")]:
        for stmt in _policies()[name]["Statement"]:
            actions = stmt["Action"] if isinstance(stmt["Action"], list) else [stmt["Action"]]
            resources = (
                stmt["Resource"] if isinstance(stmt["Resource"], list) else [stmt["Resource"]]
            )
            assert "*" not in actions and not any(a in ("iam:*", "sts:*") for a in actions), (
                name,
                stmt["Sid"],
            )
            if stmt["Effect"] == "Allow" and "*" in resources:
                # Resource "*" only where AWS has no resource-level scoping: reads and creates.
                for action in actions:
                    verb = action.split(":")[1]
                    assert verb.startswith(
                        (
                            "Describe",
                            "List",
                            "Create",
                            "Delete",
                            "Register",
                            "Deregister",
                            "Get",
                            "Modify",
                            "Allocate",
                            "Release",
                            "Attach",
                            "Detach",
                            "Associate",
                            "Disassociate",
                            "Authorize",
                            "Revoke",
                        )
                    ), action


def test_the_pipeline_can_only_create_roles_that_carry_the_permissions_boundary():
    docs = _policies()["deploy-policy-3-data-and-iam.json"]["Statement"]
    create = next(s for s in docs if s["Sid"] == "RolesCreateOnlyWithBoundary")
    assert "iam:CreateRole" in create["Action"] and "iam:PermissionsBoundary" in json.dumps(
        create["Condition"]
    )
    assert "boundary" in create["Condition"]["StringEquals"]["iam:PermissionsBoundary"]
    # No statement may let it create or edit roles without that condition.
    for stmt in docs:
        if stmt["Effect"] == "Allow" and "iam:CreateRole" in stmt["Action"]:
            assert stmt is create
        if stmt["Effect"] == "Allow" and "iam:PutRolePolicy" in stmt["Action"]:
            assert stmt is create
    assert "permissions_boundary = var.permissions_boundary_arn" in _tf()


def test_the_trust_policy_names_this_repository_and_never_a_wildcard_repository():
    trust = _policies()["github-oidc-trust-policy.json"]["Statement"][0]
    subjects = trust["Condition"]["StringLike"]["token.actions.githubusercontent.com:sub"]
    assert all(s.startswith("repo:emkays-codelabs/CogniDesk-AI:") for s in subjects)
    assert (
        trust["Condition"]["StringEquals"]["token.actions.githubusercontent.com:aud"]
        == "sts.amazonaws.com"
    )


def test_the_application_roles_boundary_covers_only_what_the_tasks_do():
    stmts = _policies()["task-permissions-boundary.json"]["Statement"]
    actions = {a for s in stmts for a in s["Action"]}
    assert actions == {
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "secretsmanager:GetSecretValue",
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
    }


# ---- certificate and first-deploy ordering ----
def _aws_stub(tmp_path, status, names):
    stub = tmp_path / "aws"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        'case "$*" in\n'
        f'  *Certificate.Status*) echo "{status}" ;;\n'
        f'  *SubjectAlternativeNames*) echo "{names}" ;;\n'
        "esac\n"
    )
    stub.chmod(0o755)
    return tmp_path


def _preflight(tmp_path, status, names, url="https://desk.example.com", arn=None, region=None):
    env = {
        "PATH": f"{tmp_path}:/usr/bin:/bin",
        "TF_VAR_certificate_arn": arn or "arn:aws:acm:ap-south-1:111111111111:certificate/abc",
        "TF_VAR_public_url": url,
    }
    if region:
        env["AWS_REGION"] = region
    return subprocess.run(
        [BASH, str(ROOT / "deployment" / "scripts" / "preflight.sh")],
        capture_output=True,
        text=True,
        env=env,
    )


@pytest.mark.skipif(BASH is None, reason="needs bash")
class TestPreflight:
    def test_an_issued_certificate_that_covers_the_host_passes(self, tmp_path):
        run = _preflight(_aws_stub(tmp_path, "ISSUED", "desk.example.com"), "ISSUED", "")
        assert run.returncode == 0, run.stderr

    def test_a_wildcard_covers_one_label_only(self, tmp_path):
        stub = _aws_stub(tmp_path, "ISSUED", "*.example.com")
        assert _preflight(stub, "", "").returncode == 0
        assert _preflight(stub, "", "", url="https://a.b.example.com").returncode == 4

    def test_a_pending_certificate_is_refused_with_the_next_step(self, tmp_path):
        run = _preflight(_aws_stub(tmp_path, "PENDING_VALIDATION", "desk.example.com"), "", "")
        assert run.returncode == 4 and "DNS validation" in run.stderr

    def test_a_certificate_for_another_name_is_refused(self, tmp_path):
        run = _preflight(_aws_stub(tmp_path, "ISSUED", "other.example.com"), "", "")
        assert run.returncode == 4 and "not desk.example.com" in run.stderr

    def test_a_certificate_in_another_region_than_the_deployment_is_refused(self, tmp_path):
        run = _preflight(
            _aws_stub(tmp_path, "ISSUED", "desk.example.com"), "", "", region="us-east-1"
        )
        assert run.returncode == 4 and "ap-south-1" in run.stderr

    def test_an_http_address_is_refused(self, tmp_path):
        run = _preflight(
            _aws_stub(tmp_path, "ISSUED", "desk.example.com"), "", "", url="http://desk.example.com"
        )
        assert run.returncode == 4
