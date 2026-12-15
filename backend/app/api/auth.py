"""Registration and login API routes."""

import hashlib
import logging
import os
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.db.conn import get_conn
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    phone: str = Field(min_length=1)
    password: str = Field(min_length=8)
    business_name: str = Field(min_length=1)
    address: str = Field(min_length=1)


@router.post("/register", status_code=201)
def register(data: RegisterRequest) -> dict:
    password_hash = hash_password(data.password)

    try:
        with get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO sellers
                    (name, email, phone, password_hash, business_name, address)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    data.name,
                    data.email,
                    data.phone,
                    password_hash,
                    data.business_name,
                    data.address,
                ),
            )
            seller_id = cursor.lastrowid

    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="A seller with this email or phone number already exists.",
        ) from exc

    return {
        "message": "Registration successful.",
        "seller_id": seller_id,
    }


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


@router.post("/login")
def login(data: LoginRequest) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash FROM sellers WHERE email = ?",
            (data.email,),
        ).fetchone()

    # Use the same response for an unknown email and an incorrect password.
    if row is None or not verify_password(data.password, row["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(row["id"])

    return {
        "message": "Login successful.",
        "seller_id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "access_token": access_token,
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Forgot password
#
# There is no email service, so the reset link is sent to the seller's
# WhatsApp number (when WhatsApp is set up) and always written to the backend
# terminal, where the team can copy it during the demo.
# ---------------------------------------------------------------------------

RESET_MINUTES = 30
log = logging.getLogger("ruchi.auth")


class ForgotRequest(BaseModel):
    email: EmailStr


class ResetRequest(BaseModel):
    token: str = Field(min_length=20)
    password: str = Field(min_length=8)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/forgot-password")
def forgot_password(data: ForgotRequest) -> dict:
    """Make a one-time reset link. Same reply whether or not the email exists."""
    reply = {"message": "If this email is registered, a reset link has been sent."}
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, phone FROM sellers WHERE email = ?", (data.email,)
        ).fetchone()
        if row is None:
            return reply
        token = secrets.token_urlsafe(32)
        expires = datetime.now(UTC) + timedelta(minutes=RESET_MINUTES)
        conn.execute(
            "INSERT INTO password_resets (seller_id, token_hash, expires_at) VALUES (?, ?, ?)",
            (row["id"], _hash_token(token), expires.isoformat()),
        )

    base = (os.getenv("DASHBOARD_URL") or "http://localhost:5173").rstrip("/")
    link = f"{base}/reset-password?token={token}"
    log.warning("Password reset link for %s (valid %s min): %s", data.email, RESET_MINUTES, link)
    try:
        from app.models import OutboundKind, OutboundMessage
        from app.whatsapp import send

        send(
            OutboundMessage(
                to=row["phone"],
                kind=OutboundKind.text,
                text=f"Ruchi-Setu password reset link (valid {RESET_MINUTES} minutes):\n{link}",
            )
        )
    except Exception:  # noqa: BLE001 - WhatsApp may not be set up yet
        log.info("Could not send the reset link on WhatsApp; use the link in this terminal.")
    return reply


@router.post("/reset-password")
def reset_password(data: ResetRequest) -> dict:
    """Set a new password with a valid, unused reset link."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, seller_id, expires_at, used FROM password_resets WHERE token_hash = ?",
            (_hash_token(data.token),),
        ).fetchone()
        if (
            row is None
            or row["used"]
            or datetime.fromisoformat(row["expires_at"]) < datetime.now(UTC)
        ):
            raise HTTPException(400, "This reset link is invalid or has expired.")
        conn.execute(
            "UPDATE sellers SET password_hash = ? WHERE id = ?",
            (hash_password(data.password), row["seller_id"]),
        )
        conn.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row["id"],))
    return {"message": "Password changed. You can log in now."}
