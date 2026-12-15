"""Telegram channel: parsing, linking a chat to a seller, replies, voice, webhook."""

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import demo_seller_phone, seed
from app.models import Button, OutboundKind, OutboundMessage
from app.telegram import api, bot, links
from app.telegram.inbound import parse_update

SELLER_CHAT = 5001
SELLER_USER = 7001


@pytest.fixture
def tg(tmp_path, monkeypatch):
    """Seeded database + a fake Telegram API that records every call."""
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-characters")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:fake-token")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()
    calls: list[tuple[str, dict]] = []

    def fake_call(method, *, files=None, **params):
        calls.append((method, params))
        return {"file_path": "voice/file.oga", "file_size": 10} if method == "getFile" else True

    monkeypatch.setattr(api, "call", fake_call)
    return calls


def _texts(calls):
    return [p["text"] for m, p in calls if m == "sendMessage"]


def _message(update_id, **message):
    message.setdefault("chat", {"id": SELLER_CHAT, "type": "private"})
    message.setdefault("from", {"id": SELLER_USER})
    message.setdefault("date", 1797350000)
    return {"update_id": update_id, "message": message}


def _contact(update_id, phone, user_id=SELLER_USER):
    return _message(
        update_id, contact={"phone_number": phone, "user_id": user_id, "first_name": "L"}
    )


def _run(raw):
    upd = parse_update(raw)
    assert upd is not None
    bot.process_update(upd)


def _link_seller():
    links.link(SELLER_CHAT, demo_seller_phone())


# --- parsing ---------------------------------------------------------------------------


def test_parse_text_command_voice_photo_contact_and_button():
    assert parse_update(_message(1, text="hello")).kind == "text"
    cmd = parse_update(_message(2, text="/start@RuchiSetuBot"))
    assert (cmd.kind, cmd.command) == ("command", "start")
    voice = parse_update(_message(3, voice={"file_id": "V1"}))
    assert (voice.kind, voice.file_id) == ("voice", "V1")
    photo = parse_update(
        _message(
            4, photo=[{"file_id": "small", "file_size": 10}, {"file_id": "big", "file_size": 99}]
        )
    )
    assert photo.file_id == "big"
    contact = parse_update(_contact(5, "+91 99000 00001"))
    assert (contact.kind, contact.contact_user_id) == ("contact", SELLER_USER)
    button = parse_update(
        {
            "update_id": 6,
            "callback_query": {
                "id": "cb1",
                "from": {"id": SELLER_USER},
                "data": "YES:3",
                "message": {"chat": {"id": SELLER_CHAT, "type": "private"}},
            },
        }
    )
    assert (button.kind, button.button_data, button.callback_id) == ("button", "YES:3", "cb1")


def test_groups_edits_and_junk_are_ignored():
    assert parse_update(_message(1, text="hi", chat={"id": -5, "type": "group"})) is None
    assert parse_update({"update_id": 2, "edited_message": {"text": "x"}}) is None
    assert parse_update({"nope": True}) is None
    assert parse_update("not a dict") is None


# --- linking a chat to a seller -----------------------------------------------------------


def test_unknown_chat_is_asked_to_share_its_number(tg):
    _run(_message(1, text="Made 30 jars today"))

    method, params = tg[-1]
    assert method == "sendMessage"
    assert params["reply_markup"]["keyboard"][0][0]["request_contact"] is True
    assert links.phone_for_chat(SELLER_CHAT) is None


def test_sharing_someone_elses_contact_does_not_link(tg):
    _run(_contact(1, demo_seller_phone(), user_id=999))

    assert links.phone_for_chat(SELLER_CHAT) is None
    assert "your own number" in _texts(tg)[-1]


def test_unregistered_number_is_sent_to_register(tg):
    _run(_contact(1, "+91 98888 77777"))

    assert links.phone_for_chat(SELLER_CHAT) is None
    assert "/register" in _texts(tg)[-1]


def test_sharing_your_own_registered_number_links_the_chat(tg):
    _run(_contact(1, "+" + demo_seller_phone()))

    assert links.phone_for_chat(SELLER_CHAT) == demo_seller_phone()
    assert "Connected to Lakshmi Home Foods" in _texts(tg)[-1]
    assert tg[-1][1]["reply_markup"] == {"remove_keyboard": True}


def test_linking_again_moves_the_number_to_the_new_chat(tg):
    _link_seller()
    links.link(6002, demo_seller_phone())

    assert links.phone_for_chat(SELLER_CHAT) is None
    assert links.chat_for_phone(demo_seller_phone()) == 6002


def test_unlink_command(tg):
    _link_seller()
    _run(_message(1, text="/unlink"))

    assert links.phone_for_chat(SELLER_CHAT) is None
    assert "Disconnected" in _texts(tg)[-1]


# --- talking to the bot --------------------------------------------------------------------


def test_linked_chat_talks_to_the_same_bot_as_whatsapp(tg):
    _link_seller()
    _run(_message(1, text="add product"))

    assert "Tell me about your product" in _texts(tg)[-1]


def test_start_when_linked_shows_help(tg):
    _link_seller()
    _run(_message(1, text="/start"))

    assert "connected" in _texts(tg)[-1]


def test_replies_buttons_and_buyer_messages(tg, monkeypatch, tmp_path):
    _link_seller()
    pdf = tmp_path / "label.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    seller = demo_seller_phone()
    seen = []

    def fake_bot(msg):
        seen.append(msg)
        return [
            OutboundMessage(
                to=seller,
                kind=OutboundKind.buttons,
                text="Send it?",
                buttons=[Button(id="YES:9", title="Yes"), Button(id="NO:9", title="No")],
            ),
            OutboundMessage(to="919876500001", kind=OutboundKind.text, text="Your order is ready"),
            OutboundMessage(
                to="919876500001",
                kind=OutboundKind.document,
                document_path=str(pdf),
                caption="Label",
            ),
        ]

    monkeypatch.setattr("app.orchestrator.handle_message", fake_bot)
    _run(_message(1, text="order"))

    assert seen[0].phone == seller and seen[0].channel == "telegram"
    sends = [(m, p) for m, p in tg if m in ("sendMessage", "sendDocument")]
    assert sends[0][1]["reply_markup"]["inline_keyboard"] == [
        [{"text": "Yes", "callback_data": "YES:9"}],
        [{"text": "No", "callback_data": "NO:9"}],
    ]
    # The buyer never opened the bot, so the seller gets it to forward.
    assert sends[1][1]["chat_id"] == SELLER_CHAT
    assert "For your buyer (+91 9876500001)" in sends[1][1]["text"]
    assert sends[2][0] == "sendDocument"
    assert "For your buyer" in sends[2][1]["caption"]


def test_button_tap_is_answered_and_passed_on(tg, monkeypatch):
    _link_seller()
    seen = []
    monkeypatch.setattr("app.orchestrator.handle_message", lambda msg: seen.append(msg) or [])
    _run(
        {
            "update_id": 1,
            "callback_query": {
                "id": "cb9",
                "from": {"id": SELLER_USER},
                "data": "APPROVE:4",
                "message": {"chat": {"id": SELLER_CHAT, "type": "private"}},
            },
        }
    )

    assert ("answerCallbackQuery", {"callback_query_id": "cb9"}) in tg
    assert seen[0].kind == "button" and seen[0].button_payload == "APPROVE:4"


def test_voice_note_is_transcribed_and_shown(tg, monkeypatch):
    _link_seller()
    heard = []
    monkeypatch.setattr(
        "app.whatsapp.voice.transcribe",
        lambda media_id, hint=None: heard.append(media_id) or "made 2 jars of mango pickle",
    )
    monkeypatch.setattr("app.orchestrator.handle_message", lambda msg: heard.append(msg.text) or [])
    _run(_message(1, voice={"file_id": "VOICE1"}))

    assert heard == ["tg:VOICE1", "made 2 jars of mango pickle"]
    assert "🎤 Heard: made 2 jars of mango pickle" in _texts(tg)


def test_voice_note_that_cannot_be_heard(tg, monkeypatch):
    _link_seller()

    def boom(media_id, hint=None):
        raise RuntimeError("no Groq key")

    monkeypatch.setattr("app.whatsapp.voice.transcribe", boom)
    _run(_message(1, voice={"file_id": "VOICE1"}))

    assert "couldn't understand that voice note" in _texts(tg)[-1]


def test_stickers_get_a_polite_answer(tg):
    _link_seller()
    _run(_message(1, sticker={"file_id": "S"}))

    assert "text, a voice note or a photo" in _texts(tg)[-1]


# --- media -----------------------------------------------------------------------------


def test_media_ids_from_telegram_go_to_telegram(monkeypatch):
    from app.whatsapp import media

    got = []
    monkeypatch.setattr(
        "app.telegram.download_file", lambda fid, kind: got.append((fid, kind)) or b"x"
    )
    media.download_media("tg:AB12")
    media.download_media("tg:CD34", allowed=media.AUDIO_CONTENT_TYPES)

    assert got == [("AB12", "image"), ("CD34", "audio")]


class _FakeResponse:
    def __init__(self, content):
        self.status_code = 200
        self.content = content


class _FakeClient:
    content = b""

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get(self, url):
        assert "123:fake-token" in url
        return _FakeResponse(self.content)


@pytest.mark.parametrize(
    "content, kind, ok",
    [
        (b"OggS....", "audio", True),
        (b"\xff\xd8\xff\xe0jpeg", "image", True),
        (b"\x89PNG....", "image", True),
        (b"RIFF\x00\x00\x00\x00WEBPVP8", "image", True),
        (b"<html>nope", "image", False),
        (b"\xff\xd8\xff\xe0jpeg", "audio", False),
    ],
)
def test_downloaded_files_are_checked(tg, monkeypatch, content, kind, ok):
    _FakeClient.content = content
    monkeypatch.setattr("app.telegram.api.httpx.Client", _FakeClient)
    if ok:
        assert api.download_file("F1", kind) == content
    else:
        with pytest.raises(ValueError):
            api.download_file("F1", kind)


def test_big_files_are_refused(tg, monkeypatch):
    monkeypatch.setattr(
        api, "call", lambda method, **p: {"file_path": "x", "file_size": 9 * 1024 * 1024}
    )
    with pytest.raises(ValueError):
        api.download_file("F1", "image")


# --- the webhook -----------------------------------------------------------------------


@pytest.fixture
def client(tg, monkeypatch):
    processed = []
    monkeypatch.setattr("app.telegram.process_update", lambda upd: processed.append(upd))
    from app.main import app

    test_client = TestClient(app)
    test_client.processed = processed
    return test_client


def test_webhook_refuses_calls_without_the_secret(client):
    update = _message(1, text="hi")
    assert client.post("/telegram/webhook", json=update).status_code == 403
    wrong = {"X-Telegram-Bot-Api-Secret-Token": "wrong"}
    assert client.post("/telegram/webhook", json=update, headers=wrong).status_code == 403
    assert client.processed == []


def test_webhook_handles_each_update_once(client):
    headers = {"X-Telegram-Bot-Api-Secret-Token": api.webhook_secret()}
    update = _message(42, text="hi")

    assert client.post("/telegram/webhook", json=update, headers=headers).json() == {"ok": True}
    assert client.post("/telegram/webhook", json=update, headers=headers).json() == {"ok": True}
    assert [u.update_id for u in client.processed] == [42]


def test_webhook_is_off_without_a_token(client, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN")
    headers = {"X-Telegram-Bot-Api-Secret-Token": ""}
    assert (
        client.post("/telegram/webhook", json=_message(1, text="hi"), headers=headers).status_code
        == 403
    )


def test_secret_comes_from_the_token_but_is_not_the_token(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    first = api.webhook_secret()
    assert first == api.webhook_secret()
    assert "abc" not in first and len(first) == 48
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:other")
    assert api.webhook_secret() != first


def test_register_webhook_needs_https(tg):
    assert api.register_webhook("http://localhost:8000") is False
    assert api.register_webhook("https://ruchi-setu-api.onrender.com") is True
    method, params = next(c for c in tg if c[0] == "setWebhook")
    assert params["url"] == "https://ruchi-setu-api.onrender.com/telegram/webhook"
    assert params["secret_token"] == api.webhook_secret()


def test_register_webhook_does_nothing_without_a_token(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert api.register_webhook("https://example.com") is False


# --- one place that picks the chat app ---------------------------------------------------


def test_notify_prefers_telegram_then_whatsapp_then_seller_forward(tg, monkeypatch):
    from app import notify

    whatsapp_sent = []
    monkeypatch.setattr("app.whatsapp.send", lambda out: whatsapp_sent.append(out))
    _link_seller()
    to_seller = OutboundMessage(to=demo_seller_phone(), kind=OutboundKind.text, text="reset link")
    to_buyer = OutboundMessage(to="919876500001", kind=OutboundKind.text, text="label")

    assert notify.deliver(to_seller) == "telegram"
    assert notify.deliver(to_buyer, seller_phone=demo_seller_phone()) == "whatsapp"

    def locked(out):
        raise RuntimeError("Business Account locked")

    monkeypatch.setattr("app.whatsapp.send", locked)
    assert notify.deliver(to_buyer, seller_phone=demo_seller_phone()) == "telegram"
    assert "For your buyer" in _texts(tg)[-1]

    links.unlink(SELLER_CHAT)
    with pytest.raises(RuntimeError):
        notify.deliver(to_buyer, seller_phone=demo_seller_phone())


def test_request_urls_with_the_token_are_not_logged():
    import logging

    import app.main  # noqa: F401 - sets up logging

    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
