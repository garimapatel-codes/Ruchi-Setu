from app.models import CostBreakdown


def cost_per_pack(pack_size_id: int) -> CostBreakdown:
    """Cost of one pack (ingredients + packaging + fuel + labour) and a suggested minimum price."""
    raise NotImplementedError
