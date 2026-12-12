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
                return FakeResponse({"url": "https://example.com/image.jpg"})

            return FakeResponse(content=b"image-data")

    monkeypatch.setattr(media.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")

    result = media.download_media("media-123")

    assert result == b"image-data"
    assert calls[0].endswith("/media-123")
    assert calls[1] == "https://example.com/image.jpg"


def test_download_media_rejects_invalid_media_id(monkeypatch):
    import pytest

    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")
    with pytest.raises(ValueError, match="Invalid WhatsApp media ID"):
        media.download_media("../etc/passwd")


def test_download_media_rejects_expired_url(monkeypatch):
    import httpx
    import pytest

    class FakeResponse:
        def __init__(self, data=None, fail=False):
            self.data = data or {}
            self.fail = fail
            self.headers = {}
            self.content = b""

        def raise_for_status(self):
            if self.fail:
                req = httpx.Request("GET", "https://example.com/expired")
                resp = httpx.Response(403, request=req)
                raise httpx.HTTPStatusError("Expired", request=req, response=resp)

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
            if url.endswith("/media-123"):
                return FakeResponse({"url": "https://example.com/expired"})
            return FakeResponse(fail=True)

    monkeypatch.setattr(media.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")

    with pytest.raises(httpx.HTTPStatusError):
        media.download_media("media-123")


def test_download_media_rejects_unsupported_content_type(monkeypatch):
    import pytest

    class FakeResponse:
        def __init__(self, data=None, content=b"", headers=None):
            self.data = data or {}
            self.content = content
            self.headers = headers or {}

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
            if url.endswith("/media-123"):
                return FakeResponse({"url": "https://example.com/file.exe"})
            return FakeResponse(
                content=b"MZ...",
                headers={"content-type": "application/octet-stream"},
            )

    monkeypatch.setattr(media.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")

    with pytest.raises(ValueError, match="Unsupported media content type"):
        media.download_media("media-123")


def test_download_media_rejects_oversized_file(monkeypatch):
    import pytest

    class FakeResponse:
        def __init__(self, data=None, content=b"", headers=None):
            self.data = data or {}
            self.content = content
            self.headers = headers or {}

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
            if url.endswith("/media-123"):
                return FakeResponse({"url": "https://example.com/huge.jpg"})
            return FakeResponse(
                content=b"x" * (media.MAX_MEDIA_BYTES + 1),
                headers={"content-type": "image/jpeg"},
            )

    monkeypatch.setattr(media.httpx, "Client", FakeClient)
    monkeypatch.setenv("WHATSAPP_TOKEN", "test-token")

    with pytest.raises(ValueError, match="exceeds 8 MB"):
        media.download_media("media-123")
