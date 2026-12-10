"""The hosted-database spelling of the connection string is accepted."""

from app.core.database import asyncpg_url


def test_sslmode_becomes_the_asyncpg_ssl_argument():
    url = "postgresql+asyncpg://u:p@db.example.co:5432/postgres?sslmode=require"

    assert asyncpg_url(url) == "postgresql+asyncpg://u:p@db.example.co:5432/postgres?ssl=require"


def test_a_local_url_is_left_alone():
    url = "postgresql+asyncpg://cognidesk:pw@postgres:5432/cognidesk"

    assert asyncpg_url(url) == url
