"""CLI entrypoint for rebuilding the local demo database and seed data."""

from app.db.session import SessionLocal
from app.seed import reset_database, seed_demo_data


def main() -> None:
    session = SessionLocal()
    try:
        reset_database(session)
        seed_demo_data(session)
    finally:
        session.close()


if __name__ == "__main__":
    main()
