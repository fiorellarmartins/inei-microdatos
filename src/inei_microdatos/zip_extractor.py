from __future__ import annotations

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
    extension_filter : str | None
        Extensión de archivo a filtrar durante la extracción.
        Si se especifica, solo se descomprimirán archivos que coincidan
        con dicha extensión (por ejemplo: "csv", "dta").
        Si es None, se extraen todos los archivos.

    extract_dir : pathlib.Path | NOne
        Directorio de destino donde se extraerá el contenido del ZIP.
        Puede ser None al inicializarse y definirse posteriormente.

    keep_zip : bool
        Indica si el archivo ZIP debe conservarse después de la extracción.
        Si es False, el archivo ZIP será eliminado tras descomprimir.

    logger : Optional[logging.Logger | bool]
        Logger instance or boolean to enable/disable logging
    """

    def __init__(
        self,
        extract_dir: Path | None = None,
        keep_ext: str | None = None,
        keep_zip: bool = True,
    ):
        self.keep_ext = keep_ext
        self.extract_dir_unset = extract_dir
        self.keep_zip = keep_zip

        self.extract_dir: Path
        self.extracted_files: set[Path] = set()
        self.platform = platform.platform().lower()

    def _assert_extract_dir(self, zip_path: Path):
        if not self.extract_dir_unset:
            self.extract_dir = zip_path.parent
        else:
            self.extract_dir = self.extract_dir_unset

    # TODO: Manejar caso en q se pasa un string y no un Path
    def decompress(self, zip_paths: Path | Iterable[Path]):
        """
        Decompress one or multiple zip files. This is the only method you need.

        Handles both single file and batch processing scenarios.
        For a single zip file, it performs direct extraction. For multiple files,
        it uses parallel processing with a ProcessPoolExecutor to improve performance.

        Parameters
        ----------
        zip_paths : Path | Iterable[Path]
            Either a single Path object pointing to a zip file, or an iterable
            collection of Path objects for batch processing.

        Returns
        -------
        set[Path] | list[set[Path]]
            If a single zip file is provided, returns a set of Path objects
            representing the extracted files. If multiple zip files are provided,
            returns a list of sets, where each set contains the Path objects
            of files extracted from the corresponding zip file.

        Notes
        -----
        - When processing multiple files, a maximum of 3 worker processes are used.
        - The extraction behavior (filtering, target directory, zip retention) is
        controlled by the instance attributes set during initialization.

        Examples
        --------
        Extract a single zip file:

        >>> extractor = ZipExtractor(extension_filter="csv")
        >>> files = extractor.decompress(Path("data.zip"))
        >>> print(files)
        {PosixPath('/path/to/file1.csv'), PosixPath('/path/to/file2.csv')}

        Extract multiple zip files in parallel:

        >>> zip_files = [Path("data1.zip"), Path("data2.zip"), Path("data3.zip")]
        >>> results = extractor.decompress(zip_files)
        >>> print(len(results))
        3
        """
        if not isinstance(zip_paths, Iterable):
            zip_path = zip_paths
            return self._decompress_python(zip_path)
        elif isinstance(zip_paths, Iterable):
            zip_path_list = zip_paths
            with ProcessPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(self._decompress_python, zip_path_list))
                return results

    def _decompress_python(self, zip_path: Path) -> set[Path]:
        """
        Extract a single file from a zip file and optionally flatten the extracted directory.

        Parameters
        ----------
        archivo : Archivo
            The file to extract.
        zip_path : Path
            The path to the zip file.

        Returns
        -------
        set of Path
            A set of the paths of the extracted files.

        Notes
        -----
        This method extracts a single file from a zip file and optionally flattens the extracted directory.
        If `ext` parameter is specified, only files with the specified extension will be extracted.
        The extracted files will be saved in the same directory as the input file.
        The zip file will be deleted after extraction.
        """
        extracted_files = set()
        self._assert_extract_dir(zip_path)
        self.extract_dir.mkdir(exist_ok=True)

        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            exist_index = 1

            # Iterate over zip contents
            for zinfo in zip_ref.infolist():
                if zinfo.is_dir():
                    continue

                filename = Path(zinfo.filename).name
                # Determine the path where the extracted file will be saved
                # if zip_config.target_path.is_file():
                #     file_path = zip_config.target_path.parent / filename
                # else:
                #     file_path = zip_config.target_path / filename

                target_file_path = self.extract_dir / filename

                if self.keep_ext:
                    # Filter files if extension is specified
                    if not filename.lower().endswith(f"{self.keep_ext}"):
                        continue

                    # Handle potential name conflicts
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
