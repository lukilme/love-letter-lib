from src.love_letter_lib.ingestion.collector import FLAT_URLS
import requests
from pathlib import Path

class SEAD_APIClient:
    BASE_URL = "https://api.dados.pb.gov.br/api/v1"
    CHECKPOINT_PATH = Path("checkpoint.json")
    PAGE_SIZE = 10
    
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key

    def get_data(self, endpoint: str):
        # Placeholder for actual API call logic
        pass

    @classmethod
    def get_data(cls, endpoint_key: str, params: dict = None) -> dict:
        """Busca dados de um endpoint pelo nome (chave do FLAT_URLS)."""
        try:

            path = FLAT_URLS[endpoint_key]
            url = f"{cls.base_url}{path}"
            headers = {"accept": "application/json"}
            response = requests.get(url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()

        except KeyError:
            raise ValueError(f"Endpoint '{endpoint_key}' não encontrado em FLAT_URLS.")
        except requests.RequestException as e:
            raise RuntimeError(f"Erro ao acessar o endpoint '{endpoint_key}': {e}")
        except Exception as e:
            raise RuntimeError(f"Erro inesperado ao acessar o endpoint '{endpoint_key}': {e}")