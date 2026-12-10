# Development and tests

The package keeps its Hatchling build backend and `test` extra. `uv` is used in
CI to provision supported Python versions, including Python 3.9 on newer Linux
runners; it is not required to install or use the library.

In a Python 3.9+ virtual environment, install the readers and test dependencies:

```bash
python -m pip install -e ".[test,pandas]"
python -m pytest tests/ -v
```

Tests marked `integration` are skipped by default because they download live
INEI files. To run them explicitly (requires network access and disk space):

```bash
python -m pytest tests/integration/ --run-integration -v
```

CI also tests the minimal installation in a separate fresh environment:

```bash
python -m pip install -e ".[test]"
python -m pytest tests/test_optional_dependencies.py -v
```

Do not reuse the full environment for this check: installing without extras does
not remove libraries already installed. The minimal CI job verifies that pandas,
pyreadstat, and openpyxl are actually absent.

This library does not commit a `uv.lock`; CI resolves dependencies from the
declared version ranges so it can detect compatibility with current releases.
