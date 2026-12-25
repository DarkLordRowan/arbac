"""Численные регрессии по пяти форматам MPFR и шести конфигурациям тезиса."""

import json
from fractions import Fraction
import gmpy2 as g
import pytest

from tools.muller_mpfr import PLAN, Arithmetic, Prefix, run_mode, summary


@pytest.fixture(scope="module")
def records():
    before = g.get_context().precision
    plan = json.loads(PLAN.read_text())
    rows = {mode: run_mode(plan, mode) for mode in plan["modes"]}
    assert g.get_context().precision == before
    return rows


@pytest.mark.parametrize(
    "mode,first100,correct",
    [("F32", 11, 10), ("F64", 18, 53), ("P30", 30, 133), ("P60", 54, 343), ("P100", 87, 621)],
)
def test_muller_all_windows(records, mode, first100, correct):
    data = records[mode]
    assert len(data) == 1750
    x = [r for r in data if r["code"] == "X"]
    assert len(x) == 300 and x[0]["fraction"] == Fraction(11, 2)
    assert summary(x, 300)["in100"] == first100
    estimates = [r for r in data if r["code"] != "X" and r["D6"] is not None]
    assert len(estimates) == correct
    assert not any(r["after_break"] for r in estimates)


def test_muller_sidi_grid_and_limit_switch(records):
    data = records["P100"]
    s = [r for r in data if r["code"] == "S8"]
    assert [r["m"] for r in s] == list(range(33, 301, 4))
    assert summary(s, 300)["first_break"] == 173
    e = [r for r in data if r["code"] == "E16"]
    assert summary(e, 100)["best_m"] == 66
    assert summary(e, 100)["in100"] is None
    assert summary(e, 300)["in100"] == 101
    assert summary(e, 300)["first_break"] == 112
    assert next(r for r in e if r["m"] == 100)["D6"] < Fraction(1, 100000)


def test_mpfr_guard():
    with g.ieee(32):
        math = Arithmetic()
        math.activate(7)
        with pytest.raises(TypeError):
            math.number(0.1, 7)
        with pytest.raises(ZeroDivisionError):
            math.div(g.mpfr(1), g.mpfr(0), 7)
        with pytest.raises(IndexError):
            Prefix([1, 2], 1).get(1)


def test_first_failure_is_terminal():
    rows = [
        dict(
            mode="test",
            code="t",
            m=1,
            D6=None,
            after_break=0,
            status="fallback_lower_order",
        ),
        dict(
            mode="test",
            code="t",
            m=2,
            D6=Fraction(0),
            after_break=1,
            status="full_order",
        ),
    ]
    s = summary(rows, 2)
    assert s["first_break"] == 1 and s["valid"] == 0 and s["best_m"] is None
