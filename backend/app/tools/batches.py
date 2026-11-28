from app.models import Batch


def make_batch_no(product_code: str, made_on: str, seq: int) -> str:
    """Build a batch number: RS-{CODE}-{YYMMDD}-{NN}."""
    yy, mm, dd = made_on[2:4], made_on[5:7], made_on[8:10]
    return f"RS-{product_code.upper()}-{yy}{mm}{dd}-{seq:02d}"


def create_batch(product_id: int, pack_size_id: int, qty: int, made_on: str) -> Batch:
    """Create a batch; best_before = made_on + shelf_life_days. Refuse if shelf life unknown."""
    raise NotImplementedError
