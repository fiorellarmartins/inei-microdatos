from pathlib import Path
from typing import Literal

from inei_microdatos.zip_extractor import ZipExtractor

Extensions = Literal["spss", "stata", "csv"]

ROOT = Path(__file__).resolve().parent
ZIP_PATHS = ROOT / "mock_data"

files_in_zip = {
    "Enaho01A-2025-400-sample.csv",
    "DefinicionValoresMonetariosBasedeDatos.pdf",
    "Diccionario_2025.pdf",
    "FichaTecnica.pdf",
    "CED-01A-400- 2025.pdf",
}
zip_file = ZIP_PATHS / "1031-Modulo04-mock.zip"


def test_extract_zip(tmpdir):
    """Descarga básica de módulos de ENAHO (stata) sin descomprimir"""
    zip_extractor = ZipExtractor(extract_dir=Path(tmpdir))

    results = zip_extractor.decompress(zip_file)
    assert isinstance(results, set)

    for result in results:
        print(f"- Detected {result}")
        assert result.name in files_in_zip
        files_in_zip.discard(result.name)
    assert len(files_in_zip) == 0


def test_extract_zip_with_ext(tmpdir):
    """Descarga de módulos de ENAHO (stata) con extension filter"""
    zip_extractor = ZipExtractor(extract_dir=Path(tmpdir), keep_ext=".csv")
    results = zip_extractor.decompress(zip_file)

    assert len(results) == 1
    enaho_file = next(iter(results))
    print(enaho_file)
    assert enaho_file.name == "Enaho01A-2025-400-sample.csv"


def test_extract_multiple_zip():
    pass


def _catalog(code="TEST"):
    return [{"value": "Survey", "label": "Survey", "category": "Standalone", "years": {
        "2025": {"Unico": {"docs": [], "modules": [
            {"module_code": code, "module_name": code, "csv_code": code},
        ]}}}}]


def _mock_download(monkeypatch, content):
    from unittest.mock import Mock
    response = Mock()
    response.iter_content.return_value = [content]
    monkeypatch.setattr("inei_microdatos.download.requests.get", Mock(return_value=response))

# TODO: Maybe move to test_download module
def test_download_data_extracts_only_data(tmp_path, monkeypatch):
    from inei_microdatos.download import download_data

    _mock_download(monkeypatch, zip_file.read_bytes())
    dest = tmp_path / "downloads"
    stats = download_data(_catalog(), dest, progress=False)

    assert stats["ok"] == 1
    zip_path = dest / "Survey" / "2025" / "Unico" / "TEST.zip"
    assert zip_path.exists()
    assert [p.name for p in (zip_path.parent / "TEST").iterdir()] == [
        "Enaho01A-2025-400-sample.csv"
    ]


def test_download_data_can_remove_zip(tmp_path, monkeypatch):
    from inei_microdatos.download import download_data

    _mock_download(monkeypatch, zip_file.read_bytes())
    dest = tmp_path / "downloads"
    stats = download_data(_catalog(), dest, progress=False, keep_zip=False)

    assert stats["ok"] == 1
    zip_path = dest / "Survey" / "2025" / "Unico" / "TEST.zip"
    assert not zip_path.exists()
    assert (zip_path.parent / "TEST" / "Enaho01A-2025-400-sample.csv").exists()
