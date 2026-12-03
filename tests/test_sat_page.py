"""UI interaction test for the SAT party-seating page (Streamlit AppTest)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from ai_solver.common import Status

ROOT = Path(__file__).resolve().parents[1]


def _btn(at, label):
    return next(b for b in at.button if b.label == label)


def test_sat_page_full_flow():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    at.switch_page("ui/pages/sat_page.py").run()
    assert not at.exception

    _btn(at, "▶ Ekzekuto").click().run()
    res = at.session_state["sat_seating.result"]
    assert res.status is Status.FEASIBLE and all(c.ok for c in res.details["checks"])

    # add an incompatible pair through the quick form
    n_before = len(at.session_state["sat_seating.inc_base"])
    opts = at.selectbox(key="sat_seating.inc_a").options
    at.selectbox(key="sat_seating.inc_a").set_value(opts[0])
    at.selectbox(key="sat_seating.inc_b").set_value(opts[1])
    at.button(key="sat_seating.inc_add").click().run()
    assert len(at.session_state["sat_seating.inc_base"]) == n_before + 1

    # contradictory preset -> UNSAT with explanation, no seating
    at.selectbox(key="sat_seating.preset").set_value("unsat_chain")
    _btn(at, "Ngarko shembullin").click().run()
    _btn(at, "▶ Ekzekuto").click().run()
    res = at.session_state["sat_seating.result"]
    assert res.status is Status.INFEASIBLE and res.solution is None and res.details["core"]

    # generator produces 100 guests
    _btn(at, "🎲 Gjenero shembull").click().run()
    assert len(at.session_state["sat_seating.guests_base"]) == 100
    assert not at.exception
