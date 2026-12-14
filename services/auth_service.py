"""Database-backed authentication and role checks for the demo application."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any

from database.connection import managed_connection
from database.schema import initialize_auth_schema

PASSWORD_HASH_ITERATIONS = 310_000
DEMO_ACCOUNTS = (
    {
        "email": "customer@dailybrew.demo",
        "password": "Customer@123",
        "role": "customer",
        "display_name": "Demo Customer",
    },
    {
        "email": "admin@dailybrew.demo",
        "password": "Admin@123",
        "role": "admin",
        "display_name": "Demo Admin",
    },
)


class AuthenticationError(Exception):
    """Raised when an authentication operation cannot be completed safely."""


class AuthorizationError(PermissionError):
    """Raised when the authenticated account lacks the required role."""


def demo_accounts_enabled() -> bool:
    environment = os.getenv("DAILY_BREW_ENV", "development").strip().lower()
    return environment not in {"prod", "production"}


def _password_hash(password: str) -> str:
    if not password:
        raise ValueError("Password must not be empty.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_hex, digest_hex = stored_hash.split("$", 3)
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    if (
        algorithm != "pbkdf2_sha256"
        or not 100_000 <= iterations <= 1_000_000
        or len(salt) != 16
        or len(expected_digest) != 32
    ):
        return False
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def _public_user(row: Any) -> dict[str, Any]:
    customer_id = row["customer_id"]
    return {
        "user_id": int(row["user_id"]),
        "email": str(row["email"]),
        "role": str(row["role"]),
        "display_name": str(row["display_name"]),
        "customer_id": int(customer_id) if customer_id is not None else None,
    }


def ensure_demo_accounts(db_path: str | Path | None = None) -> None:
    """Apply additive schema changes and seed local demo users without resetting data."""
    with managed_connection(db_path) as conn:
        initialize_auth_schema(conn)
        if not demo_accounts_enabled():
            return

        now = datetime.now().astimezone().isoformat()
        for account in DEMO_ACCOUNTS:
            existing = conn.execute(
                "SELECT role FROM auth_users WHERE email = ? COLLATE NOCASE",
                (account["email"],),
            ).fetchone()
            if existing is not None:
                if str(existing["role"]) != account["role"]:
                    raise AuthenticationError(
                        f"Configured demo account {account['email']} has an unexpected role."
                    )
                continue
            conn.execute(
                """
                INSERT INTO auth_users
                    (email, password_hash, role, display_name, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    account["email"],
                    _password_hash(account["password"]),
                    account["role"],
                    account["display_name"],
                    now,
                ),
            )


def authenticate(
    email: str,
    password: str,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Verify credentials and return a minimal account identity, or ``None``."""
    normalized_email = str(email or "").strip().casefold()
    if not normalized_email or not password:
        return None
    demo_emails = {account["email"].casefold() for account in DEMO_ACCOUNTS}
    if not demo_accounts_enabled() and normalized_email in demo_emails:
        return None
    with managed_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT user_id, email, password_hash, role, display_name, customer_id
            FROM auth_users
            WHERE email = ? COLLATE NOCASE
            """,
            (normalized_email,),
        ).fetchone()
    if row is None or not _verify_password(password, str(row["password_hash"])):
        return None
    return _public_user(row)


def get_session_user(
    user_id: int | None,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Reload a session identity from SQLite instead of trusting a client-supplied role."""
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        return None
    with managed_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT user_id, email, role, display_name, customer_id
            FROM auth_users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    return _public_user(row) if row is not None else None


def require_role(
    user_id: int | None,
    required_role: str,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Reload an account and enforce its database-backed role."""
    user = get_session_user(user_id, db_path)
    if user is None:
        raise AuthorizationError("Please sign in to continue.")
    if user["role"] != required_role:
        raise AuthorizationError("You do not have permission to access this feature.")
    return user


def clear_authentication(session_state: Any) -> None:
    """Remove identity and account-specific in-memory state when a user logs out."""
    for key in list(session_state.keys()):
        if key in {
            "authenticated_user_id",
            "authenticated_user",
            "login_next_route",
        }:
            session_state.pop(key, None)
        elif key.startswith(("checkout_", "saved_replies", "reply_textarea_")):
            session_state.pop(key, None)
