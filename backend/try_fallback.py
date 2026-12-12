"""Check the Groq backup works, by skipping Lyzr on purpose (uses Groq, free).

Run from backend/:  python try_fallback.py
"""

from dotenv import load_dotenv

load_dotenv()

from app.agents import intake, llm  # noqa: E402
from app.agents.lyzr_client import LyzrError  # noqa: E402
from app.models import ProductRef  # noqa: E402


def lyzr_down(agent_id, message, session_id=None):
    raise LyzrError("pretending Lyzr is down")


llm.call_agent = lyzr_down  # force the Groq path

products = [
    ProductRef(product_id=1, name="Mango Pickle", pack_sizes=["200 g jar", "500 g jar"]),
    ProductRef(product_id=2, name="Rice Chakli", pack_sizes=["250 g pack"]),
]
text = "Ramesh Stores 9900000002 wants 24 mango pickle 200g and 10 chakli by Friday"
print(intake.run_intake(text, products, "2026-12-10").model_dump_json(indent=2))
