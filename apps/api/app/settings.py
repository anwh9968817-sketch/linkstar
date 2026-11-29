import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")


def local_path(name: str, default: str) -> Path:
    path = Path(os.getenv(name, default))
    return path if path.is_absolute() else ROOT / path


DATABASE_URL = os.getenv("DATABASE_URL", "")
if os.getenv("DATABASE_PASSWORD_FILE"):
    password_path = local_path("DATABASE_PASSWORD_FILE", ".local/secrets/db-password")
    if password_path.exists():
        from sqlalchemy.engine import make_url

        DATABASE_URL = (
            make_url(DATABASE_URL)
            .set(password=password_path.read_text().strip())
            .render_as_string(hide_password=False)
        )
DATA_ROOT = local_path("DATA_ROOT", ".local/data")
SECRET_FILE = local_path("SESSION_SECRET_FILE", ".local/secrets/session")
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:5173").rstrip("/")
DEVELOPMENT = os.getenv("APP_ENV", "development") == "development"
if os.getenv("MODEL_PROVIDER", "demo") != "demo":
    raise RuntimeError(
        "M1 only supports MODEL_PROVIDER=demo. No silent fallback from real providers is allowed."
    )
if DEVELOPMENT and urlparse(APP_BASE_URL).hostname not in {
    "localhost",
    "127.0.0.1",
    "::1",
}:
    raise RuntimeError(
        "Development profile is only permitted on loopback; use production with HTTPS."
    )
if not DEVELOPMENT and urlparse(APP_BASE_URL).scheme != "https":
    raise RuntimeError("Production APP_BASE_URL must use HTTPS.")


def session_secret() -> bytes:
    if not SECRET_FILE.exists() or SECRET_FILE.stat().st_size < 32:
        raise RuntimeError(
            "Session secret missing. Run python -m app.cli init-secrets."
        )
    return SECRET_FILE.read_bytes().strip()
