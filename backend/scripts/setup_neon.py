"""Apply versioned migrations and seed the catalog without creating demo credentials."""
import argparse
from pathlib import Path

from dotenv import load_dotenv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", required=True, type=Path)
    args = parser.parse_args()
    load_dotenv(args.env.resolve(), override=True)
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import func, select
    from app.db.session import SessionLocal, engine
    from app.models import Assessment, Attempt, Concept, LearnerMastery, Question, Topic, User
    from scripts.seed_db import seed_db

    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    print("Alembic upgrade head: PASS")
    protected = (User, Assessment, Attempt, LearnerMastery)
    with SessionLocal.begin() as db:
        before = [db.scalar(select(func.count()).select_from(model)) for model in protected]
        seed_db(db, create_demo=False)
    with SessionLocal.begin() as db:
        seed_db(db, create_demo=False)
        after = [db.scalar(select(func.count()).select_from(model)) for model in protected]
        assert before == after, "Learner row counts changed during seed"
        counts = {model.__tablename__: db.scalar(select(func.count()).select_from(model))
                  for model in (Topic, Concept, Question)}
    print(f"Idempotent seed x2: PASS; learner row counts preserved; {counts}")
    engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Connection errors can contain credentials; report only the exception class.
        print(f"Setup failed: {type(exc).__name__}; inspect securely before retrying")
        raise SystemExit(1)
