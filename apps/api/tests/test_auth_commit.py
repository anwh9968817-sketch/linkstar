import asyncio
from http.cookies import SimpleCookie
from threading import Event

import httpx
from sqlalchemy import select

from app.auth import db_session, token_hash
from app.db import SessionLocal, SessionToken, transaction
from app.main import app


def test_login_session_is_committed_when_cookie_is_sent(owner):
    headers_sent = Event()
    visible_at_response_start = []

    def delayed_request_cleanup():
        with SessionLocal.begin() as db:
            yield db
            # Force the request cleanup to happen after cookie delivery, as it
            # may on a real server. Login itself must persist before that point.
            assert headers_sent.wait(5)

    async def observed_app(scope, receive, send):
        async def observe(message):
            if message["type"] == "http.response.start":
                try:
                    cookies = SimpleCookie()
                    for name, value in message["headers"]:
                        if name.lower() == b"set-cookie":
                            cookies.load(value.decode("latin1"))
                    token = cookies["linkstar_session"].value
                    with transaction() as db:
                        visible_at_response_start.append(
                            db.scalar(
                                select(SessionToken.id).where(
                                    SessionToken.token_hash == token_hash(token)
                                )
                            )
                            is not None
                        )
                finally:
                    headers_sent.set()
            await send(message)

        await app(scope, receive, observe)

    async def login():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=observed_app),
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"login": owner["login"], "password": owner["password"]},
            )
            assert response.status_code == 200

    app.dependency_overrides[db_session] = delayed_request_cleanup
    try:
        asyncio.run(login())
    finally:
        headers_sent.set()
        app.dependency_overrides.pop(db_session, None)
    assert visible_at_response_start == [True]
