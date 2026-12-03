"""Seller API routes."""

import sqlite3
import hashlib
import secrets

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.conn import get_conn

router = APIRouter(prefix="/api/seller", tags=["seller"])


class SellerCreate(BaseModel):
    name: str
    phone: str
    address: str
    email: str
    password: str
    business_name: str
    annual_turnover_paise: int | None = None
    customer_care: str | None = None


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        600000,
    )
    return f"{salt.hex()}${hashed.hex()}"


@router.post("")
def create_seller(seller: SellerCreate) -> dict:
    """Create a seller and return the saved record."""

    try:
        with get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO sellers (
                    name, phone, address, email, password_hash,
                    business_name, annual_turnover_paise, customer_care
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    seller.name,
                    seller.phone,
                    seller.address,
                    seller.email,
                    hash_password(seller.password),
                    seller.business_name,
                    seller.annual_turnover_paise,
                    seller.customer_care,
                ),
            )

            seller_id = cursor.lastrowid

            row = conn.execute(
                """
                SELECT id, name, phone, address, email, business_name,
                       annual_turnover_paise, customer_care
                FROM sellers WHERE id = ?
                """,
                (seller_id,),
            ).fetchone()

    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="A seller with this phone number or email already exists.",
        ) from exc

    return dict(row)


@router.get("")
def get_seller_by_phone(phone: str):
    """Look up a seller using their phone number."""

    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id, name, phone, address, email, business_name,
                   annual_turnover_paise, customer_care
            FROM sellers WHERE phone = ?
            """,
            (phone,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Seller not found.")

    return dict(row)
