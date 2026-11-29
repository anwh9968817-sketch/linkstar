import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, Request
from sqlalchemy import select

from .db import LoginAttempt, Membership, SessionLocal, SessionToken, User, now
from .settings import APP_BASE_URL, session_secret

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        self.status, self.code, self.message, self.details = (
            status,
            code,
            message,
            details,
        )


def fail(status, code, message):
    raise AppError(status, code, message)


def db_session():
    with SessionLocal.begin() as db:
        yield db


def token_hash(token: str):
    return hmac.new(session_secret(), token.encode(), hashlib.sha256).hexdigest()


@dataclass
class Identity:
    user: User
    member: Membership
    session: SessionToken

    def can_read(self, department: str):
        return (
            self.member.role == "owner" or department in self.member.department_scopes
        )

    def can_write(self, department: str):
        return self.member.role in {
            "owner",
            "supervisor",
            "operator",
        } and self.can_read(department)

    def can_approve(self, department: str):
        return self.member.role in {"owner", "supervisor"} and self.can_read(department)


def identify(db, token: str | None):
    if not token:
        fail(401, "UNAUTHENTICATED", "请先登录")
    session = db.scalar(
        select(SessionToken).where(SessionToken.token_hash == token_hash(token))
    )
    if not session or session.revoked or session.expires_at <= now():
        fail(401, "SESSION_EXPIRED", "会话已失效，请重新登录")
    user = db.get(User, session.user_id)
    member = db.scalar(select(Membership).where(Membership.user_id == user.id))
    if user.disabled or not member:
        fail(403, "ACCOUNT_DISABLED", "成员已停用或授权已撤回")
    return Identity(user, member, session)


def current_identity(request: Request, db=Depends(db_session)):
    identity = identify(db, request.cookies.get("linkstar_session"))
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        csrf = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(identity.session.csrf, csrf):
            fail(403, "CSRF_INVALID", "请求校验失败，请刷新后重试")
        check_origin(request)
    return identity


def check_origin(request: Request):
    if request.headers.get("origin") not in {None, APP_BASE_URL}:
        fail(403, "ORIGIN_REJECTED", "请求来源不被允许")


def login(db, request, login_name: str, password: str):
    check_origin(request)
    key = token_hash(f"{request.client.host}:{login_name.casefold().strip()}")
    # Per-login/IP key lock avoids a process-local rate limiter and handles concurrent attempts.
    from sqlalchemy import text

    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": int(key[:15], 16)})
    attempt = db.get(LoginAttempt, key)
    if not attempt:
        attempt = LoginAttempt(key=key, count=0, window_at=now())
        db.add(attempt)
    if attempt.window_at < now() - timedelta(minutes=5):
        attempt.window_at, attempt.count = now(), 0
    if attempt.count >= 10:
        # Commit rate-limit state, including failed attempts, before returning errors.
        db.commit()
        fail(429, "LOGIN_RATE_LIMIT", "登录尝试过多，请五分钟后重试")
    user = db.scalar(select(User).where(User.login == login_name.casefold().strip()))
    try:
        valid = hasher.verify(user.password_hash if user else DUMMY_HASH, password)
    except VerificationError:
        valid = False
    if not valid or not user or user.disabled:
        attempt.count += 1
        db.commit()
        fail(401, "LOGIN_FAILED", "账号或密码错误")
    attempt.count = 0
    member = db.scalar(select(Membership).where(Membership.user_id == user.id))
    if not member:
        fail(403, "MEMBERSHIP_REQUIRED", "账号没有企业授权")
    token = secrets.token_urlsafe(48)
    session = SessionToken(
        user_id=user.id,
        token_hash=token_hash(token),
        csrf=secrets.token_urlsafe(32),
        expires_at=now() + timedelta(hours=8),
    )
    db.add(session)
    return token, Identity(user, member, session)


def identity_view(identity):
    return {
        "user": {"id": str(identity.user.id), "login": identity.user.login},
        "membership": {
            "role": identity.member.role,
            "department_scopes": identity.member.department_scopes,
        },
        "csrf_token": identity.session.csrf,
        "permissions": {
            "create_tasks": identity.member.role in {"owner", "supervisor", "operator"},
            "approve": identity.member.role in {"owner", "supervisor"},
            "settings": identity.member.role in {"owner", "admin"},
        },
    }
