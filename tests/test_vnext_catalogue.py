import pytest, math, mpmath as mp
from arbacc.core import Context, AlgoState, get
from arbacc.precision import get_backend
from arbacc.core.stream import partial_value
from tests.reference.catalogue import CAT, synthetic_value
from arbacc.series._benchmark70_data import CASES
from tests.reference.inputs import independent_reference, independent_term


@pytest.mark.parametrize("case", list(CASES))
@pytest.mark.parametrize("backend,dps", [("mpmath", 80), ("float64", 15)])
def test_benchmark(case, backend, dps):
    c = CASES[case]
    assert c == CAT[case]
    ctx = Context(get_backend(backend), dps)
    s = get("series", "benchmark70")({"case_id": case})
    src = s.build_stream(ctx)
    for n in (0, 1, 5, 20):
        got = src.get(n)
        with mp.workdps(80):
            ref = synthetic_value(c, n) if c["source"] == "synthetic" else independent_term(c, n)
            assert abs(mp.mpf(got) - ref) < mp.mpf("1e-12" if backend == "float64" else "1e-70"), (
                case,
                n,
                got,
                ref,
            )
    with mp.workdps(80):
        ref = mp.mpf(1) if c["source"] == "synthetic" else independent_reference(c)
        assert abs(mp.mpf(s.exact_sum(ctx)) - ref) < mp.mpf(
            "1e-12" if backend == "float64" else "1e-70"
        )
    assert (getattr(src, "kind", "terms") == "sequence") == (c["source"] == "synthetic")


@pytest.mark.parametrize("backend,dps,tol", [("mpmath", 80, "1e-65"), ("float64", 15, "1e-9")])
@pytest.mark.parametrize(
    "name,params,expr",
    [
        ("homeier_jd", {}, "3+(2+3*n)/(n+1)**3"),
        ("homeier_i", {"alpha": "0.7"}, "3+(2*sin(0.7*n)+3*cos(0.7*n))/(n+1)**3"),
        (
            "homeier_k",
            {"basis_preset": "sin_cos", "alpha": "0.7"},
            "3+(2*sin(0.7*n)+3*cos(0.7*n))/(n+1)**3",
        ),
        ("homeier_k", {"basis_preset": "power_pair"}, "3+(2/(n+1)+3/(n+1)**2)/(n+1)**3"),
        ("homeier_k", {"basis_preset": "exponential_pair"}, "3+(2*0.7**n+3*0.9**n)/(n+1)**3"),
        ("homeier_h_generalized", {"angles": "0.7,1.2"}, "3+(2*sin(0.7*n)+3*cos(1.2*n))/(n+1)**3"),
        ("mosig_michalski", {}, "3+2/(n+1)**3"),
        ("czs_g", {}, "3+2/(n+1)**3"),
    ],
)
def test_model(name, params, expr, backend, dps, tol):
    ctx = Context(get_backend(backend), dps)
    src = get("series", "sequence_formula")({"expression": expr}).build_stream(ctx)
    a = get("accelerators", name)(
        {"order": 1, "omega_expression": "lambda n: 1/(n+1)**3", **params}
    )
    out = a.step(src, AlgoState(), ctx)
    assert out.extra["math_status"] == "full_order"
    assert abs(out.estimate - 3) < ctx.number(tol)


def test_csv_callable(ctx, tmp_path):
    from arbacc.series.user_sequence import CallableSequence
    from arbacc.runner.id import node_id

    file = tmp_path / "x.csv"
    file.write_text("x,om,p,q\n4,1,1,1\n3.5,0.5,2,4\n3.25,0.25,3,9\n")
    s = get("series", "sequence_csv")({"path": str(file), "column": "x", "exact_sum": ""})
    src = s.build_stream(ctx)
    assert s.exact_sum(ctx) is None and src.kind == "sequence" and src.get(1) == ctx.number("3.5")
    a = get("accelerators", "homeier_j")(
        {"order": 1, "omega_csv": str(file), "omega_column": "om", "safeguard": "0"}
    )
    assert a.step(src, AlgoState(), ctx).estimate == 3
    fn = lambda ctx, n: ctx.backend.add(
        ctx.number(3), ctx.backend.pow(ctx.number("0.5"), n, ctx.dps), ctx.dps
    )
    assert CallableSequence(fn).build_stream(ctx).get(2) == ctx.number("3.25")
    a = get("accelerators", "homeier_j")(
        {
            "order": 1,
            "omega_callable": lambda ctx, n, beta: ctx.backend.pow(ctx.number("0.5"), n, ctx.dps),
            "safeguard": "0",
        }
    )
    assert a.step(src, AlgoState(), ctx).estimate == 3
    p = {"path": str(file), "column": "x"}
    before = node_id("series", "sequence_csv", p)
    file.write_text("x\n5\n")
    assert before != node_id("series", "sequence_csv", p)


def test_czs_specializations(ctx):
    src = get("series", "sequence_formula")({"expression": "3+1/(n+1)+2/(n+2)**2"}).build_stream(
        ctx
    )
    for step, name in [("0", "levin"), ("1", "weniger")]:
        a = get("accelerators", "czs_g")({"order": 3, "q_step": step, "beta": "2"})
        b = get("accelerators", name)({"order": 3, "beta": "2"})
        assert abs(
            a.step(src, AlgoState(), ctx).estimate - b.step(src, AlgoState(), ctx).estimate
        ) < ctx.number("1e-40")


def test_float64_fixed():
    b = get_backend("float64")
    ctx = Context(b, 15)
    assert type(ctx.number("0.1")) is float
    assert b.add(1.0, 2.0**-53, 15) == 1.0
    with pytest.raises(ValueError):
        Context(b, 30)


def test_shadow_stop_full_trajectory():
    from arbacc.runner.plan import build_plan
    from arbac_research.runner import _worker_one

    cfg = {
        "precision": {"backend": "float64", "dps": 15},
        "series": [{"type": "sequence_formula", "params": {"expression": "3", "exact_sum": "3"}}],
        "accelerators": [
            {
                "type": "levin",
                "params": {"order": 0},
                "n_max": 60,
                "shadow_stop": True,
                "online_smoothing": {"type": "trailing_mean", "window": 3},
                "jump_detection": {"window": 3, "factor": "10"},
            }
        ],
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
    assert not plan["errors"]
    rows = _worker_one(plan["accel"][0])
    assert max(r["n_used"] for r in rows if r["row_type"] == "accel") == 60
    assert any(
        r.get("event_type") == "shadow_stop"
        and "envelope" in r["event_message"]
        and r["n_used"] < 60
        for r in rows
    )


def test_jump_and_smoothing(ctx):
    from arbacc.core.online_diagnostics import OnlineDiagnostics

    d = OnlineDiagnostics(
        ctx, {"type": "trailing_median", "window": 3}, {"window": 3, "factor": "10"}
    )
    for i, x in enumerate([1, 2, 3, 4, 100, 101, 102, 103], 1):
        last = d.observe(ctx.number(x), i, True)
    assert [x["n_used"] for x in d.events] == [5]
    assert last == (ctx.number(102), True)
