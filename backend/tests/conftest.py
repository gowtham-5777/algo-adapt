import json
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR, settings
from app.db.session import make_engine


@pytest.fixture
def source_bank():
    return json.loads((ROOT_DIR / "data/processed/algo_adapt/question_bank.json").read_text(encoding="utf-8"))


@pytest.fixture
def db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setattr(settings, "database_url", SecretStr(url))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    engine = make_engine(url)
    with Session(engine) as session:
        yield session
    engine.dispose()
