import asyncio
import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from psycopg import AsyncConnection
from psycopg.errors import UniqueViolation

from app.auth.schemas import RegisterRequest
from app.config import settings

ph = PasswordHasher()

# Used to keep login timing equal for existing and non-existing users
DUMMY_HASH = ph.hash("dummy-password-for-timing")


# ---------- Errors ----------

class UserAlreadyExists(Exception):
    def __init__(self, field: str):
        self.field = field


class InvalidToken(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class EmailNotVerified(Exception):
    pass


# ---------- Helpers ----------

def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(ph.hash, password)


async def verify_password(password_hash: str, password: str) -> bool:
    try:
        return await asyncio.to_thread(ph.verify, password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# ---------- Users ----------

async def create_user(conn: AsyncConnection, data: RegisterRequest) -> dict:
    password_hash = await hash_password(data.password)
    try:
        cur = await conn.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, username, email, is_verified
            """,
            (data.username, data.email, password_hash),
        )
    except UniqueViolation as e:
        field = "username" if e.diag.constraint_name == "users_username_key" else "email"
        raise UserAlreadyExists(field) from e
    return await cur.fetchone()


async def get_user(conn: AsyncConnection, user_id: int) -> dict | None:
    cur = await conn.execute(
        "SELECT id, username, email, is_verified FROM users WHERE id = %s",
        (user_id,),
    )
    return await cur.fetchone()


# ---------- Email verification ----------

async def create_verification_token(conn: AsyncConnection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    await conn.execute(
        """
        INSERT INTO email_verification_tokens (user_id, token_hash, expires_at)
        VALUES (%s, %s, now() + %s)
        """,
        (user_id, hash_token(token), timedelta(hours=settings.verification_token_ttl_hours)),
    )
    return token


async def verify_email(conn: AsyncConnection, token: str) -> None:
    # Single atomic UPDATE: a token can never be used twice, even concurrently
    cur = await conn.execute(
        """
        UPDATE email_verification_tokens
        SET used_at = now()
        WHERE token_hash = %s
          AND used_at IS NULL
          AND expires_at > now()
        RETURNING user_id
        """,
        (hash_token(token),),
    )
    row = await cur.fetchone()
    if row is None:
        raise InvalidToken()

    await conn.execute(
        "UPDATE users SET is_verified = TRUE WHERE id = %s",
        (row["user_id"],),
    )


async def resend_verification(conn: AsyncConnection, email: str) -> tuple[dict, str] | None:
    """Return (user, token) if a new email should be sent, otherwise None."""
    cur = await conn.execute(
        """
        SELECT id, username, email FROM users
        WHERE email = %s AND is_verified = FALSE
        FOR UPDATE
        """,
        (email,),
    )
    user = await cur.fetchone()
    if user is None:
        return None

    cur = await conn.execute(
        """
        SELECT 1 FROM email_verification_tokens
        WHERE user_id = %s AND created_at > now() - %s
        """,
        (user["id"], timedelta(seconds=settings.resend_cooldown_seconds)),
    )
    if await cur.fetchone():
        return None

    await conn.execute(
        "DELETE FROM email_verification_tokens WHERE user_id = %s AND used_at IS NULL",
        (user["id"],),
    )
    token = await create_verification_token(conn, user["id"])
    return user, token


# ---------- Login / sessions ----------

async def authenticate(conn: AsyncConnection, login: str, password: str) -> dict:
    cur = await conn.execute(
        """
        SELECT id, password_hash, is_verified FROM users
        WHERE username = %s OR email = %s
        """,
        (login, login),
    )
    user = await cur.fetchone()

    if user is None:
        await verify_password(DUMMY_HASH, password)
        raise InvalidCredentials()
    if not await verify_password(user["password_hash"], password):
        raise InvalidCredentials()
    if not user["is_verified"]:
        raise EmailNotVerified()

    # Upgrade the hash if Argon2 parameters have changed since it was created
    if ph.check_needs_rehash(user["password_hash"]):
        await conn.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (await hash_password(password), user["id"]),
        )
    return user


async def issue_refresh_token(conn: AsyncConnection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    await conn.execute(
        """
        INSERT INTO refresh_tokens (user_id, token_hash, expires_at)
        VALUES (%s, %s, now() + %s)
        """,
        (user_id, hash_token(token), timedelta(days=settings.refresh_token_ttl_days)),
    )
    return token


async def rotate_refresh_token(conn: AsyncConnection, token: str) -> tuple[int, str]:
    cur = await conn.execute(
        """
        UPDATE refresh_tokens
        SET revoked_at = now()
        WHERE token_hash = %s AND revoked_at IS NULL AND expires_at > now()
        RETURNING user_id
        """,
        (hash_token(token),),
    )
    row = await cur.fetchone()
    if row is None:
        raise InvalidToken()
    new_token = await issue_refresh_token(conn, row["user_id"])
    return row["user_id"], new_token


async def revoke_refresh_token(conn: AsyncConnection, token: str) -> None:
    await conn.execute(
        "UPDATE refresh_tokens SET revoked_at = now() WHERE token_hash = %s AND revoked_at IS NULL",
        (hash_token(token),),
    )
