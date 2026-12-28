import pytest
import requests
import json
import logging
from pathlib import Path

from love_letter_lib.ingestion.checkpoint import CheckPointClient
from love_letter_lib.ingestion.api_client import SEAD_APIClient
checkpoint = CheckPointClient()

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