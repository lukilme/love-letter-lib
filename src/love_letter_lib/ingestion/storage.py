from abc import ABC, abstractmethod
from logging import getLogger
from pathlib import Path
from typing import List, Optional, Union
from src.love_letter_lib.ingestion.api_client import SEAD_APIClient
import shutil

logger = getLogger(__name__)
logger.setLevel("DEBUG")


class BaseStorageDriver(ABC):
    @abstractmethod
    def save(self, source_path: Union[str, Path], destination_folder: str) -> Path:
        pass

    @abstractmethod
    def get(self, file_identifier: str, destination_path: Union[str, Path]) -> Path:
        pass

    @abstractmethod
    def list_files(self, folder_identifier: str) -> List[str]:
        pass


class LocalDriverManager(BaseStorageDriver):
    """Gerenciador para sistema de arquivos local e Google Drive montado no Colab."""

    def __init__(self, base_path: Union[str, Path]):
        self.base_path = Path(base_path)

    def save(self, source_path: Union[str, Path], destination_folder: str) -> Path:
        src = Path(source_path)
        if not src.exists():
            raise FileNotFoundError(f"Arquivo de origem não encontrado: {src}")

        dest_dir = self.base_path / destination_folder
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_file = dest_dir / src.name

        shutil.copy2(src, dest_file)
        logger.debug(f"Arquivo salvo em: {dest_file.resolve()}")
        return dest_file

    def get(self, file_identifier: str, destination_path: Union[str, Path]) -> Path:
        """
        file_identifier: caminho relativo ao base_path (ex: '01_RAW/doepb/arquivo.pdf')
        """
        src = self.base_path / file_identifier
        if not src.exists():
            raise FileNotFoundError(f"Arquivo não encontrado no storage: {src}")

        dest = Path(destination_path)
        if dest.is_dir():
            dest = dest / src.name
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(src, dest)
        logger.debug(f"Arquivo recuperado para: {dest.resolve()}")
        return dest

    def list_files(self, folder_identifier: str = "") -> List[str]:
        target_dir = self.base_path / folder_identifier
        if not target_dir.exists() or not target_dir.is_dir():
            logger.warning(f"Diretório não encontrado: {target_dir}")
            return []

        return [
            str(p.relative_to(self.base_path))
            for p in target_dir.iterdir()
            if p.is_file()
        ]


class GoogleDriveAPIDriverManager(BaseStorageDriver):
    """Gerenciador para uso futuro via Google Drive API v3."""

    def __init__(self, credentials: Optional[dict] = None):
        self.credentials = credentials
        self.service = self._authenticate()

    def _authenticate(self):
        # TODO: Implementar autenticação via google-auth / google-api-python-client
        raise NotImplementedError("Autenticação via Google Drive API ainda não implementada.")

    def save(self, source_path: Union[str, Path], destination_folder: str) -> Path:
        raise NotImplementedError("Upload via Google Drive API ainda não implementado.")

    def get(self, file_identifier: str, destination_path: Union[str, Path]) -> Path:
        raise NotImplementedError("Download via Google Drive API ainda não implementado.")

    def list_files(self, folder_identifier: str) -> List[str]:
        raise NotImplementedError("Listagem via Google Drive API ainda não implementada.")


class StorageManager:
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
        "06_ARTIFACTS",
    ]

    SEAD_API = SEAD_APIClient()

    def __init__(
        self,
        storage_type: Optional[str] = None,
        base_path: Optional[Union[str, Path]] = None,
        credentials: Optional[dict] = None,
    ):
        self.env = self.whereami()
        self.storage_type = storage_type or self._default_storage_type()
        self.credentials = credentials
        self.root = self._resolve_root()
        self.driver_manager = self._get_driver_manager()

    def whereami(self) -> str:
        try:
            import google.colab  # type: ignore  # noqa: F401
            return "Colab"
        except ImportError:
            return "Local"

    def _default_storage_type(self) -> str:
        return "colab_drive" if self.env == "Colab" else "local"

    def _resolve_root(self) -> Path:
        if self.env == "Colab":
            return Path("/content/drive/MyDrive/SEAD-RESEARCH")
        return Path.cwd() / "SEAD-RESEARCH"

    def _get_driver_manager(self) -> BaseStorageDriver:
        if self.storage_type in ("local", "colab_drive"):
            return LocalDriverManager(self.root)
        elif self.storage_type == "google_drive_api":
            return GoogleDriveAPIDriverManager(self.credentials)
        else:
            raise ValueError(f"Tipo de armazenamento desconhecido: {self.storage_type}")

    def prepare_environment(self) -> Path:
        if self.storage_type == "colab_drive":
            from google.colab import drive  # type: ignore
            drive.mount("/content/drive")

        if self.storage_type in ("local", "colab_drive"):
            try:
                for directory in self.DIRECTORIES:
                    (self.root / directory).mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logger.error(f"Erro ao criar diretórios: {e}")
                raise

        logger.debug(f"Ambiente: {self.env} | Storage: {self.storage_type}")
        logger.debug(f"Estrutura preparada: {self.root.resolve()}")
        return self.root

    def save(self, source_path: Union[str, Path], destination_folder: str):
        return self.driver_manager.save(source_path, destination_folder)

    def get(self, file_identifier: str, destination_path: Union[str, Path]):
        return self.driver_manager.get(file_identifier, destination_path)

    def list_files(self, folder_identifier: str = "") -> List[str]:
        return self.driver_manager.list_files(folder_identifier)


    def append(self, content: str, file_identifier: str):
        """Adiciona conteúdo a um arquivo existente ou cria um novo."""
        target_file = self.root / file_identifier
        target_file.parent.mkdir(parents=True, exist_ok=True)
        with open(target_file, "a", encoding="utf-8") as f:
            f.write(content)
        logger.debug(f"Conteúdo adicionado a: {target_file.resolve()}")