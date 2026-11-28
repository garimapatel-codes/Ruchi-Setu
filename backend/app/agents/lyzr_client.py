"""Thin HTTP wrapper around Lyzr Agent Studio. Private to agents/."""


def call_agent(agent_id: str, message: str, session_id: str = "default") -> str:
    """Send one message to a Lyzr agent and return its raw text reply."""
    # TODO(AI & agents): confirm endpoint + payload shape from Lyzr docs.
    raise NotImplementedError
