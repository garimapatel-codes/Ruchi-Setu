from app.models import SetupResult


def run_setup(text: str) -> SetupResult:
    """Turn a spoken/typed recipe into product data. Never guess shelf life."""
    raise NotImplementedError
