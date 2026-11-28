from app.models import Batch, ReserveResult


def reserve(order_id: int) -> ReserveResult:
    """Reserve jars for every order item, oldest batch first, skip expired."""
    raise NotImplementedError


def release(order_id: int) -> None:
    """Undo a reservation when an order is cancelled."""
    raise NotImplementedError


def current_stock(seller_id: int) -> list[Batch]:
    """All batches with qty_left > 0, oldest first."""
    raise NotImplementedError
