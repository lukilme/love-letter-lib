from src.love_letter_lib.ingestion.storage import StorageManager
from src.love_letter_lib.ingestion.api_client import SEAD_APIClient
from src.love_letter_lib.ingestion.urls import API_URLS

from pathlib import Path
from logging import getLogger
import datetime
import json
import requests

logger = getLogger(__name__)
logger.setLevel("DEBUG")

class CheckPointClient:
    storage_manager = StorageManager()

    @staticmethod
    def save(cls):
        pass

    @staticmethod   
    def iter_endpoints(urls: dict, prefixo: str = ""):
        """
        Percorre recursivamente o API_URLS e devolve (chave, caminho).
        Ex.: ("remuneracao/diarias_servidores", "/remuneracao/diarias")
        """
        for chave, valor in urls.items():
            if isinstance(valor, dict):
                yield from CheckPointClient.iter_endpoints(
                    valor,
                    prefixo=f"{prefixo}{chave}/",
                )
            else:
                yield f"{prefixo}{chave}", valor

    def build_checkpoint(self, urls: dict, base_url: str) -> dict:
        endpoints = {}

        for chave, path in self.iter_endpoints(urls):
            try:
                payload = self.fetch_first_page(path)
                total, data, page_size = self.extract_meta(payload)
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
                "gerado_em": datetime.datetime.now().astimezone().isoformat(),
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
    def fetch_first_page(path: str, page_size: int = SEAD_APIClient.PAGE_SIZE) -> dict:
        """Consulta a 1ª página do endpoint e devolve o envelope JSON."""
        resp = requests.get(
            f"{SEAD_APIClient.BASE_URL}{path}",
            params={"pagina": 1, "tamanho_pagina": page_size},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def _load_checkpoint(self) -> dict:
        """Carrega o checkpoint do storage, se existir."""
        checkpoint_path = self.storage_manager.root / SEAD_APIClient.CHECKPOINT_PATH
        if checkpoint_path.exists():
            with open(checkpoint_path, "r", encoding="utf-8") as f:
                checkpoint = json.load(f)
                logger.debug(f"Checkpoint carregado de: {checkpoint_path.resolve()}")
                logger.debug(json.dumps(checkpoint, indent=2, ensure_ascii=False))
                return checkpoint
        else:
            logger.warning(f"Checkpoint não encontrado: {checkpoint_path}")
            self.build_checkpoint(API_URLS, self.storage_manager.root)
            return {}

    def whereami(self) -> Path:
        """Devolve o caminho do arquivo de checkpoint."""
        return self._load_checkpoint()
    

    def __str__(self) -> str:
        return f"CheckPointClient(storage_manager={self.storage_manager.storage_type})"