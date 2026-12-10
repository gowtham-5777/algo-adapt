from pathlib import Path

from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import ROOT_DIR, settings


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s", "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })


def database_url(*, migrations=False):
    """Resolve local SQLite paths against the repo, independent of CLI cwd."""
    value = settings.database_url.get_secret_value()
    if migrations and value.startswith(("postgres:", "postgresql:", "postgresql+")) and settings.database_url_unpooled.get_secret_value():
        value = settings.database_url_unpooled.get_secret_value()
    url = make_url(value)
    if url.drivername in ("postgres", "postgresql"):
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername.startswith("sqlite") and url.database not in (None, "", ":memory:"):
        if not Path(url.database).is_absolute():
            url = url.set(database=str(ROOT_DIR / url.database))
    return url


def make_engine(url):
    engine = create_engine(url, pool_pre_ping=True, connect_args={"check_same_thread": False}
                           if str(url).startswith("sqlite") else {"connect_timeout": 10})
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine


engine = make_engine(database_url())
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db
