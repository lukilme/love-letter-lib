from src.love_letter_lib.ingestion.urls import FLAT_URLS



class CollectorRemuneracao:

    def collect(cls):
        checkpoint_client = CheckPointClient()
        checkpoint = checkpoint_client.build_checkpoint(cls, API_URLS, BASE_URL)
        return checkpoint