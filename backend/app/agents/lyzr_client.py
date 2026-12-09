"""Thin HTTP wrapper around Lyzr Agent Studio. Private to agents/."""

import os
import uuid

import httpx

LYZR_CHAT_URL = "https://agent-prod.studio.lyzr.ai/v3/inference/chat/"
TIMEOUT_SECONDS = 30


class LyzrError(RuntimeError):
    """Lyzr could not be reached, or returned an error."""


def call_agent(agent_id: str, message: str, session_id: str | None = None) -> str:
    """Send one message to a Lyzr agent and return its raw text reply.

    Each call gets a fresh session by default, so Lyzr does not resend old chat
    history with every message (that would waste credits).
    """
    api_key = os.getenv("LYZR_API_KEY")
    if not api_key:
        raise LyzrError("LYZR_API_KEY is not set in backend/.env")
    if not agent_id:
        raise LyzrError("The Lyzr agent ID is not set in backend/.env")

    payload = {
        "user_id": "ruchi-setu",
        "agent_id": agent_id,
        "session_id": session_id or f"{agent_id}-{uuid.uuid4().hex[:10]}",
        "message": message,
    }
    try:
        response = httpx.post(
            LYZR_CHAT_URL,
            json=payload,
            headers={"x-api-key": api_key},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json().get("response", "")
    except (httpx.HTTPError, ValueError) as exc:
        raise LyzrError(f"Lyzr call failed: {exc}") from exc
