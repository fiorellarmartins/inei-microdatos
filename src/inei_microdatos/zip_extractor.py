from __future__ import annotations

import os
import platform
import shutil
import zipfile
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


class ZipExtractor:
    """
    Class to decompress zip files.

    Parameters
    ----------
    keep_ext : str | None
        Extensión de archivo a filtrar durante la extracción (por ejemplo:
        ".csv" o "csv"). La comparación es insensible a mayúsculas.
        Si es None, se extraen todos los archivos.

    extract_dir : pathlib.Path | None
        Directorio de destino donde se extraerá el contenido del ZIP.
        Puede ser None al inicializarse y definirse posteriormente.

    keep_zip : bool
        Indica si el archivo ZIP debe conservarse después de la extracción.
        Si es False, el archivo ZIP será eliminado tras descomprimir.
    """

    def __init__(
        self,
        extract_dir: Path | None = None,
        keep_ext: str | None = None,
        keep_zip: bool = True,
    ):
        self.keep_ext = keep_ext.lower() if keep_ext else None
        self.extract_dir_unset = Path(extract_dir) if extract_dir else None
        self.keep_zip = keep_zip

        self.extract_dir: Path
        self.extracted_files: set[Path] = set()
        self.platform = platform.platform().lower()

    def _assert_extract_dir(self, zip_path: Path):
        if self.extract_dir_unset is None:
            self.extract_dir = zip_path.parent
        else:
            self.extract_dir = self.extract_dir_unset

    def decompress(self, zip_paths: str | os.PathLike | Iterable[str | os.PathLike]):
        """
        Decompress one or multiple zip files. This is the only method you need.

        Handles both single file and batch processing scenarios.
        For a single zip file, it performs direct extraction. For multiple files,
        it uses parallel processing with a ProcessPoolExecutor to improve performance.

        Parameters
        ----------
        zip_paths : str | os.PathLike | Iterable[str | os.PathLike]
            Either a single path pointing to a zip file, or an iterable
            collection of paths for batch processing.

        Returns
        -------
        set[Path] | list[set[Path]]
            If a single zip file is provided, returns a set of Path objects
            representing the extracted files. If multiple zip files are provided,
            returns a list of sets, where each set contains the Path objects
            of files extracted from the corresponding zip file.

        Notes
        -----
        - When processing multiple files, a maximum of 4 worker processes are used.
          A failure in any one of them aborts the whole batch; call this method
          per file if you need to isolate failures.
        - The extraction behavior (filtering, target directory, zip retention) is
          controlled by the instance attributes set during initialization.

        Examples
        --------
        Extract a single zip file:

        >>> extractor = ZipExtractor(keep_ext=".csv")
        >>> files = extractor.decompress(Path("data.zip"))
        >>> print(files)
        {PosixPath('/path/to/file1.csv'), PosixPath('/path/to/file2.csv')}

        Extract multiple zip files in parallel:

        >>> zip_files = [Path("data1.zip"), Path("data2.zip"), Path("data3.zip")]
        >>> results = extractor.decompress(zip_files)
        >>> print(len(results))
        3
        """
        if isinstance(zip_paths, (str, os.PathLike)):
            return self._decompress_python(Path(zip_paths))

        zip_path_list = [Path(path) for path in zip_paths]
        if not zip_path_list:
            return []
        with ProcessPoolExecutor(max_workers=4) as pool:
            return list(pool.map(self._decompress_python, zip_path_list))

    def _decompress_python(self, zip_path: Path) -> set[Path]:
        """
        Extract a single zip file into ``extract_dir``, flattening its structure.

        Files that already exist are never overwritten: a numeric suffix is
        appended to the name instead. If ``keep_ext`` is set, only matching
        files are extracted.

        Returns
        -------
        set[Path]
            Absolute paths of the extracted files.
        """
        extracted_files: set[Path] = set()
        self._assert_extract_dir(zip_path)
        self.extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            for zinfo in zip_ref.infolist():
                if zinfo.is_dir():
                    continue

                filename = Path(zinfo.filename).name
                if self.keep_ext and not filename.lower().endswith(self.keep_ext):
                    continue

                target_file_path = self.extract_dir / filename
                exist_index = 1
                while target_file_path.exists():
                    target_file_path = target_file_path.with_name(
                        f"{target_file_path.stem}_{exist_index}{target_file_path.suffix}"
                    )
                    exist_index += 1

                extracted_files.add(target_file_path.resolve())

                with (
                    zip_ref.open(zinfo) as source,
                    open(target_file_path, "wb") as target,
                ):
                    shutil.copyfileobj(source, target)

        if not extracted_files:
            error = f"No files extracted from '{zip_path}'"
            if self.keep_ext:
                error += f" with extension '{self.keep_ext}'"
            raise ValueError(error)

        if not self.keep_zip:
            Path(zip_path).unlink()

        self.extracted_files = extracted_files
        return extracted_files

    # Maybe some other day to save 0.01 seconds

    # def decompress_single(self, zip_path: Path):
    #     if "windows" in self.platform:
    #         return self.decompress_windows(zip_path)
    #     else:
    #         return self.decompress_unix(zip_path)

    # def _decompress_with_cli(self, zip_path: Path, command: list[str]):
    #     result = subprocess.run(command, capture_output=True, text=True)
    #     if result.returncode != 0:
    #         raise Exception(f"command failed: {result.stderr}")
    #     return self.extract_dir

    # def decompress_windows(self, zip_path: Path):
    #     """Uses tar command (Windows 10+/Linux/macOS)"""
    #     command = [
    #         "tar",
    #         "-xf",
    #         str(zip_path),
    #         "-C",
    #         self.extract_dir,
    #     ]
    #     return self._decompress_with_cli(zip_path, command)

    # def decompress_unix(self, zip_path: Path):
    #     """Uses unzip command (Linux/macOS)"""
    #     command = [
    #         "unzip",
    #         "-q",
    #         "-o",
    #         str(zip_path),
    #         "-d",
    #         self.extract_dir,
    #     ]
    #     return self._decompress_with_cli(zip_path, command)
