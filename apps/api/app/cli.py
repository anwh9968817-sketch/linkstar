import argparse
import getpass
import os
import secrets
import sys

from .settings import ROOT, SECRET_FILE, local_path


def init_secrets():
    for path in [
        SECRET_FILE,
        local_path("CONNECTOR_KEY_FILE", ".local/secrets/connector"),
        local_path("DATABASE_PASSWORD_FILE", ".local/secrets/db-password"),
    ]:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("x", encoding="utf-8") as stream:
                stream.write(secrets.token_urlsafe(48))
            if os.name != "nt":
                # PostgreSQL container has a different UID; only its password file is shared read-only.
                path.chmod(0o644 if path.name == "db-password" else 0o600)
    print("Secret files ready; values were not printed.")


def main():
    parser = argparse.ArgumentParser(
        description="LinkStar initialization (no built-in passwords)"
    )
    parser.add_argument(
        "command",
        choices=[
            "init-secrets",
            "init-admin",
            "seed-demo",
            "export-openapi",
            "reset-password",
        ],
    )
    parser.add_argument("--login")
    parser.add_argument("--password-stdin", action="store_true")
    args = parser.parse_args()
    if args.command == "init-secrets":
        init_secrets()
        return
    if args.command == "export-openapi":
        import json
        from .main import app

        path = ROOT / ".local/openapi.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            json.dumps(app.openapi(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("OpenAPI exported to .local/openapi.json")
        return
    from sqlalchemy import select
    from .auth import hasher
    from .db import Membership, Organization, User, transaction
    from .seed import seed_demo, seed_organization

    if args.command in {"init-admin", "reset-password"}:
        login = (args.login or input("管理员账号: ")).strip().casefold()
        if not 1 <= len(login) <= 100:
            raise SystemExit("Account name must contain 1–100 characters.")
        password = (
            sys.stdin.readline().rstrip("\r\n")
            if args.password_stdin
            else getpass.getpass("密码（至少 12 位）: ")
        )
        if len(password) < 12 or len(password) > 256:
            raise SystemExit("Password must contain 12–256 characters.")
        if not args.password_stdin and getpass.getpass("确认密码: ") != password:
            raise SystemExit("Passwords do not match.")
        with transaction() as db:
            existing = db.scalar(select(User).where(User.login == login))
            if args.command == "reset-password":
                if not existing:
                    raise SystemExit("Account does not exist.")
                existing.password_hash = hasher.hash(password)
                from .db import SessionToken

                for session in db.scalars(
                    select(SessionToken).where(SessionToken.user_id == existing.id)
                ):
                    session.revoked = True
            else:
                if existing:
                    raise SystemExit(
                        "Account already exists. Use reset-password to reset it."
                    )
                org = db.scalar(select(Organization).limit(1))
                if not org:
                    org = Organization(name="LinkStar 演示办公室")
                    db.add(org)
                    db.flush()
                # CLI init-admin is only for the first owner; later member management is a separate feature.
                if db.scalar(select(Membership).where(Membership.role == "owner")):
                    raise SystemExit(
                        "An owner already exists. Member management is not yet available in M1."
                    )
                seed_organization(db, org)
                user = User(login=login, password_hash=hasher.hash(password))
                db.add(user)
                db.flush()
                db.add(
                    Membership(
                        org_id=org.id,
                        user_id=user.id,
                        role="owner",
                        department_scopes=["content", "bd", "selection", "ads"],
                    )
                )
        print("Account initialized; password was not printed.")
    elif args.command == "seed-demo":
        with transaction() as db:
            member = db.scalar(
                select(Membership).where(Membership.role == "owner").limit(1)
            )
            if not member:
                raise SystemExit(
                    "Initialize an administrator first: python -m app.cli init-admin"
                )
            org, user = (
                db.get(Organization, member.org_id),
                db.get(User, member.user_id),
            )
            seed_organization(db, org)
            seed_demo(db, org, user)
        print("Synthetic demo records and four queued tasks are ready (idempotent).")


if __name__ == "__main__":
    main()
