"""Programmatic access to INEI Peru's microdata portal."""

from inei_microdatos.catalog import (
    build_catalog,
    catalog_age,
    load_catalog,
    save_catalog,
)
from inei_microdatos.client import INEIClient
from inei_microdatos.download import (
    LAYOUTS,
    download_data,
    download_docs,
    download_modules,
)
from inei_microdatos.geography import select_census_geography
from inei_microdatos.reader import list_tables, read_catalog_entry, read_module
from inei_microdatos.survey_geography import geography_capabilities, select_geography
from inei_microdatos.variables import search as search_variables
from inei_microdatos.variables import search_across_years
from inei_microdatos.zip_extractor import ZipExtractor

__version__ = "0.6.0"
__all__ = [
    "LAYOUTS",
    "INEIClient",
    "ZipExtractor",
    "build_catalog",
    "catalog_age",
    "download_data",
    "download_docs",
    "download_modules",
    "geography_capabilities",
    "list_tables",
    "load_catalog",
    "read_catalog_entry",
    "read_module",
    "save_catalog",
    "search_across_years",
    "search_variables",
    "select_census_geography",
    "select_geography",
]
