from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import AudiobookshelfMatch, SearchResponse, SourceBook
from app.routers.search import get_provider_service, provider_service_dependencies
from app.services.normalizers.audiobookshelf import AudiobookshelfNormalizer


EXPECTED_MATCH = {
    "title": "1984",
    "author": "George Orwell",
    "narrator": "David Novotný",
    "matchConfidence": 0.87,
}


class StubProviderService:
    async def search(self, *, query: str, author: str | None = None) -> SearchResponse:
        return SearchResponse(
            matches=[
                AudiobookshelfMatch(
                    title="1984",
                    author="George Orwell",
                    narrator="David Novotný",
                    matchConfidence=0.87,
                )
            ]
        )


def test_health_endpoint_returns_ok() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[get_provider_service] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/search", params={"query": "1984", "author": "George Orwell"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_search_endpoint_serializes_series_with_abs_field_names() -> None:
    class SeriesProviderService:
        async def search(self, *, query: str, author: str | None = None) -> SearchResponse:
            book = SourceBook(
                source="audiolibrix",
                title="Šikmý kostel",
                detail_url="https://www.audiolibrix.com/cs/Directory/Book/1/example",
                series_name="Šikmý kostel",
                series_sequence="1",
            )
            return SearchResponse(matches=[AudiobookshelfNormalizer().normalize(book)])

    app = create_app()
    app.dependency_overrides[provider_service_dependencies["audiolibrix"]] = lambda: SeriesProviderService()

    with TestClient(app) as client:
        response = client.get("/audiolibrix/search", params={"query": "Šikmý kostel"})

    assert response.status_code == 200
    assert response.json() == {
        "matches": [{"title": "Šikmý kostel", "series": [{"series": "Šikmý kostel", "sequence": "1"}]}]
    }


def test_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["audioteka"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/audioteka/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_alza_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["alza"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/alza/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_databazeknih_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["databazeknih"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/databazeknih/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_kanopa_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["kanopa"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/kanopa/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_knihydobrovsky_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["knihydobrovsky"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/knihydobrovsky/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_luxor_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["luxor"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/luxor/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_megaknihy_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["megaknihy"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/megaknihy/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_naposlech_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["naposlech"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/naposlech/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_palmknihy_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["palmknihy"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/palmknihy/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_o2knihovna_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["o2knihovna"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/o2knihovna/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_radioteka_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["radioteka"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/radioteka/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_rozhlas_source_specific_search_endpoint_returns_matches_with_dependency_override() -> None:
    app = create_app()
    app.dependency_overrides[provider_service_dependencies["rozhlas"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/rozhlas/search", params={"query": "Skořápka"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}


def test_source_specific_health_endpoint_returns_ok() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/onehotbook/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_endpoint_requires_authorization_when_token_is_configured(monkeypatch) -> None:
    monkeypatch.setenv("AUDIOBOOKSHELF_AUTH_TOKEN", "shared-secret")

    app = create_app()
    app.dependency_overrides[get_provider_service] = lambda: StubProviderService()

    with TestClient(app) as client:
        unauthorized = client.get("/search", params={"query": "1984"})
        authorized = client.get(
            "/search",
            params={"query": "1984"},
            headers={"Authorization": "shared-secret"},
        )

    assert unauthorized.status_code == 401
    assert unauthorized.json() == {"error": "unauthorized"}
    assert authorized.status_code == 200


def test_disabled_source_endpoint_remains_available_for_direct_search(monkeypatch) -> None:
    monkeypatch.setenv("ENABLE_ONEHOTBOOK", "false")

    app = create_app()
    app.dependency_overrides[provider_service_dependencies["onehotbook"]] = lambda: StubProviderService()

    with TestClient(app) as client:
        response = client.get("/onehotbook/search", params={"query": "1984"})

    assert response.status_code == 200
    assert response.json() == {"matches": [EXPECTED_MATCH]}
