import pytest
import requests
import json
import logging
from pathlib import Path

from love_letter_lib.ingestion import checkpoint
from love_letter_lib.ingestion.api_client import SEAD_APIClient
from love_letter_lib.ingestion.checkpoint import CheckPointClient


logger = logging.getLogger(__name__)

def test_iter_endpoints_flattens_nested_url_mapping() -> None:
    urls = {
        "remuneracao": {
            "diarias": "/remuneracao/diarias",
            "servidores": "/remuneracao/servidores",
        },
        "health": {"status": "/health/"},
    }

    result = list(CheckPointClient.iter_endpoints(urls))

    assert result == [
        ("remuneracao/diarias", "/remuneracao/diarias"),
        ("remuneracao/servidores", "/remuneracao/servidores"),
        ("health/status", "/health/"),
    ]


def test_iter_endpoints_supports_prefix() -> None:
    urls = {"diarias": "/remuneracao/diarias"}

    result = list(
        CheckPointClient.iter_endpoints(urls, prefixo="remuneracao/")
    )

    assert result == [("remuneracao/diarias", "/remuneracao/diarias")]


def test_fetch_first_page_uses_api_url_and_pagination_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    response_payload = {"data": [{"id": 1}]}
    calls: list[tuple[tuple, dict]] = []

    class FakeResponse:
        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return response_payload

    def fake_get(*args, **kwargs) -> FakeResponse:
        calls.append((args, kwargs))
        return FakeResponse()

    monkeypatch.setattr(checkpoint.requests, "get", fake_get)

    result = CheckPointClient.fetch_first_page("/remuneracao/diarias", 25)

    assert result == response_payload
    assert calls == [
        (
            (f"{SEAD_APIClient.BASE_URL}/remuneracao/diarias",),
            {"params": {"pagina": 1, "tamanho_pagina": 25}, "timeout": 30},
        )
    ]


def test_fetch_first_page_propagates_http_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    error = requests.HTTPError("resposta inválida")

    class FakeResponse:
        def raise_for_status(self) -> None:
            raise error

    monkeypatch.setattr(checkpoint.requests, "get", lambda *args, **kwargs: FakeResponse())

    with pytest.raises(requests.HTTPError, match="resposta inválida"):
        CheckPointClient.fetch_first_page("/endpoint")



def test_load_checkpoint_returns_saved_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    checkpoint_path = root / SEAD_APIClient.CHECKPOINT_PATH
    payload = {"metadata": {"versao_checkpoint": "1.0"}, "endpoints": {}}
    checkpoint_path.write_text(json.dumps(payload), encoding="utf-8")
    client = CheckPointClient()
    monkeypatch.setattr(client.storage_manager, "root", root)

    assert client._load_checkpoint() == payload


def test_load_checkpoint_returns_empty_dict_when_file_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = CheckPointClient()
    monkeypatch.setattr(client.storage_manager, "root", tmp_path)

    assert client._load_checkpoint() == {}