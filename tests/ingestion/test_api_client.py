from typing import Any

import pytest
import requests

from love_letter_lib.ingestion import api_client
from love_letter_lib.ingestion.api_client import DadosPBError, SEAD_APIClient


class FakeResponse:
    def __init__(
        self,
        payload: Any,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
        text: str = "",
    ) -> None:
        self.payload = payload
        self.status_code = status_code
        self.headers = headers or {}
        self.text = text

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self) -> Any:
        return self.payload


def test_get_data_translates_collector_params_and_cleans_empty_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        calls.append({"url": url, **kwargs})
        return FakeResponse({"dados": []})

    monkeypatch.setattr(api_client.requests, "get", fake_get)

    result = SEAD_APIClient.get_data(
        "diarias_servidores",
        {
            "ano": 2025,
            "mes": 7,
            "pagina": 2,
            "tamanho_pagina": 50,
            "codigo_orgao": "123",
            "nome_municipio": "",
            "optional": None,
        },
    )

    assert result == {"dados": []}
    assert calls == [
        {
            "url": f"{SEAD_APIClient.BASE_URL}/remuneracao/diarias",
            "params": {
                "ano": 2025,
                "mes": 7,
                "page": 2,
                "per_page": 50,
                "codigoOrgao": "123",
            },
            "headers": {"Accept": "application/json"},
            "timeout": SEAD_APIClient.TIMEOUT,
        }
    ]


def test_interface_methods_use_expected_endpoint_and_query_parameter_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        calls.append((url, kwargs["params"]))
        return FakeResponse({})

    monkeypatch.setattr(api_client.requests, "get", fake_get)

    SEAD_APIClient.listar_diarias(2025, 7, codigo_orgao="45", page=3, per_page=20)
    SEAD_APIClient.listar_divida_ativa(
        2025,
        cnpj_cpf="123",
        page=2,
    )

    assert calls == [
        (
            f"{SEAD_APIClient.BASE_URL}/remuneracao/diarias",
            {
                "ano": 2025,
                "mes": 7,
                "codigoOrgao": "45",
                "page": 3,
                "per_page": 20,
            },
        ),
        (
            f"{SEAD_APIClient.BASE_URL}/receita/divide_ativa",
            {"ano": 2025, "cnpjCpf": "123", "page": 2, "per_page": 100},
        ),
    ]


def test_iterar_fetches_successive_pages_and_yields_records(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    payloads = [
        {"dados": [{"id": 1}, {"id": 2}]},
        {"dados": [{"id": 3}]},
    ]

    def fake_get(_url: str, **kwargs: Any) -> FakeResponse:
        calls.append((_url, kwargs["params"]))
        return FakeResponse(payloads.pop(0))

    monkeypatch.setattr(api_client.requests, "get", fake_get)

    result = list(
        SEAD_APIClient.iterar(
            "/remuneracao/diarias",
            {"ano": 2025, "pagina": 99},
            per_page=2,
        )
    )

    assert result == [{"id": 1}, {"id": 2}, {"id": 3}]
    assert calls == [
        (
            f"{SEAD_APIClient.BASE_URL}/remuneracao/diarias",
            {"ano": 2025, "page": 1, "per_page": 2},
        ),
        (
            f"{SEAD_APIClient.BASE_URL}/remuneracao/diarias",
            {"ano": 2025, "page": 2, "per_page": 2},
        ),
    ]


def test_construir_url_normaliza_parametros_e_resolve_endpoints_especiais() -> None:
    url, params = SEAD_APIClient.construir_url(
        "divida_ativa",
        {
            "ano": 2025,
            "pagina": 2,
            "tamanho_pagina": 50,
            "cnpj_cpf": "123",
            "nome_municipio": "",
        },
    )

    assert url == (
        f"{SEAD_APIClient.BASE_URL}/receita/divide_ativa"
        "?ano=2025&page=2&per_page=50&cnpjCpf=123"
    )
    assert params == {
        "ano": 2025,
        "page": 2,
        "per_page": 50,
        "cnpjCpf": "123",
    }


def test_get_data_retries_rate_limit_and_reports_invalid_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        calls.append((url, kwargs))
        if len(calls) == 1:
            return FakeResponse({}, status_code=429, headers={"Retry-After": "0"})
        return FakeResponse({}, status_code=400, text="bad query")

    monkeypatch.setattr(api_client.requests, "get", fake_get)
    monkeypatch.setattr(api_client.time, "sleep", lambda _: None)

    with pytest.raises(DadosPBError, match="400 Parâmetros inválidos: bad query"):
        SEAD_APIClient.get_data("diarias_servidores")

    assert len(calls) == 2
