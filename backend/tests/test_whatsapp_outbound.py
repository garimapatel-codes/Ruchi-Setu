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
