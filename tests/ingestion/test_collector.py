from src.love_letter_lib.ingestion.collector import CollectorRemuneracao

import logging
import json


logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")




def test_collector():
    results = CollectorRemuneracao()
    results.get_all()