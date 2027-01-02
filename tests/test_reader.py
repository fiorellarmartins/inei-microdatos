"""Read extracted module tables using the same rules as ZIP members."""

import zipfile

import pandas as pd
import pytest

from inei_microdatos import list_tables, read_module


@pytest.mark.parametrize(
    "suffix,fmt", [(".CSV", "csv"), (".dta", "stata"), (".sav", "spss")]
)
def test_read_extracted_table(tmp_path, suffix, fmt):
    path = tmp_path / f"RECH0_2024{suffix}"
    frame = pd.DataFrame({"weight": [1.25, 2.5]})
    if fmt == "csv":
        frame.to_csv(path, index=False, encoding="utf-8-sig")
    elif fmt == "stata":
        frame.to_stata(path, write_index=False)
    else:
        pytest.importorskip("pyreadstat").write_sav(frame, str(path))

    tables = read_module(path, tables=["rech"])
    assert list(tables) == ["RECH0"]
    assert tables["RECH0"]["weight"].tolist() == [1.25, 2.5]
    assert read_module(path, tables=["other"]) == {}
    assert list_tables(path) == [
        {
            "name": "RECH0",
            "format": fmt,
            "size_bytes": path.stat().st_size,
            "full_path": path.name,
        }
    ]


def test_bare_filename_is_not_a_download_code(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "inei_microdatos.reader._download_to_temp", lambda *_: pytest.fail("download")
    )
    (tmp_path / "survey.csv").write_bytes("city\nHuánuco\n".encode("latin-1"))
    assert read_module("survey.csv")["survey"]["city"].tolist() == ["Huánuco"]
    with pytest.raises(FileNotFoundError):
        read_module("missing.csv")


def test_explicit_format_overrides_suffix(tmp_path):
    path = tmp_path / "households.dta"
    path.write_bytes(b"size\n3\n")
    assert read_module(path, fmt="csv")["households"]["size"].tolist() == [3]


def test_download_code_still_reads_archive(tmp_path, monkeypatch):
    archive = tmp_path / "968-Modulo1629.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("data/RECH0_2024.csv", "age\n27\n")
    monkeypatch.setattr("inei_microdatos.reader._download_to_temp", lambda *_: str(archive))
    assert read_module("968-Modulo1629")["RECH0"]["age"].tolist() == [27]
