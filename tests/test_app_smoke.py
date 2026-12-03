"""Smoke tests: every page of the Streamlit app renders without exceptions."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ui.registry import MODULES

ROOT = Path(__file__).resolve().parents[1]


def test_registry_pages_exist():
    assert len(MODULES) == 4
    assert len({m.key for m in MODULES}) == 4
    for m in MODULES:
        assert (ROOT / m.page).is_file(), m.page


def test_main_app_renders_dashboard():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception


@pytest.mark.parametrize("page", [m.page for m in MODULES])
def test_module_page_renders_through_navigation(page):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.switch_page(page).run()
    assert not at.exception, at.exception
