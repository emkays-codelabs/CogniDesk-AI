"""Bring the database to the latest migration, once: `python -m app.migrate`.

The cloud pipeline runs this from the image it is about to release, before the services change, so
one process migrates and every service only verifies (RUN_MIGRATIONS=false). Prints the revision.
Must NOT: be imported by the API or the worker.
"""

import asyncio
import sys

from app.core.config import get_settings, redact_url
from app.core.database import create_tables, dispose_engine, get_engine, verify_schema


async def main() -> int:
    print(f"migrating {redact_url(get_settings().database_url)}")
    try:
        await create_tables(get_engine())
        print(f"database is at revision {await verify_schema(get_engine())}")
        return 0
    except Exception as exc:  # noqa: BLE001 - report the class only: messages can echo the URL
        print(f"migration failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    finally:
        await dispose_engine()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
