"""Extract ZIP files without overwriting existing data."""

from __future__ import annotations

import os
import shutil
import zipfile
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class ZipExtractor:
    """Extract ZIP members into one directory, flattening archive folders.

    Args:
        extract_dir: Destination directory; defaults to each ZIP's parent.
        keep_ext: Case-insensitive file extension, with or without a leading dot.
            If None, extract every file.
        keep_zip: Keep the original ZIP (default True). If False, remove it only
            after every selected member has been extracted successfully.

    Existing names and duplicate basenames receive numeric suffixes such as
    ``data_1.csv`` and ``data_2.csv``. Files are created exclusively, including
    during parallel batches, so existing files and symlinks are never replaced.
    """

    def __init__(
        self,
        extract_dir: Path | None = None,
        keep_ext: str | None = None,
        keep_zip: bool = True,
    ):
        self.keep_ext = "." + keep_ext.lower().lstrip(".") if keep_ext else None
        if self.keep_ext == ".":
            raise ValueError("keep_ext must name a file extension")
        self.extract_dir = Path(extract_dir) if extract_dir is not None else None
        self.keep_zip = keep_zip
        self.extracted_files: set[Path] = set()

    def decompress(self, zip_paths: str | os.PathLike | Iterable[str | os.PathLike]):
        """Extract one ZIP, or a batch with up to four worker threads.

        A single path returns a set of absolute output paths. An iterable returns
        one set per ZIP, in input order. ``extracted_files`` contains the union
        from the most recent successful call (and is reset before every call).

        On failure, files created for that ZIP are removed and its source ZIP
        is retained. Other ZIPs in a batch may finish before the error is raised;
        call this method per file if you need to handle failures independently.
        Repeated extraction creates new suffixed files, never overwrites.
        """
        self.extracted_files = set()
        if isinstance(zip_paths, (str, os.PathLike)):
            result = self._decompress_python(Path(zip_paths))
            self.extracted_files = result
            return result

        zip_path_list = [Path(path) for path in zip_paths]
        if not zip_path_list:
            return []
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(self._decompress_python, zip_path_list))
        self.extracted_files = set().union(*results)
        return results

    @staticmethod
    def _create_output(destination: Path, filename: str):
        """Reserve a free name atomically; never use an exists-then-write check."""
        original = Path(filename)
        index = 0
        while True:
            name = filename if index == 0 else f"{original.stem}_{index}{original.suffix}"
            target_path = destination / name
            try:
                return target_path, target_path.open("xb")
            except FileExistsError:
                index += 1

    def _decompress_python(self, zip_path: Path) -> set[Path]:
        destination = self.extract_dir if self.extract_dir is not None else zip_path.parent
        destination.mkdir(parents=True, exist_ok=True)
        created: list[Path] = []
        try:
            with zipfile.ZipFile(zip_path, "r") as archive:
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    # Flatten both POSIX and Windows archive paths. No archive
                    # path can escape the chosen destination.
                    filename = member.filename.replace("\\", "/").rsplit("/", 1)[-1]
                    if filename in ("", ".", ".."):
                        raise ValueError(f"Invalid archive filename: {member.filename!r}")
                    if self.keep_ext and Path(filename).suffix.lower() != self.keep_ext:
                        continue
                    with archive.open(member) as source:
                        output_path, target = self._create_output(destination, filename)
                        created.append(output_path)
                        with target:
                            shutil.copyfileobj(source, target)

            if not created:
                suffix = f" with extension '{self.keep_ext}'" if self.keep_ext else ""
                raise ValueError(f"No files extracted from '{zip_path}'{suffix}")
            if not self.keep_zip:
                zip_path.unlink()
        except Exception:
            for output_path in created:
                output_path.unlink(missing_ok=True)
            raise

        return {path.resolve() for path in created}
