from app.models import ReserveResult, ShortfallPlan


def plan(order_id: int, reserve: ReserveResult) -> ShortfallPlan:
    """Batches to cook, ingredient totals, ready-by date, buyer delay draft."""
    raise NotImplementedError
