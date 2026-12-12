"""Shared helpers for the website API: who is logged in."""

import sqlite3
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import get_conn
from app.security import verify_access_token

_bearer = HTTPBearer(auto_error=False)


def current_seller(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> sqlite3.Row:
    """The seller from the 'Authorization: Bearer <token>' header (token from /api/auth/login)."""
    if credentials is None:
        raise HTTPException(
            401,
            "Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        seller_id = verify_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            401,
            "Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    with get_conn() as conn:
        seller = conn.execute("SELECT * FROM sellers WHERE id = ?", (seller_id,)).fetchone()
    if seller is None:
        raise HTTPException(404, "Seller not found.")
    return seller


Seller = Annotated[sqlite3.Row, Depends(current_seller)]
