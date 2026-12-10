from pydantic import SecretStr
from sqlalchemy import func, select
from app.core.config import settings
from app.db.session import database_url
from app.models import User
from scripts.seed_db import seed_db


def test_neon_urls_use_psycopg_and_direct_migrations(monkeypatch):
    monkeypatch.setattr(settings, "database_url", SecretStr("postgresql://user:secret@pool.example/db?sslmode=require"))
    monkeypatch.setattr(settings, "database_url_unpooled", SecretStr("postgresql://user:secret@direct.example/db?sslmode=require"))
    assert database_url().drivername == "postgresql+psycopg"
    assert database_url().host == "pool.example"
    assert database_url(migrations=True).host == "direct.example"
    assert database_url().query["sslmode"] == "require"


def test_sqlite_never_uses_hosted_migration_url(monkeypatch):
    monkeypatch.setattr(settings, "database_url", SecretStr("sqlite:///:memory:"))
    monkeypatch.setattr(settings, "database_url_unpooled", SecretStr("postgresql://user:secret@production.example/db"))
    assert database_url(migrations=True).drivername == "sqlite"


def test_hosted_seed_does_not_create_demo_credentials(db):
    seed_db(db, create_demo=False)
    assert db.scalar(select(func.count()).select_from(User)) == 0
