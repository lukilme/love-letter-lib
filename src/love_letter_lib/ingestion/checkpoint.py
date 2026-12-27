from pathlib import Path
from logging import getLogger

logger = getLogger(__name__)
logger.setLevel("DEBUG")


class CheckPointClient:
    def __init__(self):
        self.prepare_environment()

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

        for directory in DIRECTORIES:
            (ROOT / directory).mkdir(parents=True, exist_ok=True)

        logger.debug(f"Ambiente: {'Colab' if IN_COLAB else 'Local'}")
        logger.debug("Estrutura preparada:", ROOT.resolve())



    def load_metadata(self, path: str) -> dict:
        """
        Load metadata from a checkpoint file.

        Args:
            path (str): The path to the checkpoint file.
        """
        pass