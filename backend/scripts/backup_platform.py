"""Zero-cost backup utility for database (PostgreSQL/MySQL) and persistent uploaded files (storage/)."""

import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings


def main() -> None:
    settings = get_settings()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_dir = settings.storage_path.parent / "backups" / stamp
    backup_dir.mkdir(parents=True, exist_ok=True)

    # 1. Archive uploaded X-rays, reports, prescriptions, and receipts
    if settings.storage_path.exists():
        archive_path = shutil.make_archive(
            str(backup_dir / "storage_files"),
            "gztar",
            root_dir=str(settings.storage_path),
        )
        print(f"[OK] Storage backup created: {archive_path}")

    # 2. Dump database (supports DATABASE_URL PostgreSQL or MySQL)
    db_url = settings.sqlalchemy_database_url
    if db_url.startswith("postgresql"):
        pg_url = db_url.replace("postgresql+psycopg2://", "postgresql://")
        out_sql = backup_dir / "database_backup.sql"
        try:
            subprocess.run(["pg_dump", pg_url, "-f", str(out_sql)], check=True)
            print(f"[OK] PostgreSQL backup created: {out_sql}")
        except FileNotFoundError:
            print("[WARN] pg_dump not found on PATH. Install postgresql-client for automated DB dumps.")
    elif db_url.startswith("mysql"):
        out_sql = backup_dir / "database_backup.sql"
        cmd = [
            "mysqldump",
            f"-h{settings.MYSQL_HOST}",
            f"-P{settings.MYSQL_PORT}",
            f"-u{settings.MYSQL_USER}",
            f"-p{settings.MYSQL_PASSWORD}",
            settings.MYSQL_DATABASE,
        ]
        try:
            with open(out_sql, "w", encoding="utf-8") as f:
                subprocess.run(cmd, stdout=f, check=True)
            print(f"[OK] MySQL backup created: {out_sql}")
        except FileNotFoundError:
            print("[WARN] mysqldump not found on PATH.")

    print(f"[DONE] Backup directory: {backup_dir}")


if __name__ == "__main__":
    main()
