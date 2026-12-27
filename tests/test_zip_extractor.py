from pathlib import Path
import zipfile

import pytest

from inei_microdatos import ZipExtractor, catalog_age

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

    assert {result.name for result in results} == files_in_zip
    assert all(result.is_absolute() and result.is_file() for result in results)


def test_extract_zip_with_ext(tmpdir):
    """Descarga de módulos de ENAHO (stata) con extension filter"""
    zip_extractor = ZipExtractor(extract_dir=Path(tmpdir), keep_ext=".csv")
    results = zip_extractor.decompress(zip_file)

    assert len(results) == 1
    enaho_file = next(iter(results))
    assert enaho_file.name == "Enaho01A-2025-400-sample.csv"


def make_zip(path, members):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in members:
            archive.writestr(name, content)
    return path


@pytest.mark.parametrize("extension", [None, "csv", ".CSV"])
def test_existing_and_duplicate_names_are_preserved(tmp_path, extension):
    archive = make_zip(tmp_path / "input.zip", [
        ("folder/data.csv", "first"), ("another/data.csv", "second"),
    ])
    (tmp_path / "data.csv").write_text("existing")
    extractor = ZipExtractor(keep_ext=extension)
    outputs = extractor.decompress(archive)
    assert {path.name: path.read_text() for path in outputs} == {
        "data_1.csv": "first", "data_2.csv": "second",
    }
    assert (tmp_path / "data.csv").read_text() == "existing"
    assert archive.exists()


def test_extension_is_a_suffix_not_arbitrary_text(tmp_path):
    archive = make_zip(tmp_path / "input.zip", [
        ("data.CSV", "yes"), ("notcsv", "no"), ("data.csv.bak", "no"),
    ])
    outputs = ZipExtractor(keep_ext="csv").decompress(archive)
    assert {path.name for path in outputs} == {"data.CSV"}


def test_extract_multiple_zip_without_losing_colliding_files(tmp_path):
    archives = [make_zip(tmp_path / f"{i}.zip", [("nested/data.csv", str(i))])
                for i in range(16)]
    extractor = ZipExtractor(extract_dir=tmp_path / "out")
    results = extractor.decompress(iter(archives))
    assert len(results) == len(archives)
    assert [next(iter(result)).read_text() for result in results] == [str(i) for i in range(16)]
    assert len(extractor.extracted_files) == 16
    assert len(list((tmp_path / "out").iterdir())) == 16
    assert all(path.exists() for path in archives)


def test_repeated_calls_reset_results_and_default_directory(tmp_path):
    first_dir, second_dir = tmp_path / "first", tmp_path / "second"
    first_dir.mkdir()
    second_dir.mkdir()
    first = make_zip(first_dir / "one.zip", [("data.csv", "one")])
    second = make_zip(second_dir / "two.zip", [("data.csv", "two")])
    extractor = ZipExtractor()
    assert extractor.decompress(first) == {first_dir / "data.csv"}
    assert extractor.decompress(second) == {second_dir / "data.csv"}
    assert extractor.extracted_files == {second_dir / "data.csv"}
    assert extractor.decompress([]) == []
    assert extractor.extracted_files == set()


def test_missing_extension_retains_zip(tmp_path):
    archive = make_zip(tmp_path / "input.zip", [("readme.pdf", "notes")])
    with pytest.raises(ValueError, match="No files extracted"):
        ZipExtractor(keep_ext="csv", keep_zip=False).decompress(archive)
    assert archive.exists()
    assert list(tmp_path.iterdir()) == [archive]


def test_corrupt_member_rolls_back_outputs_and_retains_source(tmp_path):
    archive = make_zip(tmp_path / "input.zip", [
        ("first.csv", "valid"), ("second.csv", "corrupt-this-content"),
    ])
    archive.write_bytes(archive.read_bytes().replace(b"corrupt-this-content", b"CORRUPT-this-content"))
    (tmp_path / "first.csv").write_text("existing")
    extractor = ZipExtractor(keep_zip=False)
    with pytest.raises(zipfile.BadZipFile):
        extractor.decompress(archive)
    assert archive.exists()
    assert (tmp_path / "first.csv").read_text() == "existing"
    assert {path.name for path in tmp_path.iterdir()} == {"input.zip", "first.csv"}
    assert extractor.extracted_files == set()


def test_archive_paths_cannot_escape_destination(tmp_path):
    archive = make_zip(tmp_path / "input.zip", [
        ("../../outside.csv", "posix"), (r"..\..\windows.csv", "windows"),
        ("/absolute.csv", "absolute"),
    ])
    destination = tmp_path / "out"
    outputs = ZipExtractor(extract_dir=destination).decompress(archive)
    assert {path.parent for path in outputs} == {destination}
    assert {path.name for path in outputs} == {"outside.csv", "windows.csv", "absolute.csv"}


def test_destination_symlink_is_not_followed(tmp_path):
    archive = make_zip(tmp_path / "input.zip", [("data.csv", "new")])
    external = tmp_path / "original.csv"
    external.write_text("original")
    try:
        (tmp_path / "data.csv").symlink_to(external)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available on this system")
    outputs = ZipExtractor().decompress(archive)
    assert outputs == {tmp_path / "data_1.csv"}
    assert external.read_text() == "original"
    assert (tmp_path / "data.csv").is_symlink()


def test_existing_catalog_age_public_import_is_preserved():
    assert callable(catalog_age)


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
    stats = download_data(_catalog(), dest, progress=False, keep_zip=True)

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


@pytest.mark.parametrize("cached", [False, True])
def test_download_data_separates_extraction_errors_from_download_counts(tmp_path, monkeypatch, cached):
    from inei_microdatos import download_data

    archive = make_zip(tmp_path / "source.zip", [("readme.pdf", "no data")])
    _mock_download(monkeypatch, archive.read_bytes())
    dest = tmp_path / "downloads"
    if cached:
        target = dest / "Survey" / "2025" / "Unico" / "TEST.zip"
        target.parent.mkdir(parents=True)
        target.write_bytes(archive.read_bytes())
    stats = download_data(_catalog(), dest, progress=False, keep_zip=False)
    assert stats == {"ok": 0 if cached else 1, "skipped": 1 if cached else 0,
                     "failed": 0, "bad_zip": 0, "extracted": 0, "extraction_failed": 1}
    assert (dest / "Survey" / "2025" / "Unico" / "TEST.zip").exists()


def test_download_data_continues_after_corrupt_deflate_stream(tmp_path):
    from inei_microdatos import download_data

    catalog = _catalog("BAD")
    period = catalog[0]["years"]["2025"]["Unico"]
    period["modules"].extend(_catalog("GOOD")[0]["years"]["2025"]["Unico"]["modules"])
    folder = tmp_path / "Survey" / "2025" / "Unico"
    folder.mkdir(parents=True)
    bad = folder / "BAD.zip"
    with zipfile.ZipFile(bad, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("bad.csv", "broken")
    # Set the reserved DEFLATE block type, leaving the ZIP directory intact.
    with bad.open("r+b") as stream:
        stream.seek(30 + len("bad.csv"))  # local file header and filename
        stream.write(b"\x07")
    good = make_zip(folder / "GOOD.zip", [("good.csv", "valid")])

    stats = download_data(catalog, tmp_path, progress=False, keep_zip=False)

    assert stats["skipped"] == 2
    assert stats["extraction_failed"] == stats["extracted"] == 1
    assert bad.exists()
    assert not (folder / "BAD" / "bad.csv").exists()
    assert not good.exists()
    assert (folder / "GOOD" / "good.csv").read_text() == "valid"


def test_download_data_uses_actual_fallback_extension(tmp_path, monkeypatch):
    from inei_microdatos import download_data

    archive = make_zip(tmp_path / "source.zip", [("data.DTA", "stata"), ("readme.pdf", "docs")])
    _mock_download(monkeypatch, archive.read_bytes())
    stats = download_data(_catalog(), tmp_path / "downloads", fmt="CSV", progress=False)
    assert stats["extracted"] == 1
    assert stats["extraction_failed"] == 0
    assert [p.name for p in (tmp_path / "downloads/Survey/2025/Unico/TEST").iterdir()] == ["data.DTA"]


def test_download_data_dry_run_does_not_create_files(tmp_path, monkeypatch):
    from inei_microdatos import download_data

    dest = tmp_path / "downloads"
    stats = download_data(_catalog(), dest, progress=False, dry_run=True)
    assert stats == {"files": 1, "would_skip": 0}
    assert not dest.exists()
