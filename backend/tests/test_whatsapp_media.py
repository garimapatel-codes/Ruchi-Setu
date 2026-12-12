from app.whatsapp import media


def test_download_media_success(monkeypatch):
    calls = []

    class FakeResponse:
        def __init__(self, data=None, content=b""):
            self.data = data or {}
            self.content = content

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

        def get(self, url, headers=None):
            calls.append(url)

            if url.endswith("/media-123"):
                return FakeResponse(
                    {"url": "https://example.com/image.jpg"}
                )

            return FakeResponse(content=b"image-data")

    monkeypatch.setattr(media.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")

    result = media.download_media("media-123")

    assert result == b"image-data"
    assert calls[0].endswith("/media-123")
    assert calls[1] == "https://example.com/image.jpg"