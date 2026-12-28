from pathlib import Path

import pytest

from love_letter_lib.ingestion.storage import LocalDriverManager, StorageManager


@pytest.fixture
def storage_root(tmp_path: Path) -> Path:
	return tmp_path / "storage"


@pytest.fixture
def local_driver(storage_root: Path) -> LocalDriverManager:
	return LocalDriverManager(storage_root)


def test_save_copies_file_and_creates_destination_folder(
	local_driver: LocalDriverManager,
	tmp_path: Path,
	storage_root: Path,
) -> None:
	source = tmp_path / "documento.txt"
	source.write_text("conteúdo de teste", encoding="utf-8")

	saved_path = local_driver.save(source, "01_RAW/doepb")

	assert saved_path == storage_root / "01_RAW/doepb/documento.txt"
	assert saved_path.read_text(encoding="utf-8") == "conteúdo de teste"


def test_save_raises_when_source_does_not_exist(
	local_driver: LocalDriverManager,
	tmp_path: Path,
) -> None:
	missing_source = tmp_path / "inexistente.txt"

	with pytest.raises(FileNotFoundError, match="Arquivo de origem não encontrado"):
		local_driver.save(missing_source, "01_RAW")


def test_get_copies_file_into_existing_destination_directory(
	local_driver: LocalDriverManager,
	storage_root: Path,
	tmp_path: Path,
) -> None:
	stored_file = storage_root / "01_RAW" / "documento.txt"
	stored_file.parent.mkdir(parents=True)
	stored_file.write_text("conteúdo armazenado", encoding="utf-8")
	destination = tmp_path / "downloads"
	destination.mkdir()

	retrieved_path = local_driver.get("01_RAW/documento.txt", destination)

	assert retrieved_path == destination / "documento.txt"
	assert retrieved_path.read_text(encoding="utf-8") == "conteúdo armazenado"


def test_get_creates_parent_for_destination_file_path(
	local_driver: LocalDriverManager,
	storage_root: Path,
	tmp_path: Path,
) -> None:
	stored_file = storage_root / "documento.txt"
	storage_root.mkdir(parents=True)
	stored_file.write_text("conteúdo", encoding="utf-8")
	destination = tmp_path / "nested" / "cópia.txt"

	retrieved_path = local_driver.get("documento.txt", destination)

	assert retrieved_path == destination
	assert retrieved_path.read_text(encoding="utf-8") == "conteúdo"


def test_get_raises_when_file_does_not_exist(
	local_driver: LocalDriverManager,
) -> None:
	with pytest.raises(FileNotFoundError, match="Arquivo não encontrado no storage"):
		local_driver.get("ausente.txt", "destino.txt")


def test_list_files_returns_paths_relative_to_storage_root(
	local_driver: LocalDriverManager,
	storage_root: Path,
) -> None:
	folder = storage_root / "01_RAW"
	folder.mkdir(parents=True)
	(folder / "a.txt").write_text("A", encoding="utf-8")
	(folder / "b.txt").write_text("B", encoding="utf-8")
	(folder / "subpasta").mkdir()
	(folder / "subpasta" / "ignorado.txt").write_text("C", encoding="utf-8")

	listed_files = local_driver.list_files("01_RAW")

	assert set(listed_files) == {"01_RAW/a.txt", "01_RAW/b.txt"}


@pytest.mark.parametrize("folder_identifier", ["ausente", "arquivo.txt"])
def test_list_files_returns_empty_for_missing_or_non_directory_path(
	local_driver: LocalDriverManager,
	storage_root: Path,
	folder_identifier: str,
) -> None:
	storage_root.mkdir(parents=True)
	(storage_root / "arquivo.txt").write_text("conteúdo", encoding="utf-8")

	assert local_driver.list_files(folder_identifier) == []


def test_storage_manager_prepares_expected_directory_structure(
	tmp_path: Path,
) -> None:
	root = tmp_path / "SEAD-RESEARCH"
	manager = StorageManager(storage_type="local", base_path=root)

	prepared_root = manager.prepare_environment()

	assert prepared_root == root
	assert all((root / directory).is_dir() for directory in manager.DIRECTORIES)


def test_storage_manager_append_creates_file_and_parent_directories(
	tmp_path: Path,
) -> None:
	root = tmp_path / "SEAD-RESEARCH"
	manager = StorageManager(storage_type="local", base_path=root)

	manager.append("primeira linha\n", "01_RAW/doepb/log.txt")

	assert (root / "01_RAW/doepb/log.txt").read_text(encoding="utf-8") == "primeira linha\n"


def test_storage_manager_append_adds_content_to_existing_file(
	tmp_path: Path,
) -> None:
	root = tmp_path / "SEAD-RESEARCH"
	manager = StorageManager(storage_type="local", base_path=root)
	file_path = root / "05_EXPERIMENTS/log.txt"
	file_path.parent.mkdir(parents=True)
	file_path.write_text("conteúdo existente\n", encoding="utf-8")

	manager.append("conteúdo novo: ação concluída\n", "05_EXPERIMENTS/log.txt")

	assert file_path.read_text(encoding="utf-8") == (
		"conteúdo existente\nconteúdo novo: ação concluída\n"
	)


def test_storage_manager_uses_local_driver_for_local_and_colab_storage(
	tmp_path: Path,
) -> None:
	local_manager = StorageManager(storage_type="local", base_path=tmp_path / "local")
	colab_manager = StorageManager(
		storage_type="colab_drive",
		base_path=tmp_path / "colab",
	)

	assert isinstance(local_manager.driver_manager, LocalDriverManager)
	assert isinstance(colab_manager.driver_manager, LocalDriverManager)


def test_storage_manager_rejects_unknown_storage_type() -> None:
	with pytest.raises(ValueError, match="Tipo de armazenamento desconhecido"):
		StorageManager(storage_type="unknown", base_path="/tmp/storage")


def test_google_drive_api_driver_reports_unimplemented_authentication() -> None:
	with pytest.raises(NotImplementedError, match="ainda não implementada"):
		StorageManager(storage_type="google_drive_api", credentials={})
