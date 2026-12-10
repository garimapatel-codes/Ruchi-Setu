"""Try the certificate reader on a photo (uses Groq, free).

Run from backend/:  python try_certificate.py path\\to\\certificate.jpg
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app.agents.certificate import read_certificate  # noqa: E402

if len(sys.argv) < 2:
    sys.exit("Give the path to a certificate photo, e.g. python try_certificate.py cert.jpg")
image = Path(sys.argv[1]).read_bytes()
print(read_certificate(image).model_dump_json(indent=2))
