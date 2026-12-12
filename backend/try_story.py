"""Try the real story writer on the demo Mango Pickle (uses 1 Lyzr call).

Run from backend/:  python try_story.py
"""

from dotenv import load_dotenv

load_dotenv()

from app.agents.story import run_story  # noqa: E402
from app.models import Ingredient, Product  # noqa: E402

mango = Product(
    id=1,
    seller_id=1,
    code="MNG",
    name="Mango Pickle",
    veg=True,
    ingredients=[
        Ingredient(name="raw mango", qty_per_batch=5, unit="kg"),
        Ingredient(name="mustard oil", qty_per_batch=1.5, unit="l"),
        Ingredient(name="salt", qty_per_batch=0.5, unit="kg"),
        Ingredient(name="red chilli powder", qty_per_batch=0.25, unit="kg"),
        Ingredient(name="mustard seeds", qty_per_batch=0.25, unit="kg"),
    ],
    allergens=["mustard"],
    allergens_confirmed=True,
    storage_instructions="Store in a cool, dry place. Use a dry spoon.",
)

result = run_story(mango, maker="Lakshmi Home Foods", place="Hubballi, Karnataka")
print(result.note)
print(f"\n({len(result.note)} characters)")
