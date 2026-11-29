"""Isolated synthetic browser QA. Never writes accounts into the user's application database."""

import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

import httpx
import psycopg
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]


def main():
    values = dotenv_values(ROOT / ".env")
    url = make_url(values["DATABASE_URL"])
    if url.host != "127.0.0.1" or url.port != 55432:
        raise SystemExit(
            "Preview helper only supports the isolated loopback development database."
        )
    with psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname="postgres",
        autocommit=True,
    ) as conn:
        if not conn.execute(
            "SELECT 1 FROM pg_database WHERE datname='linkstar_preview'"
        ).fetchone():
            conn.execute("CREATE DATABASE linkstar_preview")
    env = {
        **os.environ,
        "DATABASE_URL": url.set(database="linkstar_preview").render_as_string(
            hide_password=False
        ),
        "DATA_ROOT": str(ROOT / ".local/preview-files"),
        "APP_ENV": "development",
        "APP_BASE_URL": "http://127.0.0.1:5173",
    }

    def command(args, **kwargs):
        return subprocess.run(
            [sys.executable, *args], cwd=ROOT, env=env, check=True, **kwargs
        )

    command(["-m", "alembic", "upgrade", "head"])
    # The preview-only account is regenerated for every QA run; its password is never printed/stored.
    import json

    password = secrets.token_urlsafe(32)
    with psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname="linkstar_preview",
    ) as conn:
        exists = conn.execute(
            "SELECT 1 FROM users WHERE login='preview-owner'"
        ).fetchone()
    command(
        [
            "-m",
            "app.cli",
            "reset-password" if exists else "init-admin",
            "--login",
            "preview-owner",
            "--password-stdin",
        ],
        input=password + "\n",
        text=True,
    )
    command(["-m", "app.cli", "seed-demo"])
    children, handles = [], []
    no_window = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        for name, args in [
            (
                "api",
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
            ),
            ("worker", [sys.executable, "-m", "app.worker"]),
            ("web", ["npm.cmd" if os.name == "nt" else "npm", "run", "dev"]),
        ]:
            handle = (ROOT / f".local/preview-{name}.log").open("w", encoding="utf-8")
            handles.append(handle)
            children.append(
                subprocess.Popen(
                    args,
                    cwd=ROOT,
                    env=env,
                    stdout=handle,
                    stderr=handle,
                    creationflags=no_window,
                )
            )
        for _ in range(60):
            try:
                if (
                    httpx.get("http://127.0.0.1:5173/api/v1/health/live").status_code
                    == 200
                ):
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        with httpx.Client(base_url="http://127.0.0.1:5173") as client:
            response = client.post(
                "/api/v1/auth/login",
                json={"login": "preview-owner", "password": password},
            )
            response.raise_for_status()
            token = client.cookies.get("linkstar_session")
            state = {
                "cookies": [
                    {
                        "name": "linkstar_session",
                        "value": token,
                        "domain": "127.0.0.1",
                        "path": "/api",
                        "expires": int(time.time()) + 3600,
                        "httpOnly": True,
                        "secure": False,
                        "sameSite": "Strict",
                    }
                ],
                "origins": [],
            }
            (ROOT / ".local/preview-state.json").write_text(
                json.dumps(state), encoding="utf-8"
            )
        print(
            "QA preview ready: http://127.0.0.1:5173 | isolated linkstar_preview database | .local/preview-state.json",
            flush=True,
        )
        stop_file = ROOT / ".local/preview.stop"
        stop_file.unlink(missing_ok=True)
        while not stop_file.exists() and all(
            child.poll() is None for child in children
        ):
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
                        creationflags=no_window,
                    )
                else:
                    child.terminate()
        for handle in handles:
            handle.close()
        (ROOT / ".local/preview-state.json").unlink(missing_ok=True)
        (ROOT / ".local/preview.stop").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
