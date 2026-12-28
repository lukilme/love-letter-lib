from src.love_letter_lib.ingestion.api_client import SEAD_APIClient


from pathlib import Path
from logging import getLogger
import datetime
import requests

logger = getLogger(__name__)
logger.setLevel("DEBUG")

class CheckPointClient:
    @staticmethod
    def save(cls):
        pass

    @staticmethod   
    def iter_endpoints(cls, urls: dict, prefixo: str = ""):
        """
        Percorre recursivamente o API_URLS e devolve (chave, caminho).
        Ex.: ("remuneracao/diarias_servidores", "/remuneracao/diarias")
        """
        for chave, valor in urls.items():
            if isinstance(valor, dict):
                yield from cls.iter_endpoints(valor, prefixo=f"{prefixo}{chave}/")
            else:
                yield f"{prefixo}{chave}", valor

    def build_checkpoint(cls, urls: dict, base_url: str) -> dict:
        endpoints = {}

        for chave, path in cls.iter_endpoints(urls):
            try:
                payload = cls.fetch_first_page(path)
                total, data, page_size = cls.extract_meta(payload)
                status = "ok"
            except Exception as e:
                total, data, page_size = 0, None, 0
                status = f"erro: {type(e).__name__}: {e}"

            endpoints[chave] = {
                "url": path,
                "total_registros": total,
                "data_ultima_atualizacao": data,
                "pagina_referencia": 1,
                "registros_por_pagina": page_size,
                "status": status,
            }
            print(f"[{status}] {chave:55s} total={total:<8} pag={page_size:<4} data={data}")

        return {
            "metadata": {
                "fonte": "Portal da Transparência da Paraíba",
                "base_url": base_url,
                "versao_checkpoint": "1.0",
                "gerado_em": datetime.now().astimezone().isoformat(),
                "descricao": (
                    "Checkpoint de coleta gerado a partir do API_URLS: "
                    "total de registros, data da última atualização, "
                    "página de referência e registros por página."
                ),
                "total_endpoints": len(endpoints),
            },
            "endpoints": endpoints,
        }

    @staticmethod
    def fetch_first_page(cls, path: str, page_size: int = SEAD_APIClient.PAGE_SIZE) -> dict:
        """Consulta a 1ª página do endpoint e devolve o envelope JSON."""
        resp = requests.get(
            f"{SEAD_APIClient.BASE_URL}{path}",
            params={"pagina": 1, "tamanho_pagina": page_size},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def load_metadata(self, path: str) -> dict:
        """
        Load metadata from a checkpoint file.

        Args:
            path (str): The path to the checkpoint file.
        """
        pass