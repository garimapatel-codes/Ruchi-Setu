import json
import re
from datetime import date, timedelta
from pathlib import Path

from app.db import get_conn
from app.models import FssaiCheck, FssaiType

RULES_PATH = Path(__file__).resolve().parents[3] / "data" / "fssai_rules.json"


def check(seller_id: int) -> FssaiCheck:
    rules = json.loads(RULES_PATH.read_text())

    with get_conn() as conn:
        seller = conn.execute("SELECT * FROM sellers WHERE id = ?", (seller_id,)).fetchone()

    if seller is None:
        raise ValueError(f"Seller {seller_id} not found")

    number = seller["fssai_number"] or ""
    has_number = bool(number.strip())
    format_ok = bool(re.fullmatch(rf"\d{{{rules['number_length']}}}", number.strip()))

    turnover = seller["annual_turnover_paise"]
    type_needed = FssaiType.unknown

    if turnover is not None:
        for rule in rules["registration_by_turnover_paise"]:
            if rule["max_paise"] is None or turnover <= rule["max_paise"]:
                type_needed = FssaiType(rule["type"])
                break

    try:
        type_held = FssaiType(seller["fssai_type"])
    except ValueError:
        type_held = FssaiType.unknown

    expiry = seller["fssai_valid_until"]
    today = date.today()
    not_expired = False
    expires_soon = False

    try:
        expiry_date = date.fromisoformat(expiry) if expiry else None
        if expiry_date:
            not_expired = expiry_date >= today
            expires_soon = (
                today <= expiry_date <= (today + timedelta(days=rules["expiry_warning_days"]))
            )
    except ValueError:
        pass

    missing = []

    if not has_number:
        missing.append("FSSAI number is missing.")
    elif not format_ok:
        missing.append("FSSAI number must contain exactly 14 digits.")

    if type_needed == FssaiType.unknown:
        missing.append("Annual turnover is missing; required licence type cannot be determined.")
    elif type_held != type_needed:
        missing.append(f"Required licence type is {type_needed.value}.")

    if not not_expired:
        missing.append("FSSAI licence is missing, has an invalid expiry date, or has expired.")

    ok_to_label = (
        has_number
        and format_ok
        and type_needed != FssaiType.unknown
        and type_held == type_needed
        and not_expired
    )

    if not_expired:
        guidance = "FSSAI details are valid."
        if expires_soon:
            guidance += (
                " Your licence expires within 60 days. Renew it at "
                + rules["links"]["apply_or_renew"]
            )
    else:
        guidance = (
            "Please obtain or renew your FSSAI licence at "
            + rules["links"]["apply_or_renew"]
            + ". Labels cannot be generated until the licence is valid."
        )

    return FssaiCheck(
        has_number=has_number,
        format_ok=format_ok,
        type_held=type_held,
        type_needed=type_needed,
        not_expired=not_expired,
        expires_within_60_days=expires_soon,
        ok_to_label=ok_to_label,
        missing=missing,
        guidance=guidance,
    )
