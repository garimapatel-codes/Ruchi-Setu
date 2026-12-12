import json
import re
from datetime import date, timedelta
from pathlib import Path

from app.db import get_conn
from app.models import FssaiCheck, FssaiType

RULES_PATH = Path(__file__).resolve().parents[3] / "data" / "fssai_rules.json"

# Higher number = higher level. A higher licence than needed is fine (SRS FR-9).
LEVEL = {
    FssaiType.unknown: 0,
    FssaiType.basic_registration: 1,
    FssaiType.state_licence: 2,
    FssaiType.central_licence: 3,
}
NAME = {
    FssaiType.unknown: "an unknown FSSAI type",
    FssaiType.basic_registration: "Basic Registration",
    FssaiType.state_licence: "State Licence",
    FssaiType.central_licence: "Central Licence",
}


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

    level_ok = type_needed != FssaiType.unknown and LEVEL[type_held] >= LEVEL[type_needed]

    missing = []

    if not has_number:
        missing.append("You haven't added your FSSAI number yet.")
    elif not format_ok:
        missing.append("Your FSSAI number should be exactly 14 digits.")

    if type_needed == FssaiType.unknown:
        missing.append("Tell us your yearly sales, so we can check which FSSAI type you need.")
    elif type_held == FssaiType.unknown:
        missing.append(
            "We couldn't tell which FSSAI type you hold. Please upload your certificate."
        )
    elif not level_ok:
        missing.append(
            f"For your yearly sales you need a {NAME[type_needed]}, "
            f"but you hold a {NAME[type_held]}."
        )

    if not expiry:
        missing.append("We don't have your FSSAI expiry date. Please upload your certificate.")
    elif not not_expired:
        missing.append(f"Your FSSAI registration expired on {_nice(expiry)}.")

    ok_to_label = has_number and format_ok and level_ok and not_expired

    if ok_to_label:
        guidance = "Your FSSAI details are valid."
        if expires_soon:
            guidance += (
                f" It expires on {_nice(expiry)}, within {rules['expiry_warning_days']} days."
                " Renew it at " + rules["links"]["apply_or_renew"]
            )
    else:
        guidance = (
            f"Apply or renew on FoSCoS: {rules['links']['apply_or_renew']}\n"
            f"Free help under PMFME: {rules['links']['pmfme_help']}\n"
            "Labels stay locked until your FSSAI is valid."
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


def _nice(iso: str) -> str:
    """'2026-03-31' -> '31 Mar 2026'."""
    try:
        return date.fromisoformat(iso).strftime("%d %b %Y").lstrip("0")
    except ValueError:
        return iso
