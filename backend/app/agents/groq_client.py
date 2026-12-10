"""Thin HTTP wrapper around Groq (OpenAI-style chat API). Private to agents/.

Used for two things:
- reading FSSAI certificate photos (vision model), and
- a backup for the Lyzr agents if Lyzr is slow or down.

Model names change often on Groq. Set GROQ_TEXT_MODEL / GROQ_VISION_MODEL in .env
to override the defaults (see console.groq.com/docs/models).
"""

import base64
import os
import re

import httpx

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_TEXT_MODEL = "openai/gpt-oss-120b"
DEFAULT_VISION_MODEL = "qwen/qwen3.8-27b"
TIMEOUT_SECONDS = 40

_THINKING = re.compile(r"<think>.*?</think>", re.DOTALL)


class GroqError(RuntimeError):
    """Groq could not be reached, or returned an error."""


def image_content(prompt: str, image: bytes) -> list[dict]:
    """A user message holding a short prompt plus the image as a data URL."""
    mime = "image/png" if image[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    data = base64.b64encode(image).decode("ascii")
    return [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}},
    ]


def chat(
    system: str,
    user: str | list[dict],
    *,
    json_mode: bool = True,
    vision: bool = False,
) -> str:
    """One chat completion. Returns the reply text (any <think> part removed)."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise GroqError("GROQ_API_KEY is not set in backend/.env")

    if vision:
        model = os.getenv("GROQ_VISION_MODEL") or DEFAULT_VISION_MODEL
    else:
        model = os.getenv("GROQ_TEXT_MODEL") or DEFAULT_TEXT_MODEL
    body: dict = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}

    response = _post(body, api_key)
    if response.status_code == 400 and json_mode:
        # Some models don't support JSON mode: try once more without it.
        body.pop("response_format")
        response = _post(body, api_key)
    if response.status_code != 200:
        raise GroqError(f"Groq returned {response.status_code}: {response.text[:300]}")

    try:
        text = response.json()["choices"][0]["message"]["content"] or ""
    except (ValueError, KeyError, IndexError) as exc:
        raise GroqError(f"Unexpected Groq reply: {exc}") from exc
    return _THINKING.sub("", text).strip()


def _post(body: dict, api_key: str) -> httpx.Response:
    try:
        return httpx.post(
            GROQ_CHAT_URL,
            json=body,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT_SECONDS,
        )
    except httpx.HTTPError as exc:
        raise GroqError(f"Groq call failed: {exc}") from exc
