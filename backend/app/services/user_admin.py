"""Give a person access: `python -m app.services.user_admin <email> <viewer|agent|admin> "Name"`.

It asks for the password (or reads USER_PASSWORD) and stores only its hash. Running it again for
the same email changes the role and the password.
"""

import asyncio
import getpass
import os
import sys

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import current_tenant, dispose_engine, ensure_schema, get_sessionmaker
from app.core.passwords import MIN_LENGTH, hash_password
from app.models.entities import Tenant
from app.repositories.profiles import ProfileRepository
from app.schemas.common import Role


async def add_user(
    session: AsyncSession, email: str, role: str, full_name: str, password: str
) -> str:
    """Create the profile, or change the role of an existing one. Returns what happened."""
    if len(password) < MIN_LENGTH:
        raise ValueError(f"the password needs at least {MIN_LENGTH} characters")
    email, role = email.strip().lower(), Role(role)
    tenant = current_tenant.get()
    if await session.get(Tenant, tenant) is None:
        session.add(Tenant(id=tenant, name="Default tenant"))
        await session.flush()
    repo = ProfileRepository(session)
    profile = await repo.get_by_email(email)
    if profile is None:
        await repo.create(
            email=email,
            full_name=full_name or email,
            role=role,
            password_hash=hash_password(password),
        )
        outcome = "added"
    else:
        profile.role = role
        profile.password_hash = hash_password(password)
        outcome = "updated"
    await session.commit()
    return outcome


async def _main(email: str, role: str, full_name: str, password: str) -> None:
    await ensure_schema()
    async with get_sessionmaker()() as session:
        outcome = await add_user(session, email, role, full_name, password)
        print(f"{outcome}: {email} ({role})")
    await dispose_engine()


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[2] not in {r.value for r in Role}:
        sys.exit('usage: python -m app.services.user_admin <email> <viewer|agent|admin> "Name"')
    secret = os.environ.get("USER_PASSWORD") or getpass.getpass("Password: ")
    asyncio.run(_main(sys.argv[1], sys.argv[2], " ".join(sys.argv[3:]), secret))
