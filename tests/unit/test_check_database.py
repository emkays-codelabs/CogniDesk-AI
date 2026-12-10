"""The hosted-database checker refuses to guess: no address, no run."""

import importlib.util
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_database.py"


def _module():
    spec = importlib.util.spec_from_file_location("check_database", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_it_exits_with_a_usage_error_when_no_address_is_set():
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    run = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, env=env)

    assert run.returncode == 2 and "DATABASE_URL" in run.stderr


def test_it_converts_the_application_address_for_the_plain_driver():
    assert _module().libpq_url("postgresql+asyncpg://u:p@h:5432/db?sslmode=require") == (
        "postgresql://u:p@h:5432/db?sslmode=require"
    )


def test_it_leaves_every_change_to_a_rolled_back_transaction():
    source = SCRIPT.read_text(encoding="utf-8")

    assert "conn.rollback()" in source and "autocommit=False" in source
    assert "COMMIT" not in source.upper().replace("AUTOCOMMIT", "")
