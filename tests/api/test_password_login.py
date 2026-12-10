"""Email and password sign-in (N1) and the guard against unsafe settings outside development."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.passwords import hash_password, verify_password

PASSWORD = "correct-horse-battery"


def test_a_hash_verifies_only_its_own_password():
    stored = hash_password(PASSWORD)

    assert PASSWORD not in stored
    assert verify_password(PASSWORD, stored)
    assert not verify_password("wrong", stored)
    assert not verify_password(PASSWORD, None)


async def test_a_person_added_by_the_admin_command_can_sign_in(client):
    from app.core.database import get_sessionmaker
    from app.services.user_admin import add_user

    async with get_sessionmaker()() as session:
        await add_user(session, "Priya@Example.com", "agent", "Priya", PASSWORD)

    ok = client.post(
        "/api/v1/auth/login", json={"email": "priya@example.com", "password": PASSWORD}
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "agent"
    assert "password" not in ok.text
    assert client.get("/api/v1/auth/config").json()["password_login"] is True


@pytest.mark.parametrize(
    "email", ["sam.agent@cognidesk.demo", "stranger@example.com"], ids=["no password", "unknown"]
)
def test_an_account_without_a_password_is_refused(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})

    assert response.status_code == 401


async def test_a_short_password_is_not_accepted(client):
    from app.core.database import get_sessionmaker
    from app.services.user_admin import add_user

    async with get_sessionmaker()() as session:
        with pytest.raises(ValueError, match="at least"):
            await add_user(session, "a@example.com", "viewer", "A", "short")


@pytest.mark.parametrize("environment", ["dev", "staging", "prod", "production"])
def test_unsafe_settings_stop_the_app_outside_development(environment):
    with pytest.raises(ValidationError, match="DEMO_MODE"):
        Settings(environment=environment, demo_mode=True, jwt_secret="x" * 40)
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(environment=environment, demo_mode=False, jwt_secret="change-me-demo-only")
    assert Settings(environment=environment, demo_mode=False, jwt_secret="x" * 40)
