"""
One-time database initializer.

Usage (after setting the MySQL env vars or DATABASE_URL):
    cd backend
    python -m scripts.init_db

Env vars used (see app/db/database.py):
    MYSQL_HOST / MYSQL_PORT / MYSQL_USER / MYSQL_PASSWORD / MYSQL_DB
    or DATABASE_URL=mysql+pymysql://user:pass@host:3306/copo_attainment
"""

from app.db.database import engine, Base, DATABASE_URL
import app.models.orm  # noqa: F401  (registers all tables on Base)


def main() -> None:
    print(f"Connecting to: {DATABASE_URL.split('@')[-1]}")
    Base.metadata.create_all(bind=engine)
    print("All tables created successfully:")
    for table in Base.metadata.sorted_tables:
        print(f"  - {table.name}")


if __name__ == "__main__":
    main()
