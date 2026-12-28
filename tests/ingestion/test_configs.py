from src.love_letter_lib.ingestion.checkpoint import CheckPointClient

def test_checkpoint():
    cp_client = CheckPointClient()
    cp_client.prepare_environment()
    assert True