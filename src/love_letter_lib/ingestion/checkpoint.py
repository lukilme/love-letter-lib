from pathlib import Path
from logging import getLogger

logger = getLogger(__name__)
logger.setLevel("DEBUG")


class CheckPointClient:
    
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

    def build_checkpoint(self, cls, urls: dict, base_url: str) -> dict:
        endpoints = {}

        for chave, path in cls.iter_endpoints(urls):
            try:
                payload = fetch_first_page(path)
                total, data, page_size = extract_meta(payload)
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

    @classmethod
    def whereami(cls) -> str:
        try:
            from google.colab import drive # type: ignore
            return "Colab"
        except ImportError:
            return "Local"
        
    @classmethod
    def prepare_environment(cls):
        IN_COLAB = cls.whereami() == "Colab"

        if IN_COLAB:
            drive.mount('/content/drive') # type: ignore
            ROOT = Path("/content/drive/MyDrive/SEAD-RESEARCH")
        else:
            ROOT = Path.cwd() / "SEAD-RESEARCH"

        DIRECTORIES = [
            "00_METADATA/manifests",
            "00_METADATA/schemas",
            "00_METADATA/lineage",
            "01_RAW/transparencia",
            "01_RAW/duckdb",
            "01_RAW/doepb",
            "02_BRONZE",
            "03_SILVER",
            "04_GOLD",
            "05_EXPERIMENTS",
            "06_ARTIFACTS"
        ]
        try:
            for directory in DIRECTORIES:
                (ROOT / directory).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.error(f"Erro ao criar diretórios: {e}")

        logger.debug(f"Ambiente: {'Colab' if IN_COLAB else 'Local'}")
        logger.debug(f"Estrutura preparada: {ROOT.resolve()}")



    def load_metadata(self, path: str) -> dict:
        """
        Load metadata from a checkpoint file.

        Args:
            path (str): The path to the checkpoint file.
        """
        pass