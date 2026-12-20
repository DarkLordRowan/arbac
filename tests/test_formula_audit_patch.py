import re
import pytest
import arbacc.accelerators
from arbacc.runner.id import node_id
from arbacc.core import Context, AlgoState, get
from arbacc.precision import get_backend
from arbacc.runner.run_accel import valid_estimate


class Source:
    kind = "sequence"

    def __init__(self, values, ctx):
        self.v = [ctx.number(x) for x in values]

    def get(self, n):
        return self.v[n]

    def extend_to(self, n):
        self.get(n)

    def __len__(self):
        return len(self.v)


def test_windows_brezinski_e_path():
    p = {"order": 2, "basis": "pow:1,pow:2", "beta": "2", "pivot_rel_tol": "auto"}
    ident = node_id("accelerators", "brezinski_e", p, {"backend": "arb", "dps": 30})
    assert re.fullmatch(r"[A-Za-z0-9_.-]+", ident) and len(ident) <= 120
    assert ident == node_id("accelerators", "brezinski_e", p, {"backend": "arb", "dps": 30})
    assert ident != node_id(
        "accelerators", "brezinski_e", {**p, "basis": "pow:1,pow:3"}, {"backend": "arb", "dps": 30}
    )


def test_windows_custom_long_path():
    ident = node_id(
        "series", "sequence_formula", {"expression": "1+" + "1" * 200, "exact_sum": "1"}
    )
    assert len(ident) <= 120 and re.fullmatch(r"[A-Za-z0-9_.-]+", ident)


@pytest.mark.parametrize(
    "method,params,values,n",
    [
        ("overholt", {"order": 2}, ["1", "2", "3", "4", "5", "6"], 0),
        ("lubkin_w", {"order": 1}, ["1", "2", "3", "4", "5", "6"], 0),
        ("ford_sidi", {"order": 2, "remainder": "next"}, ["1"] * 10, 0),
        ("aitken_backtracking", {}, ["0", "1", "3", "5"], 1),
        ("chang_wynn", {"order": 2}, ["1"] * 10, 0),
    ],
)
def test_singular_fallback_not_full(method, params, values, n):
    ctx = Context(get_backend("mpmath"), 50)
    a = get("accelerators", method)(params)
    result = a.step(Source(values, ctx), AlgoState(iteration=n), ctx)
    assert result.extra["math_status"].startswith("fallback")
    assert not valid_estimate(result)
