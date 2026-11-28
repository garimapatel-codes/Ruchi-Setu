from app.models import NutritionPer100g


def estimate(product_id: int) -> NutritionPer100g:
    """Estimate nutrition per 100 g from the recipe and data/nutrition_reference.json."""
    raise NotImplementedError
