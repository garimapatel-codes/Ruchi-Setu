"""Try the real intake agent on one message (uses 1 Lyzr call).

Run from backend/:  python try_intake.py "Ramesh Stores 9900000002 wants 24 mango pickle 200g by Friday"
"""

import sys
from datetime import date

from dotenv import load_dotenv

load_dotenv()

from app.agents.intake import run_intake  # noqa: E402
from app.models import ProductRef  # noqa: E402

PRODUCTS = [
    ProductRef(product_id=1, name="Mango Pickle", pack_sizes=["200 g jar", "500 g jar"]),
    ProductRef(product_id=2, name="Rice Chakli", pack_sizes=["250 g pack"]),
]

text = " ".join(sys.argv[1:]) or "made 30 mango 200g today"
print(run_intake(text, PRODUCTS, date.today().isoformat()).model_dump_json(indent=2))
