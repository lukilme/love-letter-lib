import requests
from src.love_letter_lib.ingestion.collector import FLAT_URLS
from urllib3.response import HTTPResponse
import json
from logging import getLogger

logger = getLogger(__name__)
logger.setLevel("DEBUG")
BASE_URL = "https://api.dados.pb.gov.br/api/v1"

def get_data(endpoint_key: str, params: dict = None) -> dict:
    """Busca dados de um endpoint pelo nome (chave do FLAT_URLS)."""
    path = FLAT_URLS[endpoint_key]
    url = f"{BASE_URL}{path}"
    headers = {"accept": "application/json"}
    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()

def test_main():
    params = {"ano": 2025, "mes": 10, "page": 1, "per_page": 100}
    dados = get_data("estagiarios", params=params)
    logger.info(f"Dados recebidos: {str(dados)[:100]}...")