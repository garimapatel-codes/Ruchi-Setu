from app.models import IntakeResult, ProductRef


def run_intake(text: str, products: list[ProductRef], today: str) -> IntakeResult:
    """Extract a structured order from a seller's message (one AI call)."""
    raise NotImplementedError
