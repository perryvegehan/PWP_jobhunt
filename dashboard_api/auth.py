"""Single-owner authentication for the private JobHunt dashboard.

Set JOBHUNT_ADMIN_EMAIL, JOBHUNT_ADMIN_PASSWORD_HASH and SESSION_SECRET
in the runtime environment. Never commit their values.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import secrets
import time

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pydantic import BaseModel, EmailStr


class LoginPayload(BaseModel):
    email: str
    password: str


def _verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt),
            int(rounds)
        ).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def install_auth(app):
    admin_email = os.getenv("JOBHUNT_ADMIN_EMAIL", "").strip().lower()
    password_hash = os.getenv("JOBHUNT_ADMIN_PASSWORD_HASH", "")
    secret = os.getenv("SESSION_SECRET", "")
    cookie_secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    allowed_origin = os.getenv("DASHBOARD_ORIGIN", "http://localhost:5173").rstrip("/")
    if not admin_email or not password_hash or len(secret) < 32:
        raise RuntimeError(
            "Private dashboard auth is not configured. Set "
            "JOBHUNT_ADMIN_EMAIL, JOBHUNT_ADMIN_PASSWORD_HASH and "
            "SESSION_SECRET (at least 32 characters)."
        )

    serializer = URLSafeTimedSerializer(secret, salt="pwp-jobhunt-session-v1")
    attempts = defaultdict(list)
    cookie_name = "jobhunt_session"

    @app.middleware("http")
    async def require_owner(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/") and path not in {
            "/api/health", "/api/auth/login"
        }:
            token = request.cookies.get(cookie_name, "")
            try:
                session = serializer.loads(token, max_age=8 * 60 * 60)
                if not hmac.compare_digest(session.get("email", ""), admin_email):
                    raise BadSignature("Wrong owner")
            except (BadSignature, SignatureExpired, AttributeError):
                return JSONResponse({"detail": "Authentication required."}, status_code=401)

            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                origin = request.headers.get("origin")
                if origin and origin.rstrip("/") != allowed_origin:
                    return JSONResponse({"detail": "Request origin not allowed."}, status_code=403)

        return await call_next(request)

    @app.post("/api/auth/login")
    async def login(payload: LoginPayload, request: Request):
        now = time.monotonic()
        key = request.client.host if request.client else "unknown"
        attempts[key] = [stamp for stamp in attempts[key] if now - stamp < 300]
        if len(attempts[key]) >= 8:
            raise HTTPException(429, "Too many login attempts. Try again in five minutes.")
        if not hmac.compare_digest(payload.email.strip().lower(), admin_email) or not _verify_password(payload.password, password_hash):
            attempts[key].append(now)
            raise HTTPException(401, "Invalid email or password.")
        attempts.pop(key, None)
        response = JSONResponse({"authenticated": True, "email": admin_email})
        response.set_cookie(
            cookie_name, serializer.dumps({"email": admin_email}),
            max_age=8 * 60 * 60, httponly=True, secure=cookie_secure,
            samesite="strict", path="/"
        )
        return response

    @app.get("/api/auth/me")
    async def who_am_i(request: Request):
        token = request.cookies.get(cookie_name, "")
        try:
            session = serializer.loads(token, max_age=8 * 60 * 60)
        except (BadSignature, SignatureExpired):
            raise HTTPException(401, "Authentication required.")
        return {"authenticated": True, "email": session["email"]}

    @app.post("/api/auth/logout")
    async def logout():
        response = JSONResponse({"authenticated": False})
        response.delete_cookie(cookie_name, path="/", secure=cookie_secure, httponly=True, samesite="strict")
        return response
