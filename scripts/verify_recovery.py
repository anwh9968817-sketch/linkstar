"""Recovery drill against synthetic preview DB. Stop preview API/worker first."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from dotenv import dotenv_values
import psycopg
from psycopg import sql
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[1]


def main():
    url = make_url(dotenv_values(ROOT / ".env")["DATABASE_URL"])
    if url.host != "127.0.0.1" or url.port != 55432:
        raise SystemExit("Only runs against the isolated local development cluster.")
    source = url.set(database="linkstar_preview")
    target_name = f"linkstar_drill_{uuid4().hex[:8]}_restore"
    target = URL.create(
        drivername=source.drivername,
        username=source.username,
        host=source.host,
        port=source.port,
        database=target_name,
    )
    directory = ROOT / ".local" / target_name
    files = directory / "restored"
    env = {
        **os.environ,
        "DATABASE_URL": source.render_as_string(hide_password=False),
        "DATA_ROOT": str(ROOT / ".local/preview-files"),
    }
    connect = dict(
        host=url.host, port=url.port, user=url.username, password=url.password
    )
    with psycopg.connect(**connect, dbname="postgres", autocommit=True) as connection:
        connection.execute(
            sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target_name))
        )
    subprocess.run(
        [sys.executable, "scripts/backup.py", "backup", str(directory)],
        cwd=ROOT,
        env=env,
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            "scripts/backup.py",
            "restore",
            str(directory),
            "--target-url",
            target.render_as_string(hide_password=False),
            "--target-files",
            str(files),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    with (
        psycopg.connect(**connect, dbname=source.database) as original,
        psycopg.connect(**connect, dbname=target_name) as restored,
    ):
        counts = {}
        for table in [
            "tasks",
            "artifacts",
            "files",
            "agent_config_versions",
            "task_events",
        ]:
            query = sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))
            before, after = (
                original.execute(query).fetchone()[0],
                restored.execute(query).fetchone()[0],
            )
            assert before == after, table
            counts[table] = after
        records = restored.execute("SELECT storage_key, sha256 FROM files").fetchall()
        for key, expected in records:
            assert (
                hashlib.sha256((files / "files" / key).read_bytes()).hexdigest()
                == expected
            )
    report = {
        "passed": True,
        "database_counts": counts,
        "files_verified": len(records),
        "target_database": target_name,
        "notes": "Separate restored database retained for inspection. Secret backup remains an administrator operation.",
    }
    (ROOT / ".local/recovery-result.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
