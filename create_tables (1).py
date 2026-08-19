"""
Quick local-dev bootstrap: creates every table from models.py directly,
without Alembic. Convenient for first spinning up docker-compose's Postgres
and getting a working schema fast.

    python -m app.create_tables

For anything beyond local dev, use Alembic migrations instead (`alembic
upgrade head`) so schema changes are tracked and reversible.
"""
from app.database import Base, engine
from app import models  # noqa: F401 -- import needed so Base.metadata sees every table


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Tables created:", sorted(Base.metadata.tables.keys()))


if __name__ == "__main__":
    main()
