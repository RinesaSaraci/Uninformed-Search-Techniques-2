"""Namespaced access to ``st.session_state`` so modules never clash.

Each problem page stores its inputs/results under ``"<module_key>.<name>"``.
``reset`` clears only the keys of one module, which backs the "Rivendos"
(reset) button of every page.
"""

from __future__ import annotations

from typing import Any, Callable

import streamlit as st


class ModuleState:
    def __init__(self, namespace: str) -> None:
        self.ns = namespace

    def key(self, name: str) -> str:
        """Fully qualified key; also usable as a widget ``key=``."""
        return f"{self.ns}.{name}"

    def get(self, name: str, default: Any = None) -> Any:
        return st.session_state.get(self.key(name), default)

    def set(self, name: str, value: Any) -> None:
        st.session_state[self.key(name)] = value

    def setdefault(self, name: str, factory: Callable[[], Any]) -> Any:
        k = self.key(name)
        if k not in st.session_state:
            st.session_state[k] = factory()
        return st.session_state[k]

    def reset(self) -> None:
        prefix = f"{self.ns}."
        for k in [k for k in st.session_state.keys() if str(k).startswith(prefix)]:
            del st.session_state[k]
