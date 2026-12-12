"""Lyzr-first, Groq-backup tests. No network: both clients are faked."""

import json

import pytest

from app.agents import certificate, groq_client, llm
from app.agents.groq_client import GroqError
from app.agents.llm import AIUnavailable
from app.agents.lyzr_client import LyzrError


def fake_clients(monkeypatch, lyzr=None, groq=None):
    """lyzr/groq: a reply string, or an Exception to raise. Returns the calls made."""
    calls = []

    def _lyzr(agent_id, message, session_id=None):
        calls.append("lyzr")
        if isinstance(lyzr, Exception):
            raise lyzr
        return lyzr

    def _groq(system, user, json_mode=True, vision=False):
        calls.append(("groq", system[:30], vision))
        if isinstance(groq, Exception):
            raise groq
        return groq

    monkeypatch.setattr(llm, "call_agent", _lyzr)
    monkeypatch.setattr(groq_client, "chat", _groq)
    return calls


def test_lyzr_answer_is_used_and_groq_not_called(monkeypatch):
    calls = fake_clients(monkeypatch, lyzr='{"ok": 1}', groq="unused")
    assert llm.ask("intake", "hi") == '{"ok": 1}'
    assert calls == ["lyzr"]


def test_groq_takes_over_when_lyzr_fails(monkeypatch):
    calls = fake_clients(monkeypatch, lyzr=LyzrError("down"), groq='{"ok": 2}')
    assert llm.ask("intake", "hi") == '{"ok": 2}'
    assert calls[1][0] == "groq"
    assert calls[1][1].startswith("You read WhatsApp messages")  # intake prompt file


def test_groq_takes_over_on_empty_lyzr_reply(monkeypatch):
    fake_clients(monkeypatch, lyzr="   ", groq="note")
    assert llm.ask("story", "facts", json_mode=False) == "note"


def test_both_down_raises(monkeypatch):
    fake_clients(monkeypatch, lyzr=LyzrError("down"), groq=GroqError("down too"))
    with pytest.raises(AIUnavailable):
        llm.ask("setup", "recipe")


def test_every_agent_has_a_prompt_file():
    for name in ("intake", "setup", "story", "certificate"):
        assert len(llm.prompt(name)) > 200


def test_groq_needs_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(GroqError):
        groq_client.chat("system", "user")


# --- certificate reader ------------------------------------------------------

GOOD_CERT = {
    "fssai_number": "2 1 2 2 4 0 1 2 0 0 0 1 2 3",
    "business_name": "Lakshmi Home Foods",
    "address": "12 Gandhi Road, Hubballi",
    "fssai_type": "basic_registration",
    "valid_until": "2027-03-31",
    "missing_fields": [],
    "confidence": 0.93,
}


def test_certificate_is_read_with_vision_model(monkeypatch):
    calls = fake_clients(monkeypatch, groq=json.dumps(GOOD_CERT))
    read = certificate.read_certificate(b"\xff\xd8fake-jpeg")
    assert read.fssai_number == "21224012000123"  # spaces removed in code
    assert read.fssai_type == "basic_registration"
    assert read.valid_until == "2027-03-31"
    assert read.missing_fields == []
    assert calls[0][2] is True  # vision=True


def test_short_number_is_dropped_not_guessed(monkeypatch):
    fake_clients(monkeypatch, groq=json.dumps({**GOOD_CERT, "fssai_number": "2122401200"}))
    read = certificate.read_certificate(b"img")
    assert read.fssai_number is None
    assert "fssai_number" in read.missing_fields


def test_bad_date_is_dropped(monkeypatch):
    fake_clients(monkeypatch, groq=json.dumps({**GOOD_CERT, "valid_until": "31/03/2027"}))
    read = certificate.read_certificate(b"img")
    assert read.valid_until is None
    assert "valid_until" in read.missing_fields


def test_not_a_certificate_and_outage(monkeypatch):
    fake_clients(monkeypatch, groq=json.dumps({"missing_fields": ["not_a_certificate"]}))
    assert certificate.read_certificate(b"img").missing_fields == ["not_a_certificate"]
    fake_clients(monkeypatch, groq=GroqError("down"))
    assert certificate.read_certificate(b"img").missing_fields == ["ai_unavailable"]


def test_image_is_sent_as_data_url():
    content = groq_client.image_content("Read this", b"\x89PNG\r\n\x1a\nxyz")
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")
