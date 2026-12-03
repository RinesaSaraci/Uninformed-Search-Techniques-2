"""UI interaction test for the Killer Sudoku page (Streamlit AppTest)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from ai_solver.common import Status

ROOT = Path(__file__).resolve().parents[1]


def _btn(at, label):
    return next(b for b in at.button if b.label == label)


def test_killer_page_full_flow():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    at.switch_page("ui/pages/killer_sudoku_page.py").run()
    assert not at.exception

    _btn(at, "▶ Ekzekuto").click().run()
    res = at.session_state["killer_sudoku.result"]
    assert res.status is Status.FEASIBLE and res.details["unique"]
    _btn(at, "▶").click().run()
    assert at.session_state["killer_sudoku.steps.idx"] == 1

    # build a cage on an empty board
    at.selectbox(key="killer_sudoku.example").set_value("empty")
    _btn(at, "Ngarko shembullin").click().run()
    at.button(key="killer_sudoku.cell_0").click().run()
    at.button(key="killer_sudoku.cell_1").click().run()
    at.number_input(key="killer_sudoku.cage_sum").set_value(3).run()
    _btn(at, "➕ Shto kafazin").click().run()
    assert [c.cells for c in at.session_state["killer_sudoku.cages"]] == [(0, 1)]

    # unsolvable example -> proved, no grid
    at.selectbox(key="killer_sudoku.example").set_value("unsat_hidden")
    _btn(at, "Ngarko shembullin").click().run()
    _btn(at, "▶ Ekzekuto").click().run()
    assert at.session_state["killer_sudoku.result"].status is Status.INFEASIBLE
    assert not at.exception


def test_generate_button_gives_a_new_reproducible_puzzle_each_click():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    at.switch_page("ui/pages/killer_sudoku_page.py").run()
    seed0 = at.session_state["killer_sudoku.gen_seed"]
    _btn(at, "🎲 Gjenero shembull").click().run()
    first = list(at.session_state["killer_sudoku.cages"])
    assert at.session_state["killer_sudoku.last_gen"]["seed"] == seed0
    assert at.session_state["killer_sudoku.gen_seed"] == seed0 + 1
    _btn(at, "🎲 Gjenero shembull").click().run()
    second = list(at.session_state["killer_sudoku.cages"])
    assert second != first and at.session_state["killer_sudoku.gen_seed"] == seed0 + 2
    # the same seed reproduces the first puzzle exactly
    at.number_input(key="killer_sudoku.gen_seed").set_value(seed0).run()
    _btn(at, "🎲 Gjenero shembull").click().run()
    assert list(at.session_state["killer_sudoku.cages"]) == first
    assert not at.exception

