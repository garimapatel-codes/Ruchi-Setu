"""One way for every agent to ask an AI: Lyzr first, Groq as a backup.

The prompts live in agents/prompts/*.md. The same text is pasted into each Lyzr
agent's Instructions; Groq gets it from these files. If you change a prompt in
Lyzr, change the file too (and the other way round).
"""

import logging
import os
from pathlib import Path

from app.agents import groq_client
from app.agents.groq_client import GroqError
from app.agents.lyzr_client import LyzrError, call_agent

log = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

LYZR_AGENT_ENV = {
    "intake": "LYZR_INTAKE_AGENT_ID",
    "setup": "LYZR_SETUP_AGENT_ID",
    "story": "LYZR_STORY_AGENT_ID",
}


class AIUnavailable(RuntimeError):
    """Neither Lyzr nor Groq could answer."""


def prompt(name: str) -> str:
    """The instructions for one agent, from agents/prompts/<name>.md."""
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def ask(agent: str, message: str, json_mode: bool = True) -> str:
    """Send `message` to the named agent. Lyzr first; if it fails, Groq with the same prompt."""
    try:
        reply = call_agent(os.getenv(LYZR_AGENT_ENV[agent], ""), message)
        if reply.strip():
            return reply
        lyzr_problem = "empty reply"
    except LyzrError as exc:
        lyzr_problem = str(exc)

    log.warning("Lyzr %s agent failed (%s); using Groq instead", agent, lyzr_problem)
    try:
        return groq_client.chat(prompt(agent), message, json_mode=json_mode)
    except GroqError as exc:
        raise AIUnavailable(f"Lyzr: {lyzr_problem} | Groq: {exc}") from exc
