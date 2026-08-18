from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def _clean_db_url(url: str) -> tuple[str, dict]:
    """
    Normalize a Postgres URL for SQLAlchemy + asyncpg.

    Handles two common deployment scenarios:

    NeonDB (external, SSL required):
      postgresql://user:pass@host.neon.tech/db?sslmode=require&channel_binding=require
      → strips sslmode + channel_binding from URL, passes ssl=True via connect_args

    Render PostgreSQL private network (internal, no SSL):
      postgresql://user:pass@dpg-xxx-a/db   (no sslmode in URL)
      → no SSL connect_args added; internal network doesn't require it

    Root cause of the ssl='true' error: SQLAlchemy 2.x asyncpg dialect converts
    'sslmode=require' in the URL query string into ssl='true' (lowercase string)
    and passes it as a kwarg to asyncpg.connect(). asyncpg's SSLMode enum has no
    'true' attribute → AttributeError. Fix: strip sslmode from the URL and pass
    ssl=True (Python bool) via connect_args instead.
    """
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]

    parsed = urlparse(url)
    params = parse_qs(parsed.query, keep_blank_values=True)

    # Check if SSL was requested, then remove it from the URL
    sslmode = params.pop("sslmode", [None])[0]
    needs_ssl = sslmode in ("require", "verify-ca", "verify-full")

    # Strip params asyncpg does not understand in the DSN
    for unsupported in ("channel_binding", "ssl"):
        params.pop(unsupported, None)

    cleaned = parsed._replace(query=urlencode(params, doseq=True))
    cleaned_url = urlunparse(cleaned)

    # Pass ssl as a Python bool via connect_args — asyncpg handles this correctly
    connect_args: dict = {"ssl": True} if needs_ssl else {}
    return cleaned_url, connect_args

_db_url, _connect_args = _clean_db_url(settings.database_url)

engine = create_async_engine(_db_url, echo=False, connect_args=_connect_args)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
