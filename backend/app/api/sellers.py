"""Seller API routes."""

import sqlite3
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.api.deps import Seller
from app.db.conn import get_conn
from app.models import FssaiType
from app.security import hash_password
from app.tools import fssai

router = APIRouter(prefix="/api/seller", tags=["seller"])

_FSSAI_TRIGGER_FIELDS = frozenset(
    {"annual_turnover_paise", "fssai_number", "fssai_type", "fssai_valid_until"}
)
_UPDATABLE_COLUMNS = frozenset(
    {
        "name",
        "business_name",
        "address",
        "annual_turnover_paise",
        "customer_care",
        "fssai_number",
        "fssai_type",
        "fssai_valid_until",
    }
)


class SellerCreate(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    address: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=8)
    business_name: str = Field(min_length=1)
    annual_turnover_paise: int | None = None
    customer_care: str | None = None


class SellerUpdate(BaseModel):
    name: str | None = None
    business_name: str | None = None
    address: str | None = None
    annual_turnover_paise: int | None = Field(default=None, ge=0)
    customer_care: str | None = Field(default=None, max_length=32)
    fssai_number: str | None = Field(default=None, pattern=r"^\d{14}$")
    fssai_type: FssaiType | None = None
    fssai_valid_until: str | None = None

    @field_validator("name", "business_name", "address")
    @classmethod
    def _non_empty_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty.")
        return cleaned

    @field_validator("fssai_valid_until")
    @classmethod
    def _valid_iso_date(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("fssai_valid_until must be a valid ISO date (YYYY-MM-DD).") from exc
        if len(value) != 10:
            raise ValueError("fssai_valid_until must use YYYY-MM-DD format.")
        return value


def _seller_me_response(seller) -> dict:
    return {
        "id": seller["id"],
        "name": seller["name"],
        "email": seller["email"],
        "phone": seller["phone"],
        "business_name": seller["business_name"],
        "address": seller["address"],
        "annual_turnover_paise": seller["annual_turnover_paise"],
        "fssai_number": seller["fssai_number"],
        "fssai_type": seller["fssai_type"],
        "fssai_valid_until": seller["fssai_valid_until"],
        "fssai_verified": seller["fssai_verified"],
        "customer_care": seller["customer_care"],
    }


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
def get_seller_by_phone(phone: str, seller: Seller) -> dict:
    """Look up the authenticated seller using their phone number."""
    if phone != seller["phone"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    return {
        "id": seller["id"],
        "name": seller["name"],
        "phone": seller["phone"],
        "address": seller["address"],
        "email": seller["email"],
        "business_name": seller["business_name"],
        "annual_turnover_paise": seller["annual_turnover_paise"],
        "customer_care": seller["customer_care"],
    }


@router.get("/me")
def get_current_seller(seller: Seller) -> dict:
    """Return the profile of the seller identified by the access token."""
    return _seller_me_response(seller)


@router.patch("/me")
def update_current_seller(body: SellerUpdate, seller: Seller) -> dict:
    """Update allowed profile fields for the authenticated seller."""
    updates = {
        k: (v.value if isinstance(v, FssaiType) else v)
        for k, v in body.model_dump(exclude_unset=True).items()
        if k in _UPDATABLE_COLUMNS
    }

    if updates:
        assignments = ", ".join(f"{col} = ?" for col in updates)
        params = [*updates.values(), seller["id"]]
        with get_conn() as conn:
            conn.execute(f"UPDATE sellers SET {assignments} WHERE id = ?", params)

        if updates.keys() & _FSSAI_TRIGGER_FIELDS:
            check = fssai.check(seller["id"])
            with get_conn() as conn:
                conn.execute(
                    "UPDATE sellers SET fssai_verified = ? WHERE id = ?",
                    (int(check.ok_to_label), seller["id"]),
                )

    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sellers WHERE id = ?", (seller["id"],)).fetchone()
    return _seller_me_response(row)
