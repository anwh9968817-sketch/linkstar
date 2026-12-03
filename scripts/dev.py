"""Local development helper. Run using .venv/Scripts/python.exe on Windows."""

import argparse
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def run(args, **kwargs):
    subprocess.run(args, cwd=ROOT, check=True, **kwargs)


def db_binary(name):
    import embedded_postgres

    binary_root = Path(embedded_postgres.__file__).parent / "pginstall" / "bin"
    return str(binary_root / (name + (".exe" if os.name == "nt" else "")))


def start_database():
    LOCAL.mkdir(exist_ok=True)
    pgdata = LOCAL / "postgres"
    if not (LOCAL / "db-password").exists():
        (LOCAL / "db-password").write_text(secrets.token_urlsafe(36), encoding="utf-8")
    if not (pgdata / "PG_VERSION").exists():
        run(
            [
                db_binary("initdb"),
                "-D",
                str(pgdata),
                "-U",
                "linkstar",
                "--encoding=UTF8",
                "--locale=C",
                "--auth-host=scram-sha-256",
                "--auth-local=scram-sha-256",
                f"--pwfile={LOCAL / 'db-password'}",
            ],
            creationflags=NO_WINDOW,
        )
    status = subprocess.run(
        [db_binary("pg_ctl"), "-D", str(pgdata), "status"],
        capture_output=True,
        creationflags=NO_WINDOW,
    )
    if status.returncode:
        run(
            [
                db_binary("pg_ctl"),
                "-D",
                str(pgdata),
                "-l",
                str(LOCAL / "postgres.log"),
                "-o",
                "-h 127.0.0.1 -p 55432",
                "-w",
                "start",
            ],
            creationflags=NO_WINDOW,
        )
    password = (LOCAL / "db-password").read_text().strip()
    import psycopg
    from psycopg import sql

    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        user="linkstar",
        password=password,
        dbname="postgres",
        autocommit=True,
    ) as conn:
        for name in ["linkstar", "linkstar_test"]:
            if not conn.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (name,)
            ).fetchone():
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    if not (ROOT / ".env").exists():
        template = (ROOT / ".env.example").read_text(encoding="utf-8")
        template = template.replace(
            "linkstar:CHANGE_ME@127.0.0.1:5432/linkstar",
            f"linkstar:{password}@127.0.0.1:55432/linkstar",
        )
        (ROOT / ".env").write_text(template, encoding="utf-8")
    print(
        "Development PostgreSQL ready on loopback:55432 (SCRAM; credentials not printed)."
    )


def setup():
    start_database()
    run([sys.executable, "-m", "app.cli", "init-secrets"])
    run([sys.executable, "-m", "alembic", "upgrade", "head"])
    run([sys.executable, "-m", "app.cli", "export-openapi"])


def up():
    start_database()
    run([sys.executable, "-m", "alembic", "upgrade", "head"])
    # Ordinary subprocesses stay in the current terminal; no visible helper windows are spawned.
    commands = [
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        [sys.executable, "-m", "app.worker"],
        [
            shutil.which("npm.cmd" if os.name == "nt" else "npm")
            or str(LOCAL / "tools" / "npm.cmd"),
            "run",
            "dev",
        ],
    ]
    children = []
    try:
        for command in commands:
            children.append(
                subprocess.Popen(command, cwd=ROOT, creationflags=NO_WINDOW)
            )
        print(
            "LinkStar: http://127.0.0.1:5173 | Ctrl+C stops API, worker and web; database persists.",
            flush=True,
        )
        while all(p.poll() is None for p in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                        capture_output=True,
                        creationflags=NO_WINDOW,
                    )
                else:
                    child.terminate()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["setup", "db", "up", "db-stop"])
    args = parser.parse_args()
    if args.command == "setup":
        setup()
    elif args.command == "db":
        start_database()
    elif args.command == "up":
        up()
    else:
        run(
            [db_binary("pg_ctl"), "-D", str(LOCAL / "postgres"), "-w", "stop"],
            creationflags=NO_WINDOW,
        )


if __name__ == "__main__":
    main()
