import os
import sys
import asyncio
import argparse

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_PATH = os.path.join(PROJECT_ROOT, "backend")

if BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)

from app.database.connection import Database
from app.core.config import settings

# Import models so that SQLAlchemy registers all table definitions.
from app.database import models  # noqa: F401


async def initialize_database(drop_existing: bool = False):
    print("=" * 55)
    print("DISTRIBUTED MEMORY GRID - DATABASE INITIALIZATION")
    print("=" * 55)

    database_url = settings.DATABASE_URL

    print(f"Database URL: {database_url.split('@')[-1]}")

    database = Database(database_url)

    try:
        if drop_existing:
            confirmation = input(
                "WARNING: This will delete existing tables. Type YES: "
            )

            if confirmation != "YES":
                print("Database initialization cancelled.")
                return

            await database.drop_tables()
            print("Existing tables dropped.")

        await database.create_tables()

        print("Database tables created successfully.")
        print("Database initialization completed.")

    finally:
        await database.close()

    print("=" * 55)


def main():
    parser = argparse.ArgumentParser(
        description="Initialize Distributed Memory Grid Database"
    )

    parser.add_argument(
        "--drop-existing",
        action="store_true",
        help="Drop existing tables before creating them.",
    )

    args = parser.parse_args()

    asyncio.run(
        initialize_database(
            drop_existing=args.drop_existing
        )
    )


if __name__ == "__main__":
    main()