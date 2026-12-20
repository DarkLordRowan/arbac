"""Independent special cases, right-edge, causal filter, signal and return checks."""

import math
import mpmath as mp
import pytest
import arbacc.accelerators, arbacc.series, arbacc.envelopes, arbacc.stopping
from arbacc.precision import get_backend
from arbacc.core.context import Context
from arbacc.core.accelerator import AlgoState
from arbacc.core.registry import get
from arbacc.core.prefix import PrefixGuard, band
from arbacc.core.consensus import consensus
from arbacc.core.online_diagnostics import OnlineDiagnostics
from arbacc.runner.run_accel import run_accelerator


@pytest.fixture(params=[("float64", 15), ("binary32", 7), ("mpmath", 30), ("arb", 30)])
def c(request):
    name, d = request.param
    if name == "arb":
        pytest.importorskip("flint")
    return Context(get_backend(name), d)


class Source:
    kind = "sequence"

    def __init__(self, x):
        self.x = x
        self.n = 0

    def __len__(self):
        return self.n

    def extend_to(self, n):
        assert self.n <= n + 1 <= len(self.x)
        self.n = n + 1

    def get(self, n):
        assert 0 <= n < self.n
        return self.x[n]


def trial(c, name, p, x):
    a = get("accelerators", name)(p)
    s = Source([c.number(y) for y in x])
    st = AlgoState()
    assert a.required_input(st) == len(x)
    s.extend_to(len(x) - 1)
    return a.step(s, st, c)


@pytest.mark.parametrize(
    "name,p,x,answer",
    [
        ("geometric_elimination", {"order": 2, "ratio": "2"}, [9, 17, 45], 5),
        ("geometric_elimination", {"order": 1, "ratio": "-2"}, [3, -3], 1),
        ("geometric_local", {"order": 1}, [4, 6, 10, 18, 34], 2),
        ("aitken_guarded", {"order": 1}, [5, 3, 2], 1),
        ("mobius_window", {"branch": "attracting"}, [2, 4, 8, 16], None),
        ("mobius_window", {"branch": "repelling"}, [2, 4, 8, 16], 0),
    ],
)
def test_oracles(c, name, p, x, answer):
    # For 5+2*2^n+2*4^n the samples are 9,17,45.
    st = trial(c, name, p, x)
    if answer is None:
        assert st.extra["math_status"] == "fallback_raw"
    else:
        assert st.extra["math_status"] == "full_order"
        assert abs(float(st.estimate) - answer) < 1e-4


@pytest.mark.parametrize("br,expected", [("attracting", 1), ("repelling", 0)])
def test_fractional_fixed_points(c, br, expected):
    # The independent map t -> 2 t / (1+t) has fixed points 1 and 0.
    b = c.backend
    vals = [b.div(c.number(n), c.number(n + 1), c.dps) for n in (1, 2, 4, 8)]
    t = trial(c, "mobius_window", {"branch": br}, vals)
    assert t.extra["math_status"] == "full_order"
    assert abs(float(t.estimate) - expected) < 2e-4


def test_precision_native(c):
    if c.backend.name not in ("binary32", "float64"):
        return
    tol = 3e-7 if c.dps == 7 else 5e-15
    for name, value in [("sin", 0.6), ("cos", 0.6), ("exp", 0.6), ("log", 2.0)]:
        assert (
            abs(
                float(getattr(c.backend, name)(c.number(value), c.dps)) - getattr(math, name)(value)
            )
            < tol
        )
    if c.dps == 15:
        assert abs(c.backend.zeta(3.0, 15) - 1.2020569031595942) < tol
    else:
        with pytest.raises(NotImplementedError):
            c.backend.zeta(c.number(3), 7)


def test_frozen(c):
    z = PrefixGuard(c)
    for m in range(1, 13):
        assert not z.observe(c.number(1), m)
    assert not z.observe(c.number(2), 13)
    assert not z.observe(c.number(2), 13) and z.duplicates == 1
    assert z.observe(c.number(4), 14)
    assert z.chosen.m < 13 and z.decision == 14 and float(z.chosen.value) == 1
    assert z.observe(c.number(70), 15) and z.decision == 14 and float(z.chosen.value) == 1


def test_gap_and_recovery(c):
    z = PrefixGuard(c, gap_policy="return_saved")
    for m in range(1, 8):
        z.observe(c.number(m), m)
    assert z.observe(None, 8, False) and z.reason == "failure_return"
    z = PrefixGuard(c, mode="quiet", window=3, long_window=5)
    for m in range(1, 6):
        assert not z.observe(c.number(1), m)
    assert not z.observe(None, 6, False)
    for m in range(7, 12):
        assert not z.observe(c.number(1), m)
    assert z.observe(c.number(1), 12)


def test_smoothing(c):
    q = OnlineDiagnostics(c, {"type": "hampel", "window": 3})
    for j in (1, 2, 3):
        q.observe(c.number(1), j, True)
    assert float(q.observe(c.number(100), 4, True)[0]) == 1
    assert q.events[-1]["n_used"] == 4
    q = OnlineDiagnostics(c, {"type": "ema", "alpha": "0.5"})
    q.observe(c.number(1), 1, True)
    assert float(q.observe(c.number(5), 2, True)[0]) == 3
    q.observe(None, 3, False)
    assert float(q.observe(c.number(7), 4, True)[0]) == 7


def test_envelope_prefix(c):
    e = get("envelopes", "predictive_quantile")({"window": 5})
    for m in range(1, 6):
        e.observe(c.number(m), 2 * m)
    e.observe(c.number(50), 12)
    d = e.result()
    assert d["escape_m"] == [12] and abs(d["envelope_upper"][0] - 4.6) < 1e-5
    assert d["decision_m"] == [12]
    e.observe(c.number(9), 12)
    assert e.result()["invalid"] == 1


def test_consensus_and_abstention(c):
    r = [("a", 4, c.number(5), True)] * 6 + [
        ("b", 4, c.number(2), True),
        ("c", 4, c.number(1), True),
        ("d", 3, c.number(0), True),
    ]
    assert float(consensus(r, 4)[0]) == 2
    assert consensus(r, 3)[1] == "too_few_families"
    assert (
        consensus([(str(i), 4, c.number(y), True) for i, y in enumerate([1, 1, 7, 7])], 4)[1]
        == "two_clusters"
    )


def test_right_reduction(c):
    s = trial(c, "aitken_guarded", {"order": 2}, [4, 4, 4, 3, 1])
    assert s.extra["math_status"] == "reduced_order"
    assert abs(float(s.estimate) - 5) < 1e-5


def test_band():
    assert band([1, 8, 2, 7, 4], "turning") == (2, 8)
    assert band([1, 2, 3], "turning") is None
    assert band([1, 2, 3, 3, 100], "mad") == (0, 6)
    with pytest.raises(ValueError):
        band([1], "bad")


def test_runner_shadow_and_return(c):
    class Pass:
        name = "passthrough"
        params = {}

        def required_input(self, st):
            return st.iteration + 1

        def step(self, source, st, ctx):
            a = st.with_estimate(source.get(st.iteration))
            a.extra.update(math_status="full_order")
            return a

    for shadow in (False, True):
        s = Source([c.number(v) for v in [1] * 12 + [2, 4, 7, 9]])
        r = run_accelerator(
            s, Pass(), [get("stopping", "prefix_guard")({})], "any", [], c, 16, shadow_stop=shadow
        )
        assert r.meta["prefix_guard"]["decision_m"] == 14 and r.status == "ok"
        assert r.n_used == (16 if shadow else 14)
        assert float(r.estimate) == (9 if shadow else 1)


def test_linear_log(c):
    alg = get("accelerators", "sidi_d_m")(
        {"order": 2, "m": 1, "diagnostics": "on", "solver": "auto"}
    )
    s = Source([c.number(v) for v in (1, 4, 3)])
    r = run_accelerator(s, alg, [], "any", [], c, 3)
    assert r.status == "ok" and r.meta["linear_systems"][0]["rank"] == 3
    assert "check_residual" not in c.extra


def test_family_votes(c):
    name = "family_median"
    a = get("accelerators", name)({"order": 1})
    n = a.required_input(AlgoState())
    s = trial(c, name, {"order": 1}, [1 + 2.0 ** (-j) for j in range(n)])
    assert s.extra["math_status"] == "full_order"
    assert abs(float(s.estimate) - 1) < 1e-4
    s = trial(c, name, {"order": 1}, [1] * n)
    assert s.extra["math_status"] == "fallback_raw"
    assert s.extra["r9_step"]["reason"] == "too_few_families"


def test_recovering_sidi(c):
    p = dict(order=1, m=1, solver="auto", on_exhaustion="continue")
    a = get("accelerators", "sidi_adaptive")(p)
    s = Source([c.number(x) for x in [0, 0, 1, 2]])
    st = AlgoState()
    for _ in range(2):
        s.extend_to(a.required_input(st) - 1)
        st = a.step(s, st, c)
        if st.iteration == 1:
            assert st.extra["math_status"] == "fallback_raw"
    assert st.extra["math_status"] == "full_order"
    assert "math_warning" not in st.extra


def test_unique_policies():
    from arbacc.runner.plan import build_plan
    from pathlib import Path
    import json

    root = Path(__file__).resolve().parents[1]
    d = build_plan(json.loads((root / "examples/r9_demo.json").read_text(encoding="utf8")))
    assert len(set(m["task_id"] for m in d["accel"])) == len(d["accel"]) == 6


@pytest.mark.parametrize("branch,value", [("attracting", 6), ("repelling", 2)])
def test_pole_zero_fit(c, branch, value):
    # g(t)=8-12/t, so 4 -> 5 -> 5.6 and the roots are 2,6.
    t = trial(c, "mobius_window", dict(branch=branch, model="reciprocal"), [4, 5, "5.6"])
    assert t.extra["math_status"] == "full_order"
    assert abs(float(t.estimate) - value) < 2e-5


@pytest.mark.parametrize("nodes", [[0, 5, 7], [2, 2, 2], [5, 4, 4], [1, 2, 1]])
def test_pole_zero_refuses(c, nodes):
    t = trial(c, "mobius_window", dict(model="reciprocal"), nodes)
    assert t.extra["math_status"] == "fallback_raw"
    assert "reciprocal." in t.extra["math_warning"]


def test_turn_waits_and_freezes(c):
    decisions = []
    q = PrefixGuard(
        c,
        arm="source_turn",
        mode="quiet",
        window=3,
        long_window=5,
        confirm=2,
        rtol="1e-5",
        atol="0",
    )
    # Input differences decrease 6,3,1 then increase 2,4,9.
    for i, x in enumerate([1, 7, 10, 11, 13, 17, 26, 40, 59, 80, 100, 130, 165], 1):
        if q.observe(c.number(7), i, original=c.number(x)):
            decisions.append(i)
    assert q.armed_at == 7 and q.decision == 12 and decisions == [12, 13]
    assert q.chosen.m == 12
    assert q.observe(c.number(501), 14, original=c.number(511))
    assert q.chosen.m == 12 and float(q.chosen.value) == 7.0


def test_turn_requires_a_decline(c):
    q = PrefixGuard(c, arm="source_turn", mode="quiet")
    for i in range(18):
        assert not q.observe(c.number(2), i + 1, original=c.number(2**i))
    assert q.armed_at is None and q.chosen is None
