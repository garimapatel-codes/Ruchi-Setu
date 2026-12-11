"""Try the real setup agent on one recipe (uses 1 Lyzr call).

Run from backend/:  python try_setup.py "My lemon pickle: 4 kg lemons at 80 rupees a kg ..."
"""

import sys

from dotenv import load_dotenv

load_dotenv()

from app.agents.setup import run_setup  # noqa: E402

text = " ".join(sys.argv[1:]) or (
    "My lemon pickle: 4 kg lemons at 80 rupees a kg, 600 g salt, 50 g turmeric. "
    "One batch makes 25 jars of 200 g, I sell each for 110 rupees. Keep in a cool dry place."
)
print(run_setup(text).model_dump_json(indent=2))
