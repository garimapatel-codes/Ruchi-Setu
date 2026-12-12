from app.models import OutboundKind, OutboundMessage
from app.whatsapp import outbound


def test_send_text_posts_to_whatsapp(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, **kwargs):
            captured["client_kwargs"] = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json=None, headers=None):
            captured.update(url=url, json=json, headers=headers)
            return FakeResponse()

    monkeypatch.setattr(outbound.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    msg = OutboundMessage(to="919876543210", kind=OutboundKind.text, text="Hello")
    outbound.send(msg)

    assert captured["url"].endswith("/test-phone-id/messages")
    assert captured["headers"]["Authorization"] == "Bearer test-token"
    assert captured["json"]["to"] == "919876543210"
    assert captured["json"]["type"] == "text"
    assert captured["json"]["text"]["body"] == "Hello"


def test_send_buttons_posts_interactive_message(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json=None, headers=None):
            captured.update(json=json, headers=headers)
            return FakeResponse()

    monkeypatch.setattr(outbound.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    from app.models import Button

    msg = OutboundMessage(
        to="919876543210",
        kind=OutboundKind.buttons,
        text="Approve this order?",
        buttons=[
            Button(id="APPROVE:12", title="Approve"),
            Button(id="REDO:12", title="Redo"),
        ],
    )

    outbound.send(msg)

    assert captured["json"]["type"] == "interactive"
    assert captured["json"]["interactive"]["type"] == "button"

    buttons = captured["json"]["interactive"]["action"]["buttons"]

    assert buttons[0]["reply"]["id"] == "APPROVE:12"
    assert buttons[0]["reply"]["title"] == "Approve"
    assert buttons[1]["reply"]["id"] == "REDO:12"


def test_send_document_uploads_pdf_and_sends_message(monkeypatch, tmp_path):
    calls = []

    class FakeResponse:
        def __init__(self, data=None):
            self.data = data or {}

        def raise_for_status(self):
            pass

        def json(self):
            return self.data

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json=None, headers=None, files=None, data=None):
            calls.append(
                {
                    "url": url,
                    "json": json,
                    "headers": headers,
                    "files": files,
                    "data": data,
                }
            )

            if url.endswith("/media"):
                return FakeResponse({"id": "media-123"})

            return FakeResponse()

    monkeypatch.setattr(outbound.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    pdf_path = tmp_path / "label.pdf"
    pdf_path.write_bytes(b"%PDF-test-content")

    msg = OutboundMessage(
        to="919876543210",
        kind=OutboundKind.document,
        document_path=str(pdf_path),
        caption="Your product label",
    )

    outbound.send(msg)

    assert calls[0]["url"].endswith("/media")
    assert calls[0]["data"]["messaging_product"] == "whatsapp"

    assert calls[1]["url"].endswith("/messages")
    assert calls[1]["json"]["type"] == "document"
    assert calls[1]["json"]["document"]["id"] == "media-123"
    assert calls[1]["json"]["document"]["caption"] == "Your product label"


def test_send_requires_credentials(monkeypatch):
    monkeypatch.delenv("WHATSAPP_TOKEN", raising=False)
    monkeypatch.delenv("WHATSAPP_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("WHATSAPP_PHONE_NUMBER_ID", raising=False)

    import pytest

    msg = OutboundMessage(to="919876543210", kind=OutboundKind.text, text="Hello")
    with pytest.raises(RuntimeError, match="not configured"):
        outbound.send(msg)


def test_send_raises_on_meta_http_failure(monkeypatch):
    import httpx
    import pytest

    class FakeResponse:
        def raise_for_status(self):
            req = httpx.Request("POST", "https://graph.facebook.com/v20.0/id/messages")
            resp = httpx.Response(401, request=req)
            raise httpx.HTTPStatusError("Unauthorized", request=req, response=resp)

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, url, *, json=None, headers=None):
            return FakeResponse()

    monkeypatch.setattr(outbound.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "bad-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    msg = OutboundMessage(to="919876543210", kind=OutboundKind.text, text="Hello")
    with pytest.raises(httpx.HTTPStatusError):
        outbound.send(msg)


def test_send_rejects_too_many_buttons(monkeypatch):
    import pytest

    from app.models import Button

    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    msg = OutboundMessage(
        to="919876543210",
        kind=OutboundKind.buttons,
        text="Pick",
        buttons=[Button(id=f"B:{i}", title=f"Opt {i}") for i in range(4)],
    )
    with pytest.raises(ValueError, match="1 to 3"):
        outbound.send(msg)


def test_send_document_missing_file_raises(monkeypatch, tmp_path):
    import pytest

    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "test-phone-id")

    msg = OutboundMessage(
        to="919876543210",
        kind=OutboundKind.document,
        document_path=str(tmp_path / "missing.pdf"),
    )
    with pytest.raises(FileNotFoundError):
        outbound.send(msg)
