# inei-microdatos

[![PyPI](https://img.shields.io/pypi/v/inei-microdatos)](https://pypi.org/project/inei-microdatos/)
[![Python 3.9+](https://img.shields.io/pypi/pyversions/inei-microdatos)](https://pypi.org/project/inei-microdatos/)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-ff5e5b?logo=ko-fi)](https://ko-fi.com/fiorellarmartins)

Acceso programático al [portal de microdatos del INEI](https://proyectos.inei.gob.pe/microdatos/). Descarga microdatos de encuestas, censos y documentación sin navegar los dropdowns del portal.

![Comparación del portal del INEI a 5× e inei-microdatos a 1× para descargar los mismos archivos y generar tres gráficos.](docs/assets/demo-enaho-es.gif)

El portal alberga **67 encuestas**, **5,900+ módulos descargables** y **8,100+ archivos de documentación** desde 1994 hasta 2025 — incluyendo encuestas de hogares (ENAHO), encuestas demográficas y de salud (ENDES), encuestas de empleo (EPEN), censos agropecuarios (CENAGRO), encuestas económicas (EEA) y decenas más.

Incluye un **índice de variables** pre-construido con **551,000+ variables** de 3,700+ módulos que permite buscar variables por nombre o descripción sin descargar datos.

[English version below](#english)

---

## El problema

El portal de microdatos del INEI es una aplicación ASP antigua con dropdowns en cascada vía AJAX. No hay API. Descargar un solo módulo requiere 4 clicks. Descargar una encuesta completa a través de los años requiere cientos. El portal usa codificación Windows-1252 con secuencias de escape estilo JavaScript que rompen los clientes HTTP estándar.

Este paquete maneja todo eso.

## Instalación

```bash
pip install "inei-microdatos[pandas]"    # recomendado para los ejemplos de análisis
pip install inei-microdatos              # instalación mínima: catálogo, búsqueda y descargas originales
```

Requiere Python 3.9+. El extra `pandas` incluye pandas, pyreadstat y openpyxl.

**Cambio de instalación:** para conservar la lectura en DataFrames en entornos
nuevos, usa `pip install "inei-microdatos[pandas]"`. La instalación mínima ya no
incluye esas tres bibliotecas. Actualizar el paquete no desinstala dependencias
que ya estén presentes.

| Operación | Instalación |
|---|---|
| Catálogo, búsqueda en el índice incluido, cobertura geográfica y listado de tablas | Base |
| Descarga de archivos originales y documentación, validación XLS y `--dry-run` | Base |
| `read_module()`, `read_catalog_entry()` y CLI `read` sin `--info` | Extra `pandas` |
| Descargas con subconjuntos geográficos de encuestas o libros censales XLSX | Extra `pandas` |
| Crear índices desde archivos STATA/SPSS o libros XLSX | Extra `pandas` |

El extra habilita los lectores actuales de pandas; no añade lectores Polars.
Puedes usar la instalación mínima para descargar originales y leerlos con otras
herramientas. Las consultas geográficas REDATAM/XLS no requieren el extra para
descargar, pero sí para leer los resultados en DataFrames.

## Inicio rápido

```python
from inei_microdatos import load_catalog, download_modules, read_module
from inei_microdatos.catalog import filter_catalog

# Cargar el catálogo incluido (viene con el paquete, sin configuración)
catalog = load_catalog()

# Filtrar lo que necesitas
endes_2024 = filter_catalog(catalog, survey="endes", year_min=2024)

# Descargar
download_modules(endes_2024, dest="./data/", fmt="CSV", workers=4)

# Leer en DataFrames
dfs = read_module("./data/ENDES/2024/Unico/968-Modulo1629.zip")
for name, df in dfs.items():
    print(f"{name}: {df.shape}")
# RECH0: (37390, 44)
# RECH1: (135045, 36)
# RECH4: (135045, 22)
# RECHM: (3002, 8)
```

## Búsqueda de variables

El paquete incluye un índice pre-construido con **551,000+ variables** de 16 encuestas principales, junto con metadatos de censos. Busca por nombre o descripción sin descargar nada.

### CLI

```bash
# Buscar por nombre o descripción
inei-microdatos search ingreso
inei-microdatos search "material predominante"
inei-microdatos search p21 --exact

# Filtrar por encuesta o año
inei-microdatos search pobreza --survey enaho
inei-microdatos search CIIU --survey eea --year 2024

# Rastrear una variable a través de los años
inei-microdatos track p21 --survey enaho
inei-microdatos track ubigeo
```

### Python

```python
from inei_microdatos import search_variables, search_across_years

# Buscar variables
results = search_variables("ingreso")
for r in results[:5]:
    print(f'{r["variable"]:<20} {r["label"]:<50} {r["year"]}')

# Rastrear cambios a través de los años
by_year = search_across_years("p21", survey="enaho")
for year, matches in by_year.items():
    print(f'{year}: {matches[0]["label"][:60]}')
```

### Encuestas indexadas

| Encuesta | Módulos | Variables | Años |
|----------|---------|-----------|------|
| ENAHO | 730 | 90,000+ | 2004-2025 |
| ENAHO PANEL | 68 | 154,000+ | 2010-2024 |
| EEA | 604 | 9,000+ | 2001-2024 |
| EPEN (Ciudades/Deptos/Lima) | 892 | 108,000+ | 2001-2026 |
| ENDES | 264 | 27,000+ | 1996-2024 |
| Instituciones Educativas | 286 | 75,000+ | 2009-2021 |
| ENAPRES | 204 | 35,000+ | 2010-2024 |
| CENAGRO | 291 | 12,000+ | 2012 |
| Agropecuaria | 220 | 14,000+ | 2014-2024 |
| RENAMU | 75 | 10,000+ | 2004-2025 |
| MAPA DE POBREZA | 92 | 18,000+ | 2013 |

Para indexar encuestas adicionales:

```bash
inei-microdatos index --survey endes --workers 6
```

## Aliases de encuestas

En lugar de escribir nombres completos, usa aliases cortos:

```bash
inei-microdatos list --survey enaho     # en vez de "Condiciones de Vida y Pobreza - ENAHO"
inei-microdatos list --survey endes     # en vez de "Demográfica y de Salud Familiar - ENDES"
inei-microdatos list --survey cenagro   # en vez de "CENSO NACIONAL AGROPECUARIO - CENAGRO"
```

Aliases comunes: `enaho`, `endes`, `epen`, `epe-lima`, `cenagro`, `eea`, `enapres`, `renamu`, `enaho-panel`, `enpove`, `enapref`, `enares`, `lgbti` y [50+ más](src/inei_microdatos/aliases.py). Ejecuta `inei-microdatos aliases` para ver todos.

Los aliases funcionan en todos los lugares donde se acepta `--survey` — en el CLI y en `filter_catalog()`.

## CLI

El paquete incluye una interfaz de línea de comandos para explorar y descargar sin escribir código.

### Explorar datos disponibles

```bash
# Resumen general
inei-microdatos stats

# Listar todas las encuestas
inei-microdatos list

# Filtrar
inei-microdatos list --survey enaho --year-min 2020
inei-microdatos list --survey endes
inei-microdatos list --survey cenagro
```

### Descargar

```bash
# Descargar ENDES 2020-2024 como CSV
inei-microdatos download --survey endes --year-min 2020 --format CSV --dest ./data/

# Descargar ENAHO anual como STATA
inei-microdatos download --survey enaho --period "Anual" --year-min 2018 --format STATA --dest ./data/

# Incluir documentación (cuestionarios, diccionarios, fichas técnicas)
inei-microdatos download --survey enaho --year-min 2024 --format CSV --dest ./data/ --include-docs

# Descargar solo documentación
inei-microdatos docs --survey endes --year-min 2020 --dest ./docs/

# Vista previa de lo que se descargaría (sin descargar)
inei-microdatos download --survey endes --year-min 2024 --format CSV --dest ./data/ --dry-run
```

### Leer archivos descargados

```bash
# Listar tablas dentro de un ZIP
inei-microdatos read ./data/968-Modulo1629.zip --info

# Vista previa de datos
inei-microdatos read ./data/968-Modulo1629.zip -t RECH0
```

### Organización de carpetas

Controla cómo se organizan los archivos en disco:

```bash
# Por defecto: {survey}/{year}/{period}/{code}.zip
inei-microdatos download --survey endes --dest ./data/

# Plano por año (sin subcarpetas de período)
inei-microdatos download --survey endes --dest ./data/ --layout by-year

# Completamente plano
inei-microdatos download --survey endes --dest ./data/ --layout flat

# Organizado por formato
inei-microdatos download --survey endes --dest ./data/ --layout by-format

# Template personalizado
inei-microdatos download --survey endes --dest ./data/ \
  --layout "{year}/{survey}/{module_name}.zip"
```

Placeholders disponibles: `{survey}`, `{year}`, `{period}`, `{code}`, `{module_name}`, `{format}`.

## API de Python

### Catálogo

```python
from inei_microdatos import load_catalog
from inei_microdatos.catalog import filter_catalog, catalog_stats, catalog_age

# Cargar catálogo incluido (sin configuración)
catalog = load_catalog()

# Verificar cuándo se generó
print(catalog_age())  # "2026-05-19T13:36:51+00:00"

# Estadísticas
print(catalog_stats(catalog))
# {'surveys': 67, 'survey_years': 295, 'modules': 5932, ...}

# Filtrar por nombre de encuesta (o alias), rango de años, período
enaho = filter_catalog(catalog, survey="enaho", year_min=2020, period="Anual")

# Seleccionar el módulo 01 sin modificar el catálogo original
hogares = filter_catalog(enaho, modules=[1])  # equivale a ["01"]
```

### Descarga

```python
from inei_microdatos import download_modules, download_docs

# Descargar con fallback de formato (CSV preferido, cae a STATA/SPSS si no hay)
result = download_modules(catalog, dest="./data/", fmt="CSV", workers=4)
# {'ok': 13, 'skipped': 0, 'failed': 0, 'bad_zip': 0}

# Formato estricto (sin fallback)
result = download_modules(catalog, dest="./data/", fmt="STATA", fallback=False)

# Vista previa sin descargar
result = download_modules(catalog, dest="./data/", fmt="CSV", dry_run=True)

# Documentación
result = download_docs(catalog, dest="./docs/", workers=4)
```

### Extraer archivos ZIP

```python
from inei_microdatos import download_data, ZipExtractor

# Descarga y extrae archivos de datos (CSV, DTA o SAV), sin los PDF.
result = download_data(catalog, dest="./data/", fmt="CSV")
print(result["extracted"], result["extraction_failed"])

# O extrae un ZIP existente; keep_ext también acepta "csv".
files = ZipExtractor(extract_dir="./extracted/", keep_ext=".csv").decompress("modulo.zip")
```

Se conserva el ZIP por defecto. `keep_zip=False` lo elimina solo después de
una extracción exitosa. Las carpetas internas se aplanan; los nombres repetidos
reciben sufijos (`data_1.csv`, `data_2.csv`) sin sobrescribir archivos existentes.
Esto también aplica al repetir una extracción. Si falla un ZIP, se eliminan los
archivos creados para ese ZIP y se conserva el original. En lotes, otros ZIP
pueden haber terminado antes del error.

`download_data` extrae cada ZIP en una carpeta con su mismo nombre, junto al
archivo. Los contadores `ok`, `skipped`, `failed` y `bad_zip` describen la descarga;
`extracted` y `extraction_failed` describen la extracción. Los archivos agregados
XLS/XLSX obtenidos por fallback se descargan sin extraer. Para leer directamente
sin crear archivos extraídos, utiliza `read_module`.

### Lectura

```python
from inei_microdatos import read_module, read_catalog_entry, list_tables

# Desde un ZIP descargado
dfs = read_module("./data/968-Modulo1629.zip")

# Desde una tabla extraída (.csv, .dta o .sav)
dfs = read_module("./data/RECH0_2024.csv")  # dfs["RECH0"]

# Leer solo tablas específicas
dfs = read_module("./data/968-Modulo1629.zip", tables=["RECH0", "RECH1"])

# Desde un código de descarga (descarga a directorio temporal automáticamente)
dfs = read_module("968-Modulo1629")

# Directo desde catálogo (descarga + lee en un paso)
dfs = read_catalog_entry(catalog[0], year="2024", module="Hogar")

# Inspeccionar sin leer
tables = list_tables("./data/968-Modulo1629.zip")
# [{'name': 'RECH0', 'format': 'csv', 'size_bytes': 6598376, ...}, ...]
```

### Búsqueda de variables

```python
from inei_microdatos import search_variables, search_across_years

# Buscar por nombre o descripción
results = search_variables("ingreso")
# [{'survey': '...', 'year': '2024', 'variable': 'p21', 'label': '...', ...}, ...]

# Búsqueda exacta por nombre de variable
results = search_variables("p21", exact=True)

# Filtrar por encuesta
results = search_variables("pobreza", survey="enaho")

# Rastrear una variable a través de los años
by_year = search_across_years("ubigeo")
# {'2004': [...], '2005': [...], ..., '2024': [...]}
```

### Cliente (bajo nivel)

```python
from inei_microdatos import INEIClient

client = INEIClient()
surveys = client.get_surveys()
years = client.get_years(surveys[0])
periods = client.get_periods(surveys[0], years[0])
modules = client.get_modules(surveys[0], years[0], periods[0])

print(modules[0].download_url("STATA"))
# https://proyectos.inei.gob.pe/iinei/srienaho/descarga/STATA/966-Modulo01.zip
```

### Actualizar el catálogo

El catálogo incluido es una foto fija. Para obtener los datos más recientes del INEI:

```python
from inei_microdatos import INEIClient
from inei_microdatos.catalog import build_catalog, save_catalog

client = INEIClient()
catalog = build_catalog(client)  # ~10 minutos
save_catalog(catalog, "~/.inei-microdatos/catalog.json")
```

O por CLI:

```bash
inei-microdatos crawl                    # primera vez
inei-microdatos crawl --refresh          # re-crawl
inei-microdatos crawl --survey enaho     # solo una encuesta específica
```

## Formatos disponibles

| Formato | Cobertura | Notas |
|---------|-----------|-------|
| **SPSS** (.sav) | ~98% de los módulos | Mayor cobertura |
| **STATA** (.dta) | ~42% | Incluye etiquetas de valores |
| **CSV** | ~43% | UTF-8 con BOM |
| **XLSX** | Censos 2017 y 2025 | Tabulados agregados nacionales |
| **XLS** | Censos 1981, 1993, 2005 y 2007 | Exportaciones SYLK o HTML de INEI |

Las encuestas antiguas (pre-2008) frecuentemente solo están disponibles en SPSS/STATA, no en CSV. El flag `--format CSV` automáticamente cae a STATA o SPSS cuando CSV no está disponible. Usa `--no-fallback` para desactivar esto.

## Selección geográfica

Usa `--ubigeo` o `ubigeo=` para seleccionar un departamento, provincia o distrito
en los datasets verificados. Consulta primero la cobertura por año, módulo y tabla:

```bash
inei-microdatos geography --survey endes --year-min 2024 --year-max 2024
inei-microdatos download --survey endes --year-min 2024 --year-max 2024 --ubigeo 150101 --dest ./data/
```

El soporte inicial de encuestas cubre módulos de 2024 de ENAHO, ENDES, ENAPRES,
EPEN Departamentos, RENAMU y ENA; EPEN admite solo departamento. Los subconjuntos
son ZIP CSV derivados, con un reporte de cobertura, y conservan los originales.
Consulta la [guía de selección geográfica](docs/geography.md) para ver niveles,
limitaciones, estados de resultado y ejemplos de Python.

## Notas por dataset

### Separación metodológica de ENAHO

ENAHO cambió de metodología en 2004. El portal del INEI ofrece "ENAHO Metodología Anterior" y "ENAHO Metodología Actualizada" como dropdowns separados, pero devuelven datos idénticos para la encuesta principal "Condiciones de Vida y Pobreza".

Este paquete automáticamente los separa en el límite metodológico:
- **ENAHO Anterior**: 1997–2003 (metodología antigua)
- **ENAHO Actualizada**: 2004–presente (metodología actual)

Las sub-encuestas temáticas (Empleo, Educación, Victimización, etc.) y las variantes PANEL son datasets genuinamente distintos y se preservan tal cual.

### Censos de Población y Vivienda

El alias `censo` reúne los años 1981, 1993, 2005, 2007, 2017 y 2025, con la misma
estructura de año, periodo y módulos del catálogo. Incluye tabulados agregados
y búsqueda de variables de origen y títulos de tablas. Usa `--ubigeo` para
seleccionar un departamento, provincia o distrito según la cobertura de cada cuadro.

Consulta la [guía de censos](docs/census.md) para ver cobertura, formatos,
ejemplos, fuentes y limitaciones por año.

## Cómo funciona

El portal del INEI usa tres endpoints AJAX detrás de dropdowns en cascada:

1. `CambiaEnc.asp` — selección de encuesta, devuelve años disponibles
2. `CambiaAnio.asp` — selección de año, devuelve períodos disponibles
3. `cambiaPeriodo.asp` — selección de período, devuelve tabla de módulos con links de descarga

Las URLs de descarga siguen un patrón predecible: `https://proyectos.inei.gob.pe/iinei/srienaho/descarga/{FORMATO}/{CÓDIGO}.zip`

El detalle crítico de implementación es la codificación: los nombres de encuestas que contienen caracteres Windows-1252 (como el en-dash `\x96` en los nombres de encuestas EPEN) deben codificarse usando la convención `escape()` de JavaScript (`%96`), no la codificación percent UTF-8 por defecto de Python (`%C2%96`). La codificación de formularios estándar de `requests` falla silenciosamente — el servidor devuelve HTML vacío sin error.

Las instrucciones para ejecutar pruebas están en [docs/testing.md](docs/testing.md).

## Licencia

MIT

---

<a name="english"></a>

# inei-microdatos (English)

[![PyPI](https://img.shields.io/pypi/v/inei-microdatos)](https://pypi.org/project/inei-microdatos/)
[![Python 3.9+](https://img.shields.io/pypi/pyversions/inei-microdatos)](https://pypi.org/project/inei-microdatos/)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-ff5e5b?logo=ko-fi)](https://ko-fi.com/fiorellarmartins)

Programmatic access to Peru's [INEI microdata portal](https://proyectos.inei.gob.pe/microdatos/). Download survey microdata, census files, and documentation without clicking through the portal's dropdowns.

![Side-by-side demo of the INEI portal at 5× and inei-microdatos at 1× downloading the same files and producing three charts.](docs/assets/demo-enaho-en.gif)

The portal hosts **67 surveys**, **5,900+ downloadable modules**, and **8,100+ documentation files** spanning from 1994 to 2025 — covering household surveys (ENAHO), demographic and health surveys (ENDES), employment surveys (EPEN), agricultural censuses (CENAGRO), economic surveys (EEA), and dozens more.

Includes a **pre-built variable index** with **551,000+ variables** from 3,700+ modules for searching variables by name or description without downloading data.

## The problem

INEI's microdata portal is an old ASP application with cascading AJAX dropdowns. There is no API. Downloading a single module requires 4 clicks. Downloading an entire survey across years requires hundreds. The portal uses Windows-1252 encoding with JavaScript-style escape sequences that break standard HTTP clients.

This package handles all of that.

## Install

```bash
pip install "inei-microdatos[pandas]"    # recommended for the analysis examples
pip install inei-microdatos              # minimal: catalog, search, and original-file downloads
```

Requires Python 3.9+. The `pandas` extra includes pandas, pyreadstat, and openpyxl.

**Installation change:** use `pip install "inei-microdatos[pandas]"` to retain
DataFrame reading in new environments. The minimal installation no longer
includes those three libraries. Upgrading the package does not uninstall
previously installed dependencies.

| Operation | Installation |
|---|---|
| Catalog, bundled variable search, geography coverage, and table listing | Base |
| Original-file and documentation downloads, XLS validation, and `--dry-run` | Base |
| `read_module()`, `read_catalog_entry()`, and CLI `read` without `--info` | `pandas` extra |
| Downloads producing survey geographic subsets or census XLSX subsets | `pandas` extra |
| Building indexes from STATA/SPSS files or XLSX workbooks | `pandas` extra |

The extra enables the existing pandas readers; it does not add Polars readers.
Use the minimal installation to download original files for other tools.
REDATAM/XLS geographic queries do not require the extra for downloading, but
reading the results into DataFrames does.

## Quick start

```python
from inei_microdatos import load_catalog, download_modules, read_module
from inei_microdatos.catalog import filter_catalog

# Load the bundled catalog (ships with the package, no setup needed)
catalog = load_catalog()

# Filter to what you need
endes_2024 = filter_catalog(catalog, survey="endes", year_min=2024)

# Download
download_modules(endes_2024, dest="./data/", fmt="CSV", workers=4)

# Read into DataFrames
dfs = read_module("./data/ENDES/2024/Unico/968-Modulo1629.zip")
for name, df in dfs.items():
    print(f"{name}: {df.shape}")
# RECH0: (37390, 44)
# RECH1: (135045, 36)
# RECH4: (135045, 22)
# RECHM: (3002, 8)
```

## Variable search

The package includes a pre-built index with **551,000+ variables** from 16 major surveys, alongside census metadata. Search by name or description without downloading anything.

### CLI

```bash
# Search by name or description
inei-microdatos search ingreso
inei-microdatos search "material predominante"
inei-microdatos search p21 --exact

# Filter by survey or year
inei-microdatos search pobreza --survey enaho
inei-microdatos search CIIU --survey eea --year 2024

# Track a variable across years
inei-microdatos track p21 --survey enaho
inei-microdatos track ubigeo
```

### Python

```python
from inei_microdatos import search_variables, search_across_years

# Search variables
results = search_variables("ingreso")
for r in results[:5]:
    print(f'{r["variable"]:<20} {r["label"]:<50} {r["year"]}')

# Track changes across years
by_year = search_across_years("p21", survey="enaho")
for year, matches in by_year.items():
    print(f'{year}: {matches[0]["label"][:60]}')
```

### Indexed surveys

| Survey | Modules | Variables | Years |
|--------|---------|-----------|-------|
| ENAHO | 730 | 90,000+ | 2004-2025 |
| ENAHO PANEL | 68 | 154,000+ | 2010-2024 |
| EEA | 604 | 9,000+ | 2001-2024 |
| EPEN (Cities/Departments/Lima) | 892 | 108,000+ | 2001-2026 |
| ENDES | 264 | 27,000+ | 1996-2024 |
| Educational Institutions | 286 | 75,000+ | 2009-2021 |
| ENAPRES | 204 | 35,000+ | 2010-2024 |
| CENAGRO | 291 | 12,000+ | 2012 |
| Agricultural Survey | 220 | 14,000+ | 2014-2024 |
| RENAMU | 75 | 10,000+ | 2004-2025 |
| Poverty Map | 92 | 18,000+ | 2013 |

To index additional surveys:

```bash
inei-microdatos index --survey endes --workers 6
```

## Survey aliases

Instead of typing full survey names, use short aliases:

```bash
inei-microdatos list --survey enaho     # instead of "Condiciones de Vida y Pobreza - ENAHO"
inei-microdatos list --survey endes     # instead of "Demográfica y de Salud Familiar - ENDES"
inei-microdatos list --survey cenagro   # instead of "CENSO NACIONAL AGROPECUARIO - CENAGRO"
```

Common aliases: `enaho`, `endes`, `epen`, `epe-lima`, `cenagro`, `eea`, `enapres`, `renamu`, `enaho-panel`, `enpove`, `enapref`, `enares`, `lgbti`, and [50+ more](src/inei_microdatos/aliases.py). Run `inei-microdatos aliases` to see all.

Aliases work everywhere `--survey` is accepted — in the CLI and in `filter_catalog()`.

## CLI

The package includes a command-line interface for browsing and downloading without writing code.

### Browse available data

```bash
# Overview
inei-microdatos stats

# List all surveys
inei-microdatos list

# Filter
inei-microdatos list --survey enaho --year-min 2020
inei-microdatos list --survey endes
inei-microdatos list --survey cenagro
```

### Download

```bash
# Download ENDES 2020-2024 as CSV
inei-microdatos download --survey endes --year-min 2020 --format CSV --dest ./data/

# Download ENAHO annual data as STATA
inei-microdatos download --survey enaho --period "Anual" --year-min 2018 --format STATA --dest ./data/

# Include documentation (questionnaires, dictionaries, fichas)
inei-microdatos download --survey enaho --year-min 2024 --format CSV --dest ./data/ --include-docs

# Download only documentation
inei-microdatos docs --survey endes --year-min 2020 --dest ./docs/

# Preview what would be downloaded (no actual download)
inei-microdatos download --survey endes --year-min 2024 --format CSV --dest ./data/ --dry-run
```

### Read downloaded files

```bash
# List tables inside a ZIP
inei-microdatos read ./data/968-Modulo1629.zip --info

# Preview data
inei-microdatos read ./data/968-Modulo1629.zip -t RECH0
```

### Folder layouts

Control how files are organized on disk:

```bash
# Default: {survey}/{year}/{period}/{code}.zip
inei-microdatos download --survey endes --dest ./data/

# Flat by year (no period subfolders)
inei-microdatos download --survey endes --dest ./data/ --layout by-year

# Completely flat
inei-microdatos download --survey endes --dest ./data/ --layout flat

# Organized by format
inei-microdatos download --survey endes --dest ./data/ --layout by-format

# Custom template
inei-microdatos download --survey endes --dest ./data/ \
  --layout "{year}/{survey}/{module_name}.zip"
```

Available placeholders: `{survey}`, `{year}`, `{period}`, `{code}`, `{module_name}`, `{format}`.

## Python API

### Catalog

```python
from inei_microdatos import load_catalog
from inei_microdatos.catalog import filter_catalog, catalog_stats, catalog_age

# Load bundled catalog (zero setup)
catalog = load_catalog()

# Check when it was crawled
print(catalog_age())  # "2026-05-19T13:36:51+00:00"

# Stats
print(catalog_stats(catalog))
# {'surveys': 67, 'survey_years': 295, 'modules': 5932, ...}

# Filter by survey name (or alias), year range, period
enaho = filter_catalog(catalog, survey="enaho", year_min=2020, period="Anual")

# Select module 01 without changing the original catalog
households = filter_catalog(enaho, modules=[1])  # equivalent to ["01"]
```

### Download

```python
from inei_microdatos import download_modules, download_docs

# Download with format fallback (CSV preferred, falls back to STATA/SPSS)
result = download_modules(catalog, dest="./data/", fmt="CSV", workers=4)
# {'ok': 13, 'skipped': 0, 'failed': 0, 'bad_zip': 0}

# Strict format (no fallback)
result = download_modules(catalog, dest="./data/", fmt="STATA", fallback=False)

# Dry run (preview without downloading)
result = download_modules(catalog, dest="./data/", fmt="CSV", dry_run=True)

# Documentation
result = download_docs(catalog, dest="./docs/", workers=4)
```

### Extract ZIP files

```python
from inei_microdatos import download_data, ZipExtractor

# Download and extract data files (CSV, DTA or SAV), excluding PDFs.
result = download_data(catalog, dest="./data/", fmt="CSV")
print(result["extracted"], result["extraction_failed"])

# Or extract an existing ZIP; keep_ext also accepts "csv".
files = ZipExtractor(extract_dir="./extracted/", keep_ext=".csv").decompress("module.zip")
```

ZIPs are retained by default. `keep_zip=False` removes a ZIP only after successful
extraction. Archive folders are flattened; duplicate names receive suffixes
(`data_1.csv`, `data_2.csv`) without overwriting existing files. This also applies
to repeated extraction. If a ZIP fails, files created for that ZIP are removed
and the original is retained. Other ZIPs in a batch may complete before an error.

`download_data` extracts each ZIP into a same-named folder beside it. The `ok`,
`skipped`, `failed` and `bad_zip` counts describe downloads; `extracted` and
`extraction_failed` describe extraction. Aggregate XLS/XLSX fallback files are
downloaded as-is. Use `read_module` to read directly without creating extracted
files.

### Read

```python
from inei_microdatos import read_module, read_catalog_entry, list_tables

# From a downloaded ZIP
dfs = read_module("./data/968-Modulo1629.zip")

# From an extracted table (.csv, .dta or .sav)
dfs = read_module("./data/RECH0_2024.csv")  # dfs["RECH0"]

# Read specific tables only
dfs = read_module("./data/968-Modulo1629.zip", tables=["RECH0", "RECH1"])

# From a download code (downloads to temp dir automatically)
dfs = read_module("968-Modulo1629")

# Directly from catalog (downloads + reads in one step)
dfs = read_catalog_entry(catalog[0], year="2024", module="Hogar")

# Inspect without reading
tables = list_tables("./data/968-Modulo1629.zip")
# [{'name': 'RECH0', 'format': 'csv', 'size_bytes': 6598376, ...}, ...]
```

### Variable search

```python
from inei_microdatos import search_variables, search_across_years

# Search by name or description
results = search_variables("ingreso")
# [{'survey': '...', 'year': '2024', 'variable': 'p21', 'label': '...', ...}, ...]

# Exact match on variable name
results = search_variables("p21", exact=True)

# Filter by survey
results = search_variables("pobreza", survey="enaho")

# Track a variable across years
by_year = search_across_years("ubigeo")
# {'2004': [...], '2005': [...], ..., '2024': [...]}
```

### Client (low-level)

```python
from inei_microdatos import INEIClient

client = INEIClient()
surveys = client.get_surveys()
years = client.get_years(surveys[0])
periods = client.get_periods(surveys[0], years[0])
modules = client.get_modules(surveys[0], years[0], periods[0])

print(modules[0].download_url("STATA"))
# https://proyectos.inei.gob.pe/iinei/srienaho/descarga/STATA/966-Modulo01.zip
```

### Update the catalog

The bundled catalog is a snapshot. To get the latest data from INEI:

```python
from inei_microdatos import INEIClient
from inei_microdatos.catalog import build_catalog, save_catalog

client = INEIClient()
catalog = build_catalog(client)  # ~10 minutes
save_catalog(catalog, "~/.inei-microdatos/catalog.json")
```

Or via CLI:

```bash
inei-microdatos crawl                    # first time
inei-microdatos crawl --refresh          # re-crawl
inei-microdatos crawl --survey enaho     # crawl specific survey only
```

## Available formats

| Format | Coverage | Notes |
|--------|----------|-------|
| **SPSS** (.sav) | ~98% of modules | Best coverage |
| **STATA** (.dta) | ~42% | Value labels included |
| **CSV** | ~43% | UTF-8 with BOM |
| **XLSX** | Censos 2017 and 2025 | National aggregated tables |
| **XLS** | Censuses 1981, 1993, 2005, and 2007 | INEI SYLK or HTML exports |

Older surveys (pre-2008) are often available only in SPSS/STATA, not CSV. The `--format CSV` flag automatically falls back to STATA or SPSS when CSV isn't available. Use `--no-fallback` to disable this.

## Geographic selection

Use `--ubigeo` or `ubigeo=` to select a department, province, or district in verified
datasets. Inspect coverage by year, module, and table before downloading:

```bash
inei-microdatos geography --survey endes --year-min 2024 --year-max 2024
inei-microdatos download --survey endes --year-min 2024 --year-max 2024 --ubigeo 150101 --dest ./data/
```

Initial survey support covers 2024 modules from ENAHO, ENDES, ENAPRES,
EPEN Departamentos, RENAMU, and ENA; EPEN supports departments only. Subsets are
derived CSV ZIPs with coverage reports; original archives remain intact.
See the [geographic selection guide](docs/geography.md#english) for supported levels,
limitations, result statuses, and Python examples.

## Dataset notes

### ENAHO methodology split

ENAHO changed methodology in 2004. The INEI portal offers both "ENAHO Metodología Anterior" and "ENAHO Metodología Actualizada" as separate dropdowns, but they return identical data for the main "Condiciones de Vida y Pobreza" survey.

This package automatically splits them at the boundary:
- **ENAHO Anterior**: 1997–2003 (old methodology)
- **ENAHO Actualizada**: 2004–present (current methodology)

The thematic sub-surveys (Empleo, Educación, Victimización, etc.) and PANEL variants are genuinely distinct datasets and are preserved as-is.

### Population and housing censuses

The `censo` alias groups 1981, 1993, 2005, 2007, 2017, and 2025 using the same
year, period, and module structure as the rest of the catalog. It includes
aggregate tables and search over source variables and table titles.
Use `--ubigeo` to select a department, province, or district where the table supports it.

See the [census guide](docs/census.md#english) for coverage, formats, examples,
sources, and limitations by year.

## How it works

The INEI portal uses three AJAX endpoints behind cascading dropdowns:

1. `CambiaEnc.asp` — survey selection, returns available years
2. `CambiaAnio.asp` — year selection, returns available periods
3. `cambiaPeriodo.asp` — period selection, returns module table with download links

Download URLs follow a predictable pattern: `https://proyectos.inei.gob.pe/iinei/srienaho/descarga/{FORMAT}/{CODE}.zip`

The critical implementation detail is encoding: survey names containing Windows-1252 characters (like the en-dash `\x96` in EPEN survey names) must be encoded using JavaScript's `escape()` convention (`%96`), not Python's default UTF-8 percent-encoding (`%C2%96`). Standard `requests` form encoding silently fails — the server returns empty HTML with no error.

See [docs/testing.md](docs/testing.md) for development and test instructions.

## License

MIT
