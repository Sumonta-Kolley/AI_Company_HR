"""Password verification and revocable server-side browser sessions."""
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from pwdlib import PasswordHash
from sqlalchemy import delete, insert, select, update

from portal_models import users, sessions, rate_limits

passwords = PasswordHash.recommended()
DUMMY_HASH = passwords.hash(secrets.token_urlsafe(24))
COOKIE = "workmind_session"


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


class RateLimiter:
    def __init__(self):
        self.events = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, key, maximum, seconds=60):
        now = time.monotonic()
        with self.lock:
            for expired in [k for k, v in self.events.items() if not v or v[-1] <= now - seconds]:
                del self.events[expired]
            entries = self.events[key]
            while entries and entries[0] <= now - seconds:
                entries.popleft()
            if len(entries) >= maximum:
                raise HTTPException(429, "Too many attempts. Please wait one minute and try again.")
            entries.append(now)


class DatabaseRateLimiter:
    """Fixed-window limits shared by all serverless instances via row locking."""
    def __init__(self, engine):
        self.engine = engine

    def check(self, key, maximum, seconds=60):
        now, key_hash = utcnow(), digest(key)
        if self.engine.dialect.name == "mysql":
            from sqlalchemy.dialects.mysql import insert as upsert
            seed = upsert(rate_limits).values(key_hash=key_hash, window_start=now, attempts=0)
            seed = seed.on_duplicate_key_update(key_hash=seed.inserted.key_hash)
        elif self.engine.dialect.name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert as upsert
            seed = upsert(rate_limits).values(key_hash=key_hash, window_start=now, attempts=0).on_conflict_do_nothing()
        else:
            raise RuntimeError("Unsupported rate-limit database.")
        rejected = False
        with self.engine.begin() as connection:
            connection.execute(seed)
            row = connection.execute(select(rate_limits).where(rate_limits.c.key_hash == key_hash)
                                     .with_for_update()).mappings().one()
            count = row["attempts"] if now - row["window_start"] < timedelta(seconds=seconds) else 0
            if count >= maximum:
                rejected = True
            else:
                connection.execute(update(rate_limits).where(rate_limits.c.key_hash == key_hash).values(
                    attempts=count + 1, window_start=row["window_start"] if count else now))
        if rejected:
            raise HTTPException(429, "Too many attempts. Please wait one minute and try again.")


def create_user(engine, name, email, password):
    if not 12 <= len(password) <= 256:
        raise ValueError("Use a password with 12 to 256 characters.")
    if not name.strip() or len(name.strip()) > 120:
        raise ValueError("Enter a name between 1 and 120 characters.")
    from pydantic import TypeAdapter, EmailStr
    email = str(TypeAdapter(EmailStr).validate_python(email.strip())).lower()
    with engine.begin() as connection:
        return connection.execute(insert(users).values(name=name.strip(), email=email,
                                                       password_hash=passwords.hash(password))).inserted_primary_key[0]


def verify_login(engine, email, password):
    with engine.connect() as connection:
        user = connection.execute(select(users).where(users.c.email == email.strip().lower())).mappings().first()
    valid = passwords.verify(password, user["password_hash"] if user else DUMMY_HASH)
    if not user or not valid:
        raise HTTPException(401, "Email or password is incorrect.")
    return dict(user)


def new_session(engine, user_id, old_token=None):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with engine.begin() as connection:
        connection.execute(delete(sessions).where(sessions.c.expires_at <= utcnow()))
        if old_token:
            connection.execute(delete(sessions).where(sessions.c.token_hash == digest(old_token)))
        connection.execute(insert(sessions).values(token_hash=digest(token), user_id=user_id,
            csrf_token=csrf, expires_at=utcnow() + timedelta(hours=8)))
    return token, csrf


def current_user(request: Request):
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 200:
        raise HTTPException(401, "Please sign in to continue.")
    with request.app.state.engine.connect() as connection:
        user = connection.execute(select(users.c.id, users.c.name, users.c.email, sessions.c.csrf_token)
            .join(sessions, users.c.id == sessions.c.user_id)
            .where(sessions.c.token_hash == digest(token), sessions.c.expires_at > utcnow())).mappings().first()
    if not user:
        raise HTTPException(401, "Your session has expired. Please sign in again.")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        supplied = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(supplied, user["csrf_token"]):
            raise HTTPException(403, "Please refresh the page and try again.")
    return dict(user)
