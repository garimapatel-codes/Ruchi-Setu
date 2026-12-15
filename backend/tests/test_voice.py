"""Voice notes (F12): WhatsApp audio and website recordings become text for the bot."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import seed
from app.main import app
from app.security import create_access_token
from app.whatsapp import inbound, voice


def _audio_payload(phone: str, wamid: str, media_id: str) -> dict:
    message = {"from": phone, "id": wamid, "type": "audio", "audio": {"id": media_id}}
    return {"entry": [{"changes": [{"value": {"messages": [message]}}]}]}


def test_audio_message_is_parsed_with_media_id():
    msgs = inbound.parse_webhook(_audio_payload("919900000001", "wamid.A1", "MEDIA123"))
    assert msgs[0].kind.value == "audio" and msgs[0].media_id == "MEDIA123"


def test_transcribe_bytes_calls_groq_whisper(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    seen = {}

    def fake_post(url, **kwargs):
        seen["url"], seen["model"] = url, kwargs["data"]["model"]
        seen["prompt"] = kwargs["data"]["prompt"]
        return httpx.Response(200, json={"text": " Made 30 jars of mango pickle today. "})

    monkeypatch.setattr(voice.httpx, "post", fake_post)
    assert voice.transcribe_bytes(b"OggS...") == "Made 30 jars of mango pickle today."
    assert seen["url"].endswith("/audio/transcriptions") and "whisper" in seen["model"]
    assert "jars" in seen["prompt"]  # context so "I made" is not misheard


def test_hint_has_the_sellers_products():
    hint = voice.make_hint(["Mango Pickle", "Rice Chakli"])
    assert "Mango Pickle" in hint and "Rice Chakli" in hint
    assert len(hint) < 700  # Groq allows about 224 tokens


def test_transcribe_errors_are_plain(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(voice.VoiceError):
        voice.transcribe_bytes(b"audio")
    with pytest.raises(voice.VoiceError):
        voice.transcribe_bytes(b"")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "voice.db"))
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-characters")
    monkeypatch.delenv("WHATSAPP_APP_SECRET", raising=False)
    seed()
    sent = []
    monkeypatch.setattr("app.whatsapp.send", lambda msg: sent.append(msg))
    c = TestClient(app)
    c.sent = sent
    return c


def test_whatsapp_voice_note_is_handled_like_text(client, monkeypatch):
    handled = []
    monkeypatch.setattr(voice, "transcribe", lambda media_id, hint=None: "help")
    import app.orchestrator as orch

    real = orch.handle_message

    def spy(msg):
        handled.append(msg.text)
        return real(msg)

    monkeypatch.setattr(orch, "handle_message", spy)
    client.post("/webhook", json=_audio_payload("919900000001", "wamid.V1", "MEDIA1"))
    assert handled == ["help"]
    assert client.sent  # the bot replied


def test_unclear_voice_note_asks_to_type(client, monkeypatch):
    def fail(media_id, hint=None):
        raise voice.VoiceError("no words")

    monkeypatch.setattr(voice, "transcribe", fail)
    client.post("/webhook", json=_audio_payload("919900000001", "wamid.V2", "MEDIA2"))
    assert "couldn't understand that voice note" in client.sent[-1].text


def test_website_voice_upload(client, monkeypatch):
    monkeypatch.setattr(voice, "transcribe_bytes", lambda data, name, hint=None: "help")
    headers = {"Authorization": f"Bearer {create_access_token(1)}"}
    res = client.post(
        "/api/chat/voice", headers=headers, files={"audio": ("note.webm", b"x", "audio/webm")}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["transcript"] == "help" and body["replies"]
