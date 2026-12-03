"""Tests for the shared result/instrumentation layer."""

import time

import pytest

from ai_solver.common import Budget, SolverResult, Status, Timer, TraceRecorder, make_rng


def test_status_flags():
    assert Status.OPTIMAL.has_solution and Status.OPTIMAL.is_proof
    assert Status.FEASIBLE.has_solution and not Status.FEASIBLE.is_proof
    assert Status.INFEASIBLE.is_proof and not Status.INFEASIBLE.has_solution
    assert not Status.LIMIT_REACHED.has_solution and not Status.LIMIT_REACHED.is_proof


def test_result_has_solution_requires_object():
    assert not SolverResult(Status.FEASIBLE, solution=None).has_solution
    assert SolverResult(Status.FEASIBLE, solution=[1]).has_solution


def test_timer_measures_elapsed():
    with Timer() as t:
        time.sleep(0.01)
    assert t.elapsed >= 0.009


def test_trace_recorder_truncates_but_counts():
    rec = TraceRecorder(max_steps=3)
    for i in range(5):
        rec.record("step", f"s{i}", i=i)
    assert len(rec.steps) == 3 and rec.total == 5 and rec.truncated
    assert [s.index for s in rec.steps] == [0, 1, 2]
    assert rec.steps[1].data == {"i": 1}


def test_trace_recorder_disabled_records_nothing():
    rec = TraceRecorder(enabled=False)
    rec.record("x")
    assert rec.steps == [] and rec.total == 1 and not rec.truncated


def test_trace_recorder_rejects_negative_limit():
    with pytest.raises(ValueError):
        TraceRecorder(max_steps=-1)


def test_budget_step_limit():
    b = Budget(max_steps=2).start()
    assert not b.exhausted()
    b.tick(2)
    assert b.exhausted() and "step" in b.reason


def test_budget_time_limit():
    b = Budget(time_limit_s=0.0).start()
    assert b.exhausted() and "time" in b.reason


def test_rng_reproducible():
    assert [make_rng(7).random() for _ in range(3)] == [make_rng(7).random() for _ in range(3)]
