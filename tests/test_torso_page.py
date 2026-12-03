"""UI interaction test for the Torso Decompositions page (Streamlit AppTest)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def _btn(at, label):
    return next(b for b in at.button if b.label == label)


def test_torso_page_full_flow():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300).run()
    at.switch_page("ui/pages/torso_page.py").run()
    assert not at.exception

    at.selectbox[0].set_value("readme").run()
    _btn(at, "🎲 Gjenero shembull").click().run()
    assert at.session_state["torso.init"]["hv"] > 0
    _btn(at, "▶ Ekzekuto").click().run()
    res = at.session_state["torso.result"]
    assert (1, 0) in res.solution.points                     # a tree has width 1 for the full torso

    at.number_input(key="torso.cmp_evals_readme").set_value(20).run()
    at.text_input(key="torso.cmp_seeds").set_value("1, 2").run()
    _btn(at, "⚖️ Ekzekuto krahasimin").click().run()
    assert len(at.session_state["torso.cmp"]["rows"]) == 8

    at.text_area(key="torso.sub_txt").set_value('[{"decisionVector": [[0,1,2,4,5,3,6,8,9,7,6]]}]')
    _btn(at, "📥 Vlerëso dorëzimin").click().run()
    assert any("HV = 32" in s.value for s in at.success)       # (2, 6) on the README graph
    assert not at.exception
