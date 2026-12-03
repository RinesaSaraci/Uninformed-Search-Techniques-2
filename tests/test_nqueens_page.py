"""UI interaction test for the Blocked N-Queens page (Streamlit AppTest)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from ai_solver.common import Status

ROOT = Path(__file__).resolve().parents[1]


def _btn(at, label):
    return next(b for b in at.button if b.label == label)


def test_nqueens_page_full_flow():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    at.switch_page("ui/pages/nqueens_page.py").run()
    assert not at.exception

    _btn(at, "▶ Ekzekuto").click().run()
    assert at.session_state["nqueens.result"].status is Status.FEASIBLE
    _btn(at, "▶").click().run()                     # step navigator: next
    assert at.session_state["nqueens.steps.idx"] == 1
    _btn(at, "◀").click().run()                     # previous
    assert at.session_state["nqueens.steps.idx"] == 0

    at.button(key="nqueens.cell_0_1").click().run()  # toggle a blocked cell
    assert (0, 1) in at.session_state["nqueens.board"].blocked
    assert at.session_state["nqueens.result"] is None  # stale result cleared

    at.selectbox(key="nqueens.preset").set_value("unsat8_column")
    _btn(at, "Ngarko shembullin").click().run()
    _btn(at, "▶ Ekzekuto").click().run()
    assert at.session_state["nqueens.result"].status is Status.INFEASIBLE

    _btn(at, "⚖️ Krahaso të katër heuristikat").click().run()
    assert len(at.session_state["nqueens.compare"]) == 4
    assert not at.exception
