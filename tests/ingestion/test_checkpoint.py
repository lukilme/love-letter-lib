import pytest
import requests
import json
import logging
from pathlib import Path

from love_letter_lib.ingestion.checkpoint import CheckPointClient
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
    client = CheckPointClient()
    result = client.whereami()

    assert len(result) == 2

    assert len(result["endpoints"]) == 39

def test_load_checkpoint_returns_empty_dict_when_file_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = CheckPointClient()
    monkeypatch.setattr(client.storage_manager, "root", tmp_path)

    assert client._load_checkpoint() == {}