import pytest
from arbacc.core import get, AlgoState, Context
from arbacc.precision import get_backend
from arbacc.core.numeric_expression import numeric_expression
from arbacc.runner.run_accel import run_accelerator


@pytest.fixture
def context():
    return Context(get_backend("mpmath"), 80)


def sequence(ctx, expr):
    return get("series", "sequence_formula")({"expression": expr}).build_stream(ctx)


@pytest.mark.parametrize(
    "method,params,expr",
    [
        ("homeier_f", {"grid_expression": "4+n*n", "order": 2}, "3+1/(4+n*n)+2/(4+n*n)/(5+n*n)"),
        ("homeier_pj", {"p": 2, "order": 2}, "3+1/(n+1)"),
        (
            "homeier_j",
            {"delta_expression": "1/((n+beta+k)*(n+beta+k+1))", "order": 2, "safeguard": "0"},
            "3+1/(n+1)",
        ),
        ("homeier_h", {"alpha": "0.7", "order": 2}, "3+cos(0.7*n)+cos(0.7*n)/(n+1)"),
    ],
)
def test_external_omega_model(method, params, expr, context):
    # F degree 1 in reciprocal factorial terms for order 2: constant + 1/x;
    # replace model with precisely annihilated one, rather than assume higher order exactness.
    if method == "homeier_f":
        expr = "3+1/(4+n*n)"
    # constant omega with J or F makes denominator zero (annihilates constants).
    # Use omega = 1/(n+1)^2 for J/pJ, 1/x^2 for F, and damped oscillatory model for H.
    if method == "homeier_f":
        omega = "1/(4+n*n)**2"
        expr = "3+(2+1/(4+n*n))/(4+n*n)**2"
    elif method in ("homeier_j", "homeier_pj"):
        omega = "1/(n+1)**2"
        expr = "3+(2+1/(n+1))/(n+1)**2"
    else:
        omega = "1/(n+1)"
        expr = "3+(cos(0.7*n)+cos(0.7*n)/(n+1))/(n+1)"
    src = sequence(context, expr)
    a = get("accelerators", method)({**params, "omega_expression": omega})
    state = AlgoState()
    for _ in range(3):
        need = a.required_input(state)
        src.extend_to(need - 1)
        state = a.step(src, state, context)
        assert len(src) == need
        assert abs(state.estimate - 3) < context.number("1e-65")
        assert state.extra["math_status"] == "full_order"


def test_external_values(context):
    src = get("series", "sequence_values")(
        {
            "values": "4,3.25,3.1111111111111111111111111111111111111111111111111111111111111111111111111111111"
        }
    ).build_stream(context)
    a = get("accelerators", "homeier_j")(
        {
            "order": 1,
            "omega_values": "1,0.25,0.1111111111111111111111111111111111111111111111111111111111111111111111111111111",
            "safeguard": "0",
        }
    )
    assert a.required_input(AlgoState()) == 2
    assert a.step(src, AlgoState(), context).estimate == 3
    with pytest.raises(ArithmeticError):
        get("accelerators", "homeier_j")({"order": 1, "omega_values": "0,1"}).step(
            src, AlgoState(), context
        )
    with pytest.raises(ValueError):
        get("accelerators", "homeier_j")({"omega_expression": "1", "omega_values": "1,2"})


def test_expression_no_python_execution(context):
    for expr in ('__import__("os")', "(1).__class__", "[1][0]", "n**True"):
        with pytest.raises(ValueError):
            numeric_expression(expr, context, n=context.number(1))
    assert numeric_expression("1.000000000000000000000000000001", context) > 1


def test_fallback_not_valid(context):
    src = sequence(context, "5")
    a = get("accelerators", "homeier_pj")({"order": 2})
    state = a.step(src, AlgoState(), context)
    assert state.extra["math_status"].startswith("fallback")


def test_custom_ids_do_not_collide():
    from arbacc.runner.id import node_id

    a = node_id("series", "sequence_formula", {"expression": "1+1/(n+12345678901)"})
    b = node_id("series", "sequence_formula", {"expression": "1+1/(n+12345678902)"})
    assert a != b and "/" not in a
    a = node_id("accelerators", "homeier_j", {"order": 2, "omega_expression": "1/(n+1)"})
    b = node_id("accelerators", "homeier_j", {"order": 2, "omega_expression": "1/(n+2)"})
    assert a != b
    assert node_id("accelerators", "homeier_j", {"order": 2}) == node_id(
        "accelerators", "homeier_j", {"order": 2, "omega_expression": ""}
    )


def test_research_online_envelope(context):
    from arbacc.runner.plan import build_plan
    from arbac_research.runner import _worker_one

    cfg = {
        "precision": {"backend": "mpmath", "dps": 30},
        "series": [{"type": "sequence_formula", "params": {"expression": "3", "exact_sum": "3"}}],
        "accelerators": [{"type": "levin", "params": {"order": 0}, "n_max": 60}],
        "envelopes": [
            {
                "type": "range_band",
                "params": {
                    "run_mode": "during",
                    "used_as": "stopping_criterion",
                    "window": 3,
                    "min_history": 6,
                    "confirm": 2,
                },
            }
        ],
    }
    plan = build_plan(cfg)
    assert not plan["errors"], plan["errors"]
    assert not plan["post"]
    rows = _worker_one(plan["accel"][0])
    signals = [r for r in rows if r.get("event_type") == "envelope_signal"]
    stops = [r for r in rows if r.get("event_type") == "runner_stop"]
    assert signals and stops and "envelope" in stops[0]["event_message"], rows[-4:]
    assert signals[0]["n_used"] == stops[0]["n_used"] < 60
    assert max(r["n_used"] for r in rows if r["row_type"] == "baseline") == 60


@pytest.mark.parametrize(
    "name", ["weniger_b", "weniger_c", "weniger_lambda", "weniger_sigma", "weniger_mu"]
)
def test_weniger_published_rational_recursion(name, context):
    from fractions import Fraction as F

    # A deliberately nongeometric window, avoiding singular model denominators.
    raw = [F(3) + F(1, i + 2) + F(2, i + 3) ** 3 for i in range(12)]
    width = 3 if name in ("weniger_b", "weniger_c") else 2

    def oracle(v, n, k):
        if k == 0:
            return v[0]
        row = [oracle(v[j:], n + j, k - 1) for j in range(width + 1)]
        d0, d1 = row[1] - row[0], row[2] - row[1]
        if width == 3:
            d2 = row[3] - row[2]
            dd0 = d1 - d0
            dd1 = d2 - d1
            if name == "weniger_b":
                return row[0] + d0**3 * dd1 / (d0**2 * dd1 - d1**2 * dd0)
            return row[2] + d1**2 * d2 * dd1 / (d1**2 * dd1 - d2**2 * dd0)
        t = F(7) + n + {"weniger_lambda": 0, "weniger_sigma": 1, "weniger_mu": -1}[name] * (k - 1)
        return row[1] - t * d0 * d1 / ((t + 1) * d1 - t * d0)

    parameter = {"weniger_lambda": "beta", "weniger_sigma": "alpha", "weniger_mu": "zeta"}.get(
        name, "beta"
    )
    a = get("accelerators", name)({"order": 2, parameter: "7"})
    src = get("series", "sequence_values")(
        {
            "values": ",".join(
                context.backend.to_str(
                    context.backend.div(
                        context.number(x.numerator), context.number(x.denominator), context.dps
                    ),
                    context.dps,
                )
                for x in raw
            )
        }
    ).build_stream(context)
    for n in range(3):
        value = a.step(src, AlgoState(iteration=n), context).estimate
        expected = oracle(raw[n:], n, 2)
        target = context.backend.div(
            context.number(expected.numerator), context.number(expected.denominator), context.dps
        )
        assert abs(value - target) < context.number("1e-55")


@pytest.mark.parametrize("name", ["levin_l_ell", "weniger_s_ell", "weniger_m_ell"])
@pytest.mark.parametrize("ell", [0, 1, 3])
def test_weniger_published_ell_weights(name, ell, context):
    from fractions import Fraction as F
    from math import comb

    k = 2
    shift = F(7)
    raw = [F(2) + F(1, i + 2) + F(1, i + 5) ** 2 for i in range(8)]

    def rising(x, r):
        if r < 0:
            return 1 / rising(x + r, -r)
        p = F(1)
        for j in range(r):
            p *= x + j
        return p

    weights = []
    for j in range(k + 1):
        x = shift + j
        degree = k - ell - 1
        w = (
            x**degree
            if name == "levin_l_ell"
            else rising(((-x) if name == "weniger_m_ell" else x) + ell, degree)
        )
        weights.append(F((-1) ** j * comb(k, j)) * w / (raw[j + 1] - raw[j]))
    expected = sum(w * raw[j] for j, w in enumerate(weights)) / sum(weights)

    def cv(x):
        return context.backend.to_str(
            context.backend.div(
                context.number(x.numerator), context.number(x.denominator), context.dps
            ),
            context.dps,
        )

    src = get("series", "sequence_values")({"values": ",".join(cv(x) for x in raw)}).build_stream(
        context
    )
    a = get("accelerators", name)(
        {"order": k, "ell": ell, "beta": "7", "gamma": "7", "remainder": "next"}
    )
    assert abs(
        a.step(src, AlgoState(), context).estimate - context.number(cv(expected))
    ) < context.number("1e-65")


def test_f_grid_values(context):
    src = sequence(context, "3+(2+1/(4+n*n))/(4+n*n)**2")
    a = get("accelerators", "homeier_f")(
        {"order": 2, "omega_expression": "1/(4+n*n)**2", "grid_values": "4,5,8,13,20,29"}
    )
    assert abs(a.step(src, AlgoState(), context).estimate - 3) < context.number("1e-65")
    with pytest.raises(ValueError):
        get("accelerators", "homeier_f")({"grid_values": "4,5", "grid_expression": "4+n"})
