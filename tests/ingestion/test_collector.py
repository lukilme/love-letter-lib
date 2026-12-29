import pytest

from src.love_letter_lib.ingestion.collector import CollectorRemuneracao


class FakeCheckpointClient:
    def __init__(self, checkpoint: dict):
        self.checkpoint = checkpoint

    def whereami(self) -> dict:
        return self.checkpoint


class FakeApiClient:
    def __init__(self) -> None:
        self.calls = []

    def get_data(self, endpoint_key: str, params: dict = None) -> dict:
        self.calls.append((endpoint_key, params))
        return {"endpoint": endpoint_key, "pagina": params["pagina"]}


@pytest.fixture
def fake_api_client() -> FakeApiClient:
    return FakeApiClient()


@pytest.fixture
def fake_checkpoint_client() -> FakeCheckpointClient:
    return FakeCheckpointClient(
        {
            "endpoints": {
                "remuneracao/diarias": {
                    "status": "ok",
                    "total_registros": 250,
                    "registros_por_pagina": 100,
                },
                "remuneracao/servidor": {
                    "status": "erro",
                    "total_registros": 0,
                    "registros_por_pagina": 0,
                },
            }
        }
    )


@pytest.fixture
def collector(
    fake_checkpoint_client: FakeCheckpointClient,
    fake_api_client: FakeApiClient,
) -> CollectorRemuneracao:
    return CollectorRemuneracao(
        checkpoint_client=fake_checkpoint_client,
        api_client=fake_api_client,
    )


def test_my_urls_contains_only_remuneracao_endpoints(
    collector: CollectorRemuneracao,
) -> None:
    assert collector.my_urls == {
        "diarias_servidores": "/remuneracao/diarias",
        "estagiarios": "/remuneracao/estagiarios",
        "orgaos_folha_pagamento": "/remuneracao/orgaos",
        "servidores": "/remuneracao/servidor",
    }


def test_get_all_returns_only_endpoints_present_in_checkpoint(
    collector: CollectorRemuneracao,
) -> None:
    result = collector.get_all()

    assert set(result) == {"diarias_servidores", "servidores"}
    assert result["diarias_servidores"]["total_registros"] == 250
    assert result["servidores"]["status"] == "erro"


def test_get_by_page_calls_api_with_pagination_params(
    collector: CollectorRemuneracao,
    fake_api_client: FakeApiClient,
) -> None:
    result = collector.get_by_page("diarias_servidores", page=3, page_size=50)

    assert result == {"endpoint": "diarias_servidores", "pagina": 3}
    assert fake_api_client.calls == [
        ("diarias_servidores", {"pagina": 3, "tamanho_pagina": 50})
    ]


def test_get_by_page_without_endpoint_collects_all_urls(
    collector: CollectorRemuneracao,
) -> None:
    result = collector.get_by_page(page=2, page_size=25)

    assert set(result) == set(collector.my_urls)
    assert all(item["pagina"] == 2 for item in result.values())


@pytest.mark.parametrize(
    ("page", "page_size", "message"),
    [
        (0, 100, "página"),
        (1, 0, "tamanho da página"),
    ],
)
def test_get_by_page_rejects_invalid_pagination(
    collector: CollectorRemuneracao,
    page: int,
    page_size: int,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        collector.get_by_page("diarias_servidores", page=page, page_size=page_size)


def test_get_by_page_rejects_endpoint_from_another_collector(
    collector: CollectorRemuneracao,
) -> None:
    with pytest.raises(ValueError, match="não pertence a este coletor"):
        collector.get_by_page("divida_ativa")


def test_last_result_page_uses_checkpoint_total_and_page_size(
    collector: CollectorRemuneracao,
) -> None:
    assert collector.last_result_page("diarias_servidores") == 3


def test_last_result_page_accepts_custom_page_size(
    collector: CollectorRemuneracao,
) -> None:
    assert collector.last_result_page("diarias_servidores", page_size=50) == 5


def test_last_result_page_rejects_invalid_custom_page_size(
    collector: CollectorRemuneracao,
) -> None:
    with pytest.raises(ValueError, match="tamanho da página"):
        collector.last_result_page("diarias_servidores", page_size=0)


def test_last_result_page_returns_zero_when_endpoint_has_no_records(
    collector: CollectorRemuneracao,
) -> None:
    assert collector.last_result_page("servidores") == 0


def test_last_result_page_without_endpoint_returns_values_for_all_urls(
    collector: CollectorRemuneracao,
) -> None:
    result = collector.last_result_page()

    assert set(result) == set(collector.my_urls)
    assert result["diarias_servidores"] == 3
    assert result["servidores"] == 0