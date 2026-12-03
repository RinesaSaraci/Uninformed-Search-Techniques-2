"""Common layout for a module page whose algorithm is not implemented yet.

It renders the final page structure (header, theory tabs, controls) with the
controls disabled, so the navigation and layout can be reviewed before the
algorithm exists. No results are fabricated.
"""

from __future__ import annotations

from ui.components import control_bar, not_implemented_notice, page_header, theory_tabs
from ui.registry import get_module

_PENDING = "_Do të plotësohet gjatë implementimit të modulit._"


def render_placeholder(module_key: str, goal: str) -> None:
    module = get_module(module_key)
    page_header(module, goal)
    not_implemented_notice()
    theory_tabs(_PENDING, _PENDING, _PENDING, _PENDING)
    control_bar(module_key, disabled=True)
