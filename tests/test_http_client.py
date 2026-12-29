import asyncio
import threading

import httpx
import pytest

from app.clients.http import HttpClient, UpstreamFetchError


@pytest.mark.parametrize("body", [b"<html>maintenance</html>", b'"\x80"'])
def test_invalid_json_is_an_upstream_failure(body: bytes, monkeypatch) -> None:
    async def request(*args, **kwargs):
        return httpx.Response(200, content=body)

    client = HttpClient(timeout_seconds=1.0, user_agent="tests")
    monkeypatch.setattr(client, "_request", request)

    async def run() -> None:
        try:
            with pytest.raises(UpstreamFetchError) as error:
                await client.get_json("https://example.org/books")
            assert error.value.url == "https://example.org/books"
            assert error.value.status_code is None
        finally:
            await client.aclose()

    asyncio.run(run())


def test_large_responses_decode_off_the_event_loop(monkeypatch) -> None:
    loop_thread = threading.get_ident()

    class Response(httpx.Response):
        @property
        def text(self):
            assert threading.get_ident() != loop_thread
            return super().text

        def json(self):
            assert threading.get_ident() != loop_thread
            return super().json()

    body = b" " * 100_000 + b"{}"

    async def request(*args, **kwargs):
        return Response(200, content=body)

    client = HttpClient(timeout_seconds=1.0, user_agent="tests")
    monkeypatch.setattr(client, "_request", request)

    async def run() -> None:
        try:
            assert await client.get_text("https://example.org/books") == body.decode()
            assert await client.get_json("https://example.org/books") == {}
        finally:
            await client.aclose()

    asyncio.run(run())
