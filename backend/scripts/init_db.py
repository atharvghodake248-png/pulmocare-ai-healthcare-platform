"""Initialize MySQL schema and seed fictional development data."""

from pathlib import Path
import pymysql

from app.config import get_settings


def run_sql_file(cursor, path: Path) -> None:
    lines = [
        line for line in path.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("--")
    ]
    sql = "\n".join(lines)
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        cursor.execute(stmt)


def main() -> None:
    settings = get_settings()
    root = Path(__file__).resolve().parents[2]
    schema_path = root / "database" / "schema.sql"
    seed_path = root / "database" / "seed.sql"

    conn = pymysql.connect(
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            print(f"Applying schema: {schema_path}")
            run_sql_file(cur, schema_path)
            print(f"Applying fictional seed data: {seed_path}")
            run_sql_file(cur, seed_path)
        print("Database initialization complete.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
