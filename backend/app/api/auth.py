"""Registration and login API routes."""

import sqlite3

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
