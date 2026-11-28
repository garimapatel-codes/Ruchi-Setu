from app.models import FssaiCheck


def check(seller_id: int) -> FssaiCheck:
    """Check FSSAI number format, type held vs type needed, and expiry. (fssai_rules.json)."""
    raise NotImplementedError
