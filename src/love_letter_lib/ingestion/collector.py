from src.love_letter_lib.ingestion.urls import FLAT_URLS
from src.love_letter_lib.ingestion.checkpoint import CheckPointClient
import logging
import json
logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")

class ColletorBase():
    pass



class CollectorRemuneracao(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "remuneracao" in valor
    }

    
    def __init__(self):
        pass

    def get_all(self):
            checkpoint = CheckPointClient()
            results = checkpoint.whereami()
            endpoints = results.get("endpoints", {})
            logger.info(json.dumps(endpoints, indent=2))
            for chave, path in self.my_urls.items():
                info = endpoints.get(path[1:])
                logger.info(info)
                if info is None:
                    logger.warning(f"[AUSENTE] {str("/"+chave)} ({path}) não está no checkpoint")
                    continue

                status = info.get("status")
                total = info.get("total_registros", 0)
                logger.info(f"[{status}] {chave} -> total={total} | url={path}")
    def get_by_page():
        pass


    def last_result_page():
        pass