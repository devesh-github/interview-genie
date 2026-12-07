"""InterviewGenie database backup and offline recovery."""

import argparse
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path


if os.getenv("IG_DATABASE_URL") is not None:
    raise SystemExit("SQLite utility only. Clear IG_DATABASE_URL for local backup or recovery.")

ROOT = Path(__file__).resolve().parents[1]

DATABASE = Path(
    os.getenv(
        "IG_DATABASE_PATH",
        str(ROOT / "interview_genie.db"),
    )
).resolve()

BACKUP_DIR = Path.home() / "InterviewGenie-Backups"


def check_database(path):
    if not path.is_file():
        raise RuntimeError(f"Database not found: {path}")

    with closing(sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True,
    )) as conn:

        result = conn.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        if result != [("ok",)]:
            raise RuntimeError(
                f"Database integrity check failed: {result}"
            )

        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table'"
            )
        }

        required = {
            "users",
            "profiles",
            "questions",
            "answers",
        }

        if not required.issubset(tables):
            raise RuntimeError(
                "Not a recognized InterviewGenie database"
            )


def copy_database(source, destination):
    source = source.resolve()
    destination = destination.resolve()

    if source == destination:
        raise RuntimeError(
            "Source and destination must differ"
        )

    if destination.exists():
        raise RuntimeError(
            f"Destination already exists: {destination}"
        )

    check_database(source)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with closing(sqlite3.connect(
        source.as_uri() + "?mode=ro",
        uri=True,
    )) as src:

        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)

    check_database(destination)


def backup():
    stamp = datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f"
    )

    destination = (
        BACKUP_DIR / f"interview_genie-{stamp}.db"
    )

    copy_database(DATABASE, destination)

    print("Backup completed successfully")
    print(f"Source: {DATABASE}")
    print(f"Backup: {destination}")
    print("Integrity check: OK")

    return destination


def restore(source):
    source = source.resolve()

    check_database(source)

    if source == DATABASE:
        raise RuntimeError(
            "Cannot restore from the live database"
        )

    print(f"Restore source: {source}")
    print(f"Target database: {DATABASE}")
    print("All InterviewGenie processes must be stopped.")

    if input("Type RESTORE to continue: ") != "RESTORE":
        print("Restore cancelled")
        return

    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(DATABASE) + suffix).exists():
            raise RuntimeError(
                "SQLite sidecar detected. "
                "Do not delete it manually."
            )

    if DATABASE.exists():
        print("Creating pre-restore safety backup...")
        backup()

    stamp = datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f"
    )

    temporary = DATABASE.with_name(
        f"{DATABASE.name}.restore-{stamp}.db"
    )

    copy_database(source, temporary)

    os.replace(temporary, DATABASE)

    check_database(DATABASE)

    print("Database restored successfully")
    print("Integrity check: OK")


def main():
    parser = argparse.ArgumentParser(
        description="InterviewGenie database management"
    )

    sub = parser.add_subparsers(
        dest="command",
        required=True,
    )

    sub.add_parser("backup")

    verify = sub.add_parser("verify")
    verify.add_argument("file", type=Path)

    recover = sub.add_parser("restore")
    recover.add_argument("file", type=Path)

    args = parser.parse_args()

    if args.command == "backup":
        backup()

    elif args.command == "verify":
        check_database(args.file.resolve())
        print("Database integrity check: OK")

    elif args.command == "restore":
        restore(args.file)


if __name__ == "__main__":
    main()
