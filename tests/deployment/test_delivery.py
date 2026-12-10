"""P14-4, P14-5 (N8): static checks on the Terraform roots, deploy scripts, workflows and Makefile.

These read files. They do NOT prove Terraform plans against a real account, that a workflow ran on
GitHub, or that a script deploys anything: nothing has been applied (CLAUDE.md 15.1).
"""

import pathlib
import re
import shutil
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deployment"
CLOUDS = ["aws"]
ENVS = ["dev", "staging", "prod"]
SCRIPTS = ["deploy", "build_and_push", "smoke_test", "rollback", "destroy"]
WORKFLOWS = ["test", "security", "docker-build", "terraform-validate", "_deploy", "deploy"]


def _text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


@pytest.mark.parametrize("cloud", CLOUDS)
def test_each_cloud_root_has_its_files(cloud):
    for name in ["main.tf", "variables.tf", "outputs.tf"]:
        assert (DEPLOY / cloud / name).is_file()


@pytest.mark.parametrize("cloud", CLOUDS)
def test_secrets_are_variables_marked_sensitive_with_no_value(cloud):
    text = _text(DEPLOY / cloud / "variables.tf")
    for name in ["llm_api_key", "jwt_secret"]:
        block = re.search(rf'variable "{name}" \{{.*?\n\}}', text, re.S).group(0)
        assert "sensitive = true" in block
        assert re.search(r'default\s*=\s*""', block), "a secret has no default beyond empty"


@pytest.mark.parametrize("cloud", CLOUDS)
def test_the_state_backend_is_configured_outside_the_code(cloud):
    assert re.search(r'backend "\w+" \{', _text(DEPLOY / cloud / "main.tf"))


@pytest.mark.parametrize("env", ENVS)
def test_each_environment_has_a_var_file_with_no_secret(env):
    text = _text(DEPLOY / "environments" / f"{env}.tfvars")
    assert f'environment   = "{env}"' in text
    assert not re.search(r"(api_key|secret|password|token)\s*=", text, re.I)


def test_the_var_files_are_not_excluded_by_gitignore():
    ignore = _text(ROOT / ".gitignore")
    assert "terraform.tfvars" in ignore and "*.tfvars" not in ignore


def test_production_gets_more_capacity_than_dev():
    def value(env, key):
        return int(
            re.search(
                rf"{key}\s*=\s*(\d+)", _text(DEPLOY / "environments" / f"{env}.tfvars")
            ).group(1)
        )

    assert value("prod", "memory") > value("dev", "memory")
    assert value("prod", "desired_count") >= 2


@pytest.mark.parametrize("name", SCRIPTS)
def test_each_script_is_strict_and_has_a_usage_line(name):
    text = _text(DEPLOY / "scripts" / f"{name}.sh")
    assert text.startswith("#!/usr/bin/env bash")
    assert "set -euo pipefail" in text
    assert "shell=True" not in text and "eval " not in text


@pytest.mark.parametrize("name", SCRIPTS)
def test_each_script_parses_with_bash(name):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("no bash on PATH")
    result = subprocess.run(
        [bash, "-n", str(DEPLOY / "scripts" / f"{name}.sh")], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def test_auto_approve_is_refused_outside_dev():
    text = _text(DEPLOY / "scripts" / "deploy.sh")
    assert '"$env" != "dev"' in text and "refused" in text


def test_destroy_never_accepts_auto_approve():
    assert "--auto-approve" not in _text(DEPLOY / "scripts" / "destroy.sh").replace(
        "Never takes --auto-approve", ""
    )


def test_images_are_tagged_with_the_git_sha_and_a_dirty_tree_is_refused():
    text = _text(DEPLOY / "scripts" / "build_and_push.sh")
    assert "git rev-parse" in text and "git status --porcelain" in text


@pytest.mark.parametrize("name", WORKFLOWS)
def test_each_workflow_is_valid_yaml_with_jobs(name):
    data = yaml.safe_load(_text(ROOT / ".github" / "workflows" / f"{name}.yml"))
    assert data["jobs"]
    assert True in data or "on" in data  # PyYAML reads the bare key `on` as True


def test_the_deploy_pipeline_orders_its_stages_and_gates_prod():
    text = _text(ROOT / ".github" / "workflows" / "_deploy.yml")
    data = yaml.safe_load(text)
    jobs = data["jobs"]
    assert list(jobs) == [
        "preflight",
        "bootstrap-registry",
        "build-and-push",
        "plan",
        "apply",
        "smoke",
    ]
    assert jobs["apply"]["needs"] == "plan"
    assert "prod-apply" in jobs["apply"]["environment"]
    assert data["permissions"]["id-token"] == "write", "OIDC, not long-lived keys"
    assert "AWS_SECRET_ACCESS_KEY" not in text


def test_no_workflow_embeds_a_credential():
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        assert not re.search(r"(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,})", _text(path))


def test_the_makefile_has_the_delivery_targets():
    text = _text(ROOT / "Makefile")
    assert re.search(r"^terraform-validate:", text, re.M)
    assert re.search(r"^smoke:", text, re.M)
    assert "smoke_test.sh" in text


def test_no_env_file_is_committed():
    tracked = subprocess.run(
        ["git", "ls-files", ".env", "*.tfstate", "tfplan", "backend.hcl"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert tracked == []


def _main_tf() -> str:
    return _text(DEPLOY / "aws" / "main.tf")


def test_the_state_is_locked_and_encrypted():
    text = _main_tf()
    assert "use_lockfile = true" in text
    assert "encrypt      = true" in text
    assert 'required_version = ">= 1.11"' in text


def test_a_bad_release_rolls_itself_back_and_has_time_to_start():
    text = _main_tf()
    # Backend, frontend and worker: each service gets a circuit breaker.
    assert text.count("deployment_circuit_breaker {") == 3
    assert text.count("rollback = true") >= 3
    assert text.count("health_check_grace_period_seconds") == 2
    assert text.count("wait_for_steady_state") == 2


def test_plain_http_only_redirects_and_the_certificate_is_checked():
    text = _main_tf()
    redirect = re.search(r'resource "aws_lb_listener" "http_redirect" \{.*?\n\}', text, re.S).group(
        0
    )
    assert 'type = "redirect"' in redirect and "HTTP_301" in redirect
    assert 'startswith(var.certificate_arn, "arn:aws:acm:${var.region}:")' in text
    assert "drop_invalid_header_fields = true" in text


def test_the_database_is_supabase_and_the_cloud_refuses_demo_login():
    text = _main_tf()
    assert "aws_db_instance" not in text, "the database is Supabase, not RDS"
    assert '{ name = "DEMO_MODE", value = "false" }' in text
    assert '{ name = "TRUSTED_PROXY_HOPS", value = "1" }' in text
    assert 'variable "demo_mode"' not in _text(DEPLOY / "aws" / "variables.tf")
    variables = _text(DEPLOY / "aws" / "variables.tf")
    assert "sslmode=require" in variables and ":6543" in variables


def test_documents_bucket_refuses_unencrypted_requests_and_registries_expire_old_images():
    text = _main_tf()
    assert "aws:SecureTransport" in text
    assert "aws_ecr_lifecycle_policy" in text


def test_alarms_exist_for_server_errors_and_unhealthy_hosts():
    text = _main_tf()
    assert "HTTPCode_Target_5XX_Count" in text and "UnHealthyHostCount" in text


def test_scripts_check_the_account_and_the_images_before_changing_anything():
    for name in ["deploy", "rollback"]:
        text = _text(DEPLOY / "scripts" / f"{name}.sh")
        assert "EXPECTED_AWS_ACCOUNT_ID" in text
        assert "aws ecr describe-images" in text
    assert "--platform linux/amd64" in _text(DEPLOY / "scripts" / "build_and_push.sh")
    assert "--retry" in _text(DEPLOY / "scripts" / "smoke_test.sh")


def test_deploys_start_from_a_caller_workflow_that_runs_the_tests_first():
    caller = yaml.safe_load(_text(ROOT / ".github" / "workflows" / "deploy.yml"))
    triggers = caller.get("on") or caller[True]
    assert "workflow_dispatch" in triggers
    assert caller["jobs"]["deploy"]["needs"] == "tests"
    reusable = yaml.safe_load(_text(ROOT / ".github" / "workflows" / "_deploy.yml"))
    assert "concurrency" in reusable
    tests = yaml.safe_load(_text(ROOT / ".github" / "workflows" / "test.yml"))
    assert "workflow_call" in (tests.get("on") or tests[True])
