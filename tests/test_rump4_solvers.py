import pytest
from arbacc.accelerators._dense_solver import solve_first
from arbacc.accelerators.sidi_adaptive import AdaptiveSidi
from arbacc.accelerators.sidi_d_m import SidiDM
from arbacc.accelerators._median3 import Median3
from arbacc.core.accelerator import AlgoState
from arbacc.core.context import Context
from arbacc.precision import get_backend


@pytest.fixture(params=[("binary32", 7), ("float64", 15), ("mpmath", 30), ("mpmath", 100)])
def ctx(request):
    name, d = request.param
    return Context(get_backend(name), d)


@pytest.mark.parametrize("solver", ["qr", "scaled_qr", "svd", "scaled_svd", "tsvd", "scaled_tsvd"])
def test_solvers(ctx, solver):
    import mpmath

    before = mpmath.mp.prec
    x = solve_first([[1, 2], [3, 4]], [5, 11], ctx, solver)
    assert type(x) == type(ctx.number(1))
    assert abs(x - 1) < ctx.number("1e-" + str(ctx.dps - 3))
    if solver.startswith("scaled_"):
        x = solve_first([[1, 20000], [3, 40000]], [20001, 40003], ctx, solver)
        assert abs(x - 1) < ctx.number("0.1")
    if "tsvd" in solver:
        x = solve_first([[1, 1], [1, 1]], [2, 2], ctx, solver)
        assert ctx.extra["dense"]["rank"] == 1 and abs(x - 1) < ctx.number("1e-4")
    else:
        with pytest.raises(ArithmeticError):
            solve_first([[1, 1], [1, 1]], [2, 2], ctx, solver)
    with pytest.raises(ArithmeticError):
        solve_first([[0, 0], [0, 0]], [1, 2], ctx, solver)
    assert before == mpmath.mp.prec


def test_adaptation(ctx, monkeypatch):
    alg = AdaptiveSidi({"order": 4, "m": 3, "solver": "qr"})
    state = AlgoState(iteration=2)
    calls = []

    def attempt(self, src, s, c):
        calls.append(self.required_input(s))
        if self.order > 1:
            raise ArithmeticError("singular")
        return s.with_estimate(c.number(3))

    monkeypatch.setattr(SidiDM, "step", attempt)
    out = alg.step(None, state, ctx)
    assert calls == [alg.required_input(state)] * 4 and out.iteration == 3
    assert out.extra["achieved_order"] == 1 and len(out.extra["retries"]) == 3


def test_filter():
    f = Median3()
    assert [f.push(x, "full_order") for x in [2, 99, 3, 1]] == [None, None, 3, 3]
    assert f.push(0, "fallback") is None and f.push(1, "full_order") is None


def test_order_two_singular_order_one_exact(ctx):
    # A_R = R. Columns 1 and R Delta A / R coincide. Rightmost
    # order-one system at R=2,3 has unique intercept 0 and slope 1.
    class Source:
        kind = "sequence"

        def get(self, n):
            assert 0 <= n < 3
            return ctx.number(n + 1)

    result = AdaptiveSidi({"order": 2, "m": 1, "solver": "svd"}).step(Source(), AlgoState(), ctx)
    assert result.extra["achieved_order"] == 1 and abs(result.estimate) < ctx.number("1e-4")


@pytest.mark.parametrize("stride", [1, 2])
def test_joint(ctx, stride):
    from arbacc.accelerators.sidi_joint import JointSidi

    method = JointSidi(dict(order=3, m=2, stride=stride))

    class Source:
        kind = "sequence"

        def get(self, n):
            assert 0 <= n < edge
            return ctx.number(7)

    state = AlgoState()
    for _ in range(3):
        edge = method.required_input(state)
        out = method.step(Source(), state, ctx)
        assert out.iteration == state.iteration + 1
        assert abs(out.estimate - 7) < ctx.number("1e-4")
        assert out.extra["math_status"] == "regularized"
        # At R=1 the convention A_0=0 adds an independent first row.
        assert out.extra["dense"]["rank"] == (2 if state.iteration == 0 else 1)
        state = out


def test_spike_filter(ctx):
    from arbacc.accelerators._spike_filter import SpikeFilter

    filt = SpikeFilter()
    assert [filt.push(ctx.number(i), True, ctx) for i in (0, 1, 200)] == [0, 1, 1]
    assert filt.push(None, False, ctx) is None
