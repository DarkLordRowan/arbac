import mpmath as mp
import pytest
from arbacc.core.context import Context
from arbacc.core.accelerator import AlgoState
from arbacc.precision.mpmath_backend import MpmathBackend
from arbacc.accelerators._dense_solver import solve_first
from arbacc.accelerators.richardson_geometric import RichardsonGeometric
from arbacc.accelerators.richardson_inverse_power import RichardsonInversePower
from arbacc.runner.run_accel import failure_location


class Sequence:
    kind = "sequence"

    def __init__(self, values):
        self.values = values

    def get(self, n):
        assert 0 <= n < len(self.values)
        return self.values[n]


@pytest.mark.parametrize("solver", ["qr", "svd"])
def test_square_solve(solver):
    ctx = Context(MpmathBackend(), 50)
    assert abs(solve_first([[2, 1], [1, 2]], [4, 5], ctx, solver) - 1) < mp.mpf("1e-45")


def test_rank_loss():
    with pytest.raises(ArithmeticError, match="sidi.svd.rank"):
        solve_first([[1, 1], [1, 1]], [2, 2], Context(MpmathBackend(), 50), "svd")


@pytest.mark.parametrize("method", [RichardsonGeometric, RichardsonInversePower])
def test_exact_error_model(method):
    ctx = Context(MpmathBackend(), 50)
    with mp.workdps(50):
        nodes = [
            mp.mpf("0.25") ** i if method is RichardsonGeometric else mp.mpf(1) / (i + 1)
            for i in range(3)
        ]
        stream = Sequence([3 + x + 2 * x * x for x in nodes])
        out = method({"order": 2}).step(stream, AlgoState(), ctx)
        assert abs(out.estimate - 3) < mp.mpf("1e-45")


def test_failure_site():
    try:
        raise ZeroDivisionError("test")
    except ZeroDivisionError as exc:
        info = failure_location("sample", "step", 2, exc)
    assert "test_failure_site" in info["site"]
    assert info["iteration"] == 2


@pytest.mark.parametrize("solver", ["arb_lu", "arb_precond", "auto", "qr", "svd"])
def test_ball_solution(solver):
    pytest.importorskip("flint")
    from arbacc.precision.arb_backend import ArbBackend

    ctx = Context(ArbBackend(), 50)
    x = solve_first([[2, 1], [1, 2]], [4, 5], ctx, solver)
    assert x.contains(1) and not x.contains(0)


@pytest.mark.parametrize("name", ["levin", "weniger"])
def test_unit_stride_equivalence(name):
    from arbacc.core.registry import get

    ctx = Context(MpmathBackend(), 50)
    source = Sequence([ctx.number(i) for i in (2, 5, 9, 14, 20)])
    base = get("accelerators", name)({"order": 2})
    variant = get("accelerators", name + "_strided")({"order": 2, "stride": 1})
    state = AlgoState()
    assert base.required_input(state) == variant.required_input(state)
    assert base.step(source, state, ctx).estimate == variant.step(source, state, ctx).estimate


def test_guard_survives_fallback(monkeypatch, tmp_path):
    import json
    from arbacc.core.registry import get

    monkeypatch.setenv("ARBAC_EVENT_DIR", str(tmp_path))
    ctx = Context(MpmathBackend(), 30)
    method = get("accelerators", "wynn_epsilon_fixed")({"order": 1})
    out = method.step(Sequence([1, 1, 1]), AlgoState(), ctx)
    assert out.estimate == 1
    record = json.loads(next(tmp_path.glob("*.jsonl")).read_text())
    assert record["method"] == method.name
    assert any(event[:2] == ["denominator_test", "exact_zero"] for event in record["events"])


def test_rho2_reciprocal_error():
    from arbacc.accelerators.iterated_rho2 import IteratedRho2

    with mp.workdps(50):
        ctx = Context(MpmathBackend(), 50)
        seq = Sequence([2 + mp.mpf(3) / (i + 1) for i in range(3)])
        assert abs(IteratedRho2({"order": 1}).step(seq, AlgoState(), ctx).estimate - 2) < mp.mpf(
            "1e-48"
        )


def test_second_rho_level():
    from fractions import Fraction as F
    from arbacc.accelerators.iterated_rho2 import IteratedRho2

    values = [1, 4, 9, 20, 47]

    def update(v, j):
        a, b, c = map(F, v)
        return b + F(2 * j, 2 * j - 1) * (c - b) * (b - a) / (2 * b - a - c)

    first = [update(values[i : i + 3], 1) for i in range(3)]
    exact = update(first, 2)
    with mp.workdps(50):
        out = IteratedRho2({"order": 2}).step(
            Sequence(values), AlgoState(), Context(MpmathBackend(), 50)
        )
        assert abs(out.estimate - exact.numerator / mp.mpf(exact.denominator)) < mp.mpf("1e-47")


@pytest.mark.parametrize(
    "name", ["sidi_d_m", "sidi_dm_strided", "levin_power_remainder", "weniger_fractional_factorial"]
)
@pytest.mark.parametrize("backend", ["arb", "mpmath"])
def test_auto_solver_step(name, backend):
    from arbacc.core.registry import get

    if backend == "arb":
        pytest.importorskip("flint")
        from arbacc.precision.arb_backend import ArbBackend

        ctx = Context(ArbBackend(), 50)
    else:
        ctx = Context(MpmathBackend(), 50)
    method = get("accelerators", name)({"order": 2, "solver": "auto"})
    state = AlgoState()
    seq = Sequence([ctx.number(i * i + 2 * i + 4) for i in range(method.required_input(state))])
    out = method.step(seq, state, ctx)
    assert ctx.backend.is_finite(out.estimate, ctx.dps)
