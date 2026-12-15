"""Try voice notes: turn an audio file into text with Groq Whisper (free).

Run from backend/:  python try_voice.py path\\to\\voice.ogg
WhatsApp voice notes are .ogg; .mp3, .m4a, .wav and .webm also work.
Add --compare to see how each model and setting hears the same file.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app.whatsapp.voice import make_hint, transcribe_bytes  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit("Give the path to an audio file, e.g. python try_voice.py voice.ogg")
path = Path(args[0])
audio = path.read_bytes()
hint = make_hint(["Mango Pickle", "Rice Chakli", "Spiced Peanut Mix"])

if "--compare" not in sys.argv:
    print("Heard:", transcribe_bytes(audio, path.name, hint=hint))
    sys.exit()

for model in ("whisper-large-v3", "whisper-large-v3-turbo"):
    os.environ["GROQ_WHISPER_MODEL"] = model
    for label, h in (("with hint", hint), ("no hint", " ")):
        print(f"{model:24} {label:10}", transcribe_bytes(audio, path.name, hint=h))
