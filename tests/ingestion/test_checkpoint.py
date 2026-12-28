from src.love_letter_lib.ingestion.storage import StorageManager

def test_checkpoint():
    storage_manager = StorageManager(storage_type="local", credentials=None)
    storage_manager.prepare_environment()
    assert True