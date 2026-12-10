"""Keep live INEI traffic opt-in for local and CI test runs."""

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="Run integration tests that download data from INEI",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-integration"):
        return
    skip = pytest.mark.skip(reason="Live INEI downloads require --run-integration")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)
