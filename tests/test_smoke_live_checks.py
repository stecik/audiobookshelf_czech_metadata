import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from scripts.smoke_live_checks import SEARCH_CHECKS, CheckResult, render_report, run_search_check, run_with_retries


@pytest.mark.parametrize(("source", "status"), [("kanopa", 403), ("onehotbook", 429)])
def test_source_error_preserves_status_without_changing_json(
    monkeypatch: pytest.MonkeyPatch, source: str, status: int
) -> None:
    async def reject(self: httpx.AsyncHTTPTransport, request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, request=request)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", reject)
    app = create_app()
    with TestClient(app) as client:
        response = client.get(f"/{source}/search", params={"query": "1984"})

    assert response.status_code == 502
    assert response.headers["X-Upstream-Status"] == str(status)
    assert response.json() == {"error": "upstream source unavailable"}


def check_responses(path: str, *responses: httpx.Response, hosted: bool = True) -> CheckResult:
    check = next(check for check in SEARCH_CHECKS if check.path == path)
    pending = iter(responses)

    async def run() -> CheckResult:
        transport = httpx.MockTransport(lambda request: next(pending))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await run_with_retries(
                lambda: run_search_check(client, check, warn_on_runner_blocks=hosted),
                retry_attempts=3,
                retry_wait_seconds=0,
            )

    return asyncio.run(run())


@pytest.mark.parametrize(("source", "status"), [("kanopa", "403"), ("onehotbook", "429")])
def test_runner_block_warns_without_retry(source: str, status: str) -> None:
    blocked = httpx.Response(502, headers={"X-Upstream-Status": status})
    result = check_responses(f"/{source}/search", blocked)
    assert result.attempts == 1
    assert not result.blocking_failure
    report = render_report(base_url="http://test", results=[result])
    assert f"WARN {source} search" in report
    assert f"upstream HTTP {status}" in report


@pytest.mark.parametrize(
    ("path", "response", "hosted"),
    [
        ("/kanopa/search", httpx.Response(502, headers={"X-Upstream-Status": "403"}), False),
        ("/o2knihovna/search", httpx.Response(502, headers={"X-Upstream-Status": "403"}), True),
        ("/onehotbook/search", httpx.Response(502, headers={"X-Upstream-Status": "500"}), True),
        ("/kanopa/search", httpx.Response(502), True),
        ("/onehotbook/search", httpx.Response(200, json={"matches": []}), True),
        ("/kanopa/search", httpx.Response(200, json={"matches": [{"title": "Other"}]}), True),
    ],
)
def test_unexpected_failures_stay_blocking(path: str, response: httpx.Response, hosted: bool) -> None:
    result = check_responses(path, response, response, response, hosted=hosted)
    assert result.attempts == 3
    assert result.blocking_failure


def test_later_rate_limit_does_not_hide_empty_results() -> None:
    result = check_responses(
        "/onehotbook/search",
        httpx.Response(200, json={"matches": []}),
        httpx.Response(502, headers={"X-Upstream-Status": "429"}),
    )
    assert result.blocking_failure
    assert "zero matches" in result.message
