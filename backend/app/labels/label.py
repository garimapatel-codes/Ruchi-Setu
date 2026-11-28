from app.models import LabelResult


def make_label(order_item_id: int, batch_id: int) -> LabelResult:
    """Make the FSSAI PDF label. Raise FssaiNotVerified unless fssai.check(...).ok_to_label."""
    raise NotImplementedError
