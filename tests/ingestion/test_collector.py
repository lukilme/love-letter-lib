from src.love_letter_lib.ingestion.collector import CollectorRemuneracao

import logging
import json


logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")




def test_main():
    logger.info(json.dumps(CollectorRemuneracao.result, indent=2, ensure_ascii=False))