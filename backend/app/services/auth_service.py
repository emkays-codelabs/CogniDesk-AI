"""Sign-in (N1): turn a known profile into a signed token.

Demo login accepts a seeded profile without a password; password login checks the stored hash.
In both, the token is signed with the server secret,
which is never part of any response.
"""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.passwords import verify_password
from app.core.security import create_access_token
from app.models.entities import Profile
from app.repositories.profiles import ProfileRepository
from app.schemas.auth import TokenResponse, User


class DemoLoginRefused(Exception):
    """No such demo user, or the email and role named different users."""


def to_user(profile: Profile) -> User:
    return User(
        id=profile.id,
        email=profile.email,
        full_name=profile.full_name,
        role=profile.role,
        avatar_url=profile.avatar_url,
    )


async def demo_login(session: AsyncSession, email: str | None, role: str | None) -> TokenResponse:
    repo = ProfileRepository(session)
    profile = await repo.get_by_email(email) if email else await repo.get_first_by_role(role or "")
    if profile is None or (role is not None and profile.role != role):
        raise DemoLoginRefused
    token = create_access_token(profile.id, profile.role, email=profile.email)
    return TokenResponse(access_token=token, user=to_user(profile))


class LoginRefused(Exception):
    """Wrong credentials, or a person who has not been given access."""


async def password_login(session: AsyncSession, email: str, password: str) -> TokenResponse:
    profile = await ProfileRepository(session).get_by_email(email.strip().lower())
    stored = profile.password_hash if profile else None
    # scrypt is deliberately slow, so it runs off the event loop.
    if not await asyncio.to_thread(verify_password, password, stored):
        raise LoginRefused
    token = create_access_token(profile.id, profile.role, email=profile.email)
    return TokenResponse(access_token=token, user=to_user(profile))


async def password_login_available(session: AsyncSession) -> bool:
    return await ProfileRepository(session).any_with_password()


async def get_user(session: AsyncSession, profile_id: str) -> User | None:
    profile = await ProfileRepository(session).get(profile_id)
    return to_user(profile) if profile else None
