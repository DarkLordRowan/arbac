"""Проверки работы GNU MPFR в штатном пути ARBAC."""
import json
from pathlib import Path

import gmpy2 as g
import pytest

from arbacc.accelerators._dense_solver import solve_first
from arbacc.core import Context
from arbacc.precision import get_backend
from arbacc.precision.mpfr_backend import bits
from arbacc.runner import build_plan
from arbacc.runner.execute import execute_accel


@pytest.fixture(autouse=True)
def local_arithmetic():
    with g.context(g.get_context()):
        yield


@pytest.mark.parametrize("p,b", [(7, 24), (15, 50), (30, 100), (60, 200), (100, 333)])
def test_bits(p, b):
    assert bits(p) == b
    with pytest.raises(ValueError):
        bits(0)


@pytest.mark.parametrize("mode", get_backend("mpfr").SUPPORTED_ROUNDING)
def test_rounding_and_storage(mode):
    ctx = Context(get_backend("mpfr"), 60, mode)
    for sign in (-1, 1):
        x = ctx.number(sign) / ctx.number(3)
        assert isinstance(x, g.mpfr) and x.precision == 200
        assert ctx.backend.from_str(ctx.backend.to_str(x, 60), 60) == x
        if mode != "nearest":
            above = mode == "ceiling" or (mode == "toward_zero" and sign < 0) or (
                mode == "away_from_zero" and sign > 0
            )
            assert (g.mpq(x) > g.mpq(sign, 3)) == above
    with pytest.raises(ZeroDivisionError):
        ctx.number(1) / ctx.number(0)


@pytest.mark.parametrize("solver", ["auto", "qr", "svd", "tsvd", "scaled_qr", "scaled_svd", "scaled_tsvd"])
def test_dense(solver):
    ctx = Context(get_backend("mpfr"), 60)
    ctx.extra["check_residual"] = True
    a = ctx.number
    x = solve_first([[a(2), a(1)], [a(1), a(3)]], [a(4), a(7)], ctx, solver)
    assert isinstance(x, g.mpfr) and abs(x - 1) < a("1e-57")
    assert ctx.extra["dense"]["factorization"] == "mpmath"
    assert ctx.extra["dense"]["eta"] < a("1e-57")


def test_runner(tmp_path):
    config = json.loads((Path(__file__).parents[1] / "examples/mpfr.json").read_text())
    task = build_plan(config)["accel"][0]
    g.get_context().precision = 87
    result = execute_accel(task, tmp_path)
    assert g.get_context().precision == 87
    assert result["status"] == "ok", result


def test_distinct_outputs():
    config = json.loads((Path(__file__).parents[1] / "examples/mpfr.json").read_text())
    old = build_plan(config)["accel"][0]["task_id"]
    config["precision"]["rounding"] = ["nearest", "floor", "ceiling"]
    tasks = build_plan(config)["accel"]
    assert old == tasks[0]["task_id"]
    assert len({t["task_id"] for t in tasks}) == 3
    config["precision"].update(rounding="rad", dps=0)
    assert len(build_plan(config)["errors"]) >= 2


@pytest.mark.parametrize("p", [30, 60, 100])
def test_muller_backend_matches_direct_mpfr(p):
    """Сравнить каждый член штатной рекурсии с записью формулы в gmpy2."""
    from arbacc.core import get

    ctx = Context(get_backend("mpfr"), p)
    stream = get("series", "rump_seq3")({"evaluation": "backend"}).build_stream(ctx)
    a, b = g.mpfr(g.mpq(11, 2)), g.mpfr(g.mpq(61, 11))
    assert stream.get(0) == a and stream.get(1) == b
    for i in range(2, 300):
        a, b = b, g.mpfr(111) - (g.mpfr(1130) - g.mpfr(3000) / a) / b
        assert stream.get(i) == b, i
