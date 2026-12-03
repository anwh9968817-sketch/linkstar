"""Run the pinned, separately built WeKnora Lite instance on loopback only."""

import argparse
import os
import secrets
import shutil
import subprocess
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".local/weknora-runtime"
TOOLS = ROOT / ".local/weknora-tools"
URL = "http://127.0.0.1:8080"


def healthy():
    try:
        return httpx.get(URL + "/health", timeout=2, trust_env=False).is_success
    except httpx.HTTPError:
        return False


def prepare(source):
    if not (source / "config/config.yaml").is_file():
        raise SystemExit("WeKnora v0.9.1 source config not found.")
    RUNTIME.mkdir(parents=True, exist_ok=True)
    if not (RUNTIME / "config").exists():
        shutil.copytree(source / "config", RUNTIME / "config")
        config = RUNTIME / "config/config.yaml"
        text = config.read_text(encoding="utf-8")
        config.write_text(
            text.replace('host: "0.0.0.0"', 'host: "127.0.0.1"', 1), encoding="utf-8"
        )
    if not (RUNTIME / "migrations").exists():
        shutil.copytree(source / "migrations/sqlite", RUNTIME / "migrations/sqlite")
    env_file = RUNTIME / ".env.lite"
    if not env_file.exists():
        env = {
            "GIN_MODE": "release",
            "LOG_LEVEL": "warn",
            "DB_DRIVER": "sqlite",
            "DB_PATH": (RUNTIME / "data/weknora.db").as_posix(),
            "RETRIEVE_DRIVER": "sqlite",
            "STORAGE_TYPE": "local",
            "LOCAL_STORAGE_BASE_DIR": (RUNTIME / "data/files").as_posix(),
            "STREAM_MANAGER_TYPE": "memory",
            "SYSTEM_AES_KEY": secrets.token_hex(16),
            "JWT_SECRET": secrets.token_hex(32),
            "SERVER_HOST": "127.0.0.1",
            "SERVER_PORT": "8080",
            "WEKNORA_WEB_DIR": (source / "frontend/dist").as_posix(),
            "WEKNORA_SANDBOX_MODE": "disabled",
            "NEO4J_ENABLE": "false",
            "CONCURRENCY_POOL_SIZE": "2",
            "DUCKDB_SKIP_EXTENSION_LOAD": "1",
            "GOLANG_PROTOBUF_REGISTRATION_CONFLICT": "warn",
        }
        env_file.write_text(
            "\n".join(f"{k}={v}" for k, v in env.items()) + "\n", encoding="utf-8"
        )
    if os.name == "nt":
        sid = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value",
            ],
            text=True,
        ).strip()
        subprocess.run(
            [
                "icacls",
                str(RUNTIME),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
                "*S-1-5-18:(OI)(CI)F",
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "icacls",
                str(env_file),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:F",
                "*S-1-5-18:F",
            ],
            check=True,
            capture_output=True,
        )
    print(
        "Separate WeKnora runtime prepared. Secret values were not printed.", flush=True
    )


def run(source):
    if healthy():
        print("WeKnora already responds at " + URL)
        return
    executable = RUNTIME / ("WeKnora-lite.exe" if os.name == "nt" else "WeKnora-lite")
    if not executable.exists() or not (source / "frontend/dist/index.html").exists():
        raise SystemExit(
            "Build the pinned backend and frontend first; see docs/weknora-integration.md."
        )
    prepare(source)
    env = {**os.environ, "ENV_FILE": str(RUNTIME / ".env.lite")}
    if os.name == "nt":
        env["PATH"] = str(TOOLS / "mingw64/bin") + os.pathsep + env["PATH"]
    with (RUNTIME / "service.log").open("ab") as log:
        child = subprocess.Popen(
            [str(executable)],
            cwd=RUNTIME,
            env=env,
            stdout=log,
            stderr=log,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        try:
            for attempt in range(180):
                if child.poll() is not None:
                    raise SystemExit(
                        "WeKnora exited during startup; inspect the private service.log with secrets redacted."
                    )
                if healthy():
                    print(
                        "WeKnora Lite: "
                        + URL
                        + " | Ctrl+C stops this instance; local data persists.",
                        flush=True,
                    )
                    break
                if attempt and attempt % 30 == 0:
                    print(
                        "WeKnora initialization is still running; no port is exposed before it completes.",
                        flush=True,
                    )
                time.sleep(1)
            else:
                raise SystemExit(
                    "WeKnora is still starting; inspect the private runtime log."
                )
            child.wait()
        except KeyboardInterrupt:
            pass
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "run", "status"])
    parser.add_argument("--source", type=Path, default=ROOT.parent / "weknora")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.source.resolve())
    elif args.command == "run":
        run(args.source.resolve())
    else:
        print("WeKnora " + ("responding" if healthy() else "offline") + " at " + URL)


if __name__ == "__main__":
    main()
