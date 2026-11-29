"""Consistent backup requires stopped API/worker. Secret files are backed up separately."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

from sqlalchemy.engine import make_url
from app.settings import DATABASE_URL, DATA_ROOT


def pg_binary(name):
    binary = shutil.which(name)
    if binary:
        return binary
    try:
        import embedded_postgres

        return str(
            Path(embedded_postgres.__file__).parent
            / "pginstall/bin"
            / (name + (".exe" if os.name == "nt" else ""))
        )
    except ImportError:
        raise SystemExit(f"Install matching PostgreSQL client tools: {name}")


def connection_args(url):
    return [
        "-h",
        url.host or "127.0.0.1",
        "-p",
        str(url.port or 5432),
        "-U",
        url.username,
        "-d",
        url.database,
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    backup = sub.add_parser("backup")
    backup.add_argument("directory", type=Path)
    restore = sub.add_parser("restore")
    restore.add_argument("directory", type=Path)
    restore.add_argument(
        "--target-url",
        required=True,
        help="Password-free URL; reads PGPASSWORD or current DB password",
    )
    restore.add_argument("--target-files", type=Path, required=True)
    args = parser.parse_args()
    url = make_url(DATABASE_URL)
    env = {
        **os.environ,
        "PGPASSWORD": os.environ.get("PGPASSWORD") or url.password or "",
    }
    if args.command == "backup":
        args.directory.mkdir(parents=True, exist_ok=False)
        subprocess.run(
            [
                pg_binary("pg_dump"),
                *connection_args(url),
                "-Fc",
                "-f",
                str(args.directory / "database.dump"),
            ],
            env=env,
            check=True,
        )
        with tarfile.open(args.directory / "files.tar.gz", "w:gz") as archive:
            if DATA_ROOT.exists():
                archive.add(DATA_ROOT, arcname="files")
        (args.directory / "manifest.json").write_text(
            json.dumps(
                {
                    "format": 1,
                    "database": url.database,
                    "secrets_included": False,
                    "requires_stopped_writers": True,
                }
            ),
            encoding="utf-8",
        )
        print(
            "Database and files backed up. Secret files need a separate secure backup."
        )
    else:
        target = make_url(args.target_url)
        if target.password:
            raise SystemExit(
                "Do not pass passwords in command-line URLs. Use PGPASSWORD."
            )
        if not target.database.endswith("_restore") or target.database == url.database:
            raise SystemExit(
                "Restore only into a separate empty database whose name ends in _restore."
            )
        if args.target_files.exists() and any(args.target_files.iterdir()):
            raise SystemExit("Restore files directory must be empty.")
        import psycopg

        with psycopg.connect(
            host=target.host,
            port=target.port or 5432,
            user=target.username,
            password=env["PGPASSWORD"],
            dbname=target.database,
        ) as connection:
            if connection.execute(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
            ).fetchone()[0]:
                raise SystemExit(
                    "Restore target contains tables; refusing to overwrite."
                )
        subprocess.run(
            [
                pg_binary("pg_restore"),
                *connection_args(target),
                "--no-owner",
                "--no-acl",
                "--exit-on-error",
                str(args.directory / "database.dump"),
            ],
            env=env,
            check=True,
        )
        args.target_files.mkdir(parents=True, exist_ok=True)
        with tarfile.open(args.directory / "files.tar.gz", "r:gz") as archive:
            archive.extractall(args.target_files, filter="data")
        print(
            "Restored into a separate database and files directory. Restore secrets securely before serving."
        )


if __name__ == "__main__":
    main()
