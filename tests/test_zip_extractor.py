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
