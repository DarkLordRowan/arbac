"""Independent rational checks and solver coverage; Arb tests require python-flint."""

from fractions import Fraction as F
import math
import pytest
import mpmath as mp
import arbacc.accelerators, arbacc.stopping
from arbacc.core import Context, AlgoState, get
from arbacc.precision import get_backend, list_backends
from arbacc.accelerators.sidi_d_m import _solve
from arbacc.accelerators._dense_solver import solve_first
from arbacc.accelerators.ford_sidi_wm_1987 import wm_approximations


class Values:
    kind = "sequence"

    def __init__(self, values, ctx):
        self.values = [number(x, ctx) for x in values]
        self.used = 0

    def get(self, i):
        self.used = max(self.used, i + 1)
        return self.values[i]

    def extend_to(self, i):
        self.used = max(self.used, i + 1)

    def __len__(self):
        return self.used


def number(x, c):
    x = F(x)
    return c.backend.div(c.number(x.numerator), c.number(x.denominator), c.dps)


def fraction_solve(A, b):
    W = [[F(x) for x in row] + [F(y)] for row, y in zip(A, b)]
    n = len(b)
    for i in range(n):
        k = next(j for j in range(i, n) if W[j][i])
        W[i], W[k] = W[k], W[i]
        v = W[i][i]
        W[i] = [x / v for x in W[i]]
        for j in range(n):
            if j != i:
                v = W[j][i]
                W[j] = [x - v * y for x, y in zip(W[j], W[i])]
    return [row[-1] for row in W]


def check(x, expected, c, digits):
    if c.backend.name == "arb":
        ref = number(expected, c)
        assert x.contains(ref), (x, ref)
    else:
        with mp.workdps(120):
            expected = mp.mpf(expected.numerator) / expected.denominator
            got = mp.mpf(c.backend.to_str(x, c.dps))
            assert abs(got - expected) <= mp.mpf(10) ** (-digits) * max(1, abs(expected)), (
                got,
                expected,
            )


@pytest.mark.parametrize("name", ["levin_l_ell", "weniger_s_ell", "weniger_m_ell"])
@pytest.mark.parametrize("ell", [-1, -4, 0.5, True])
def test_ell_domain(name, ell):
    with pytest.raises(ValueError):
        get("accelerators", name)({"ell": ell})


def rho_ref(values, alpha, column):
    # Independent indexed recurrence using exact fractions.
    cells = {(0, i): v for i, v in enumerate(values)}
    cells.update({(-1, i): F(0) for i in range(len(values) + 1)})
    for j in range(1, column + 1):
        for i in range(len(values) - j):
            cells[j, i] = cells[j - 2, i + 1] + F(j - 1 - alpha) / (
                cells[j - 1, i + 1] - cells[j - 1, i]
            )
    return cells


def osada_reference(v):
    s = [F(0)] + v
    N = len(v)
    t = [F(0)]
    for m in range(1, N - 1):
        a, b, c, d = s[m - 1 : m + 3]
        t.append(1 / ((d - c) / (d - 2 * c + b) - (c - b) / (c - 2 * b + a)) + 1)
    j = N % 2
    k = N - 2 - j
    theta = rho_ref(t, -2, k)[k, j]
    table = rho_ref(s, theta, N - j)
    estimate = table[N - j, j]
    other = table[N - 2, 1] if not j else table[N - 1, 0]
    return estimate, theta, abs(estimate - other)


@pytest.mark.parametrize("N", range(3, 11))
def test_osada_original(N):
    c = Context(get_backend("mpmath"), 100)
    v = [sum(F(1, j * j) for j in range(1, i + 1)) for i in range(1, N + 1)]
    expected, theta, gap = osada_reference(v)
    alg = get("accelerators", "osada_rho_automatic")({"tolerance": "1e-5"})
    out = alg.step(Values(v, c), AlgoState(iteration=N - 3), c)
    check(out.estimate, expected, c, 65)
    check(c.number(out.extra["theta_estimate"]), theta, c, 65)
    assert out.extra["literature_stop"] == (gap < F(1, 100000))
    assert (
        get("stopping", "osada_literature_stop")({}).should_stop(out, c)
        == out.extra["literature_stop"]
    )
    # Table 6, SF-6, absolute significant digits (rounded as in the article)
    printed = {3: 1.70, 4: 2.59, 5: 4.11, 6: 5.89, 7: 6.44, 8: 8.05, 9: 8.58, 10: 10.00}
    with mp.workdps(80):
        digits = -mp.log10(abs(mp.mpf(expected.numerator) / expected.denominator - mp.zeta(2)))
        assert abs(float(digits) - printed[N]) < 0.012


@pytest.mark.parametrize("k", range(0, 5))
@pytest.mark.parametrize("n", [0, 2])
def test_wynn_strict(k, n):
    c = Context(get_backend("mpmath"), 100)
    s = [F(i * i + 7, 3 * i + 11) + F((-1) ** i, i + 2) for i in range(15)]
    vals = s[n : n + 2 * k + 1]
    # Epsilon differs from rho: constant numerator 1.
    a = [F(0)] * (len(vals) + 1)
    b = vals
    for _ in range(2 * k):
        a, b = b, [a[i + 1] + 1 / (b[i + 1] - b[i]) for i in range(len(b) - 1)]
    out = get("accelerators", "wynn_epsilon_strict")({"order": k}).step(
        Values(s, c), AlgoState(iteration=n), c
    )
    check(out.estimate, b[0], c, 70)


@pytest.mark.parametrize(
    "name,p,v,n",
    [
        ("wynn_epsilon_strict", {"order": 1}, [1, 1, 2], 0),
        ("aitken_delta2_strict", {}, [0, 1, 3, 5], 1),
    ],
)
def test_no_substitution(name, p, v, n):
    c = Context(get_backend("mpmath"), 80)
    with pytest.raises(ArithmeticError):
        get("accelerators", name)(p).step(Values(v, c), AlgoState(iteration=n), c)


def test_bdg_published_rule():
    c = Context(get_backend("mpmath"), 80)
    v = [1, 2, 3]
    out = get("accelerators", "bdg")({"order": 1, "alpha": "0.5", "on_zero": "published"}).step(
        Values(v, c), AlgoState(), c
    )
    assert out.estimate == 2 and out.extra["published_zero_cells"] == 1
    with pytest.raises(ArithmeticError):
        get("accelerators", "bdg")({"order": 1}).step(Values(v, c), AlgoState(), c)


@pytest.mark.parametrize(
    "backend,solver",
    [("float64", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("mpmath", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("arb", s) for s in ("gauss_jordan", "qr", "svd", "auto", "arb_lu", "arb_precond")],
)
@pytest.mark.parametrize(
    "m,counts,n,alpha",
    [
        (1, [3], 0, 0),
        (2, [2, 1], 1, 0),
        (2, [1, 2], 2, 2),
        (3, [0, 2, 1], 1, 1),
        (3, [2, 2, 1], 0, 0),
        (4, [1, 1, 1, 1], 2, 3),
    ],
)
def test_sidi_all_solvers(backend, solver, m, counts, n, alpha):
    if backend not in list_backends():
        pytest.skip(backend + " unavailable")
    c = Context(get_backend(backend), 100 if backend != "float64" else 15)
    N = sum(counts)
    s = [F(0)] + [F(i * i + 7, i + 3) + F((-1) ** i, 2 * i + 1) for i in range(1, n + N + m + 3)]
    A = []
    rhs = []
    for R in range(n + 1, n + N + 2):
        row = [F(1)]
        for q, count in enumerate(counts, 1):
            delta = sum((-1) ** (q - i) * math.comb(q, i) * s[R - 1 + i] for i in range(q + 1))
            row.extend(R**q * delta / F(R + alpha) ** i for i in range(count))
        A.append(row)
        rhs.append(s[R])
    expected = fraction_solve(A, rhs)[0]
    alg = get("accelerators", "sidi_d_m")(
        {
            "order": N,
            "m": m,
            "orders": ",".join(map(str, counts)),
            "alpha": str(alpha),
            "solver": solver,
        }
    )
    out = alg.step(Values(s[1:], c), AlgoState(iteration=n), c)
    check(out.estimate, expected, c, 7 if backend == "float64" else 65)


@pytest.mark.parametrize("m", range(1, 6))
@pytest.mark.parametrize("grid", ["linear", "nonuniform"])
@pytest.mark.parametrize("L", [3, 6, 9])
def test_ford_paper_normal(m, grid, L):
    c = Context(get_backend("mpmath"), 100)
    t = [F(1, 2 + i if grid == "linear" else 2 + i * i + i) for i in range(L + 1)]
    # distinct, noninteger exponents avoided to give rational reference.
    phi = [[x ** (2 * k + 1) + x ** (3 * m + 2 + k) for x in t] for k in range(m)]
    y = [F(7) + F((-1) ** i, i + 2) for i in range(L + 1)]
    estimates = wm_approximations(
        [number(x, c) for x in y],
        [number(x, c) for x in t],
        [[number(x, c) for x in row] for row in phi],
        c,
        "0",
    )
    for p in range(1, L + 1):
        A = [[F(1)] + [phi[k % m][i] * t[i] ** (k // m) for k in range(p)] for i in range(p + 1)]
        expected = fraction_solve(A, y[: p + 1])[0]
        check(estimates[p], expected, c, 55)


def test_arb_uncertain_elimination_factor():
    if "arb" not in list_backends():
        pytest.skip("python-flint unavailable")
    from flint import arb

    c = Context(get_backend("arb"), 60)
    # x=1/(1-delta) is not constant when delta contains zero.
    A = [[arb(1), arb(1)], [arb("0 +/- 0.01"), arb(1)]]
    ans = _solve(A, [arb(1), arb(0)], c)
    assert ans.contains(number(F(100, 99), c)) and ans.contains(number(F(100, 101), c))


@pytest.mark.parametrize("rule", ["relative_published", "ratio_bound", "exact_callback"])
def test_cnct_sparse_rules(rule):
    from arbacc.accelerators.cnct_weniger import CNCTWeniger

    c = Context(get_backend("mpmath"), 100)

    class Sparse:
        kind = "terms"

        def term_at(self, i):
            return number(F(1, (i + 1) ** 2), c)

        def condensed_at(self, j):
            return number(F(2, (j + 1) ** 2), c)

    k = 4
    alg = CNCTWeniger(
        {
            "order": k,
            "condensation_rule": rule,
            "condensation_tol": "1e-45",
            "max_condensation_steps": 256,
        }
    )
    out = alg.step(Sparse(), AlgoState(), c)
    # Independent exact Van Wijngaarden coefficients for a_i=(i+1)^-2,
    # followed by explicit Weniger delta quotient.
    a = [F(2 * (-1) ** i, (i + 1) ** 2) for i in range(k + 2)]
    partial = [sum(a[: i + 1]) for i in range(k + 1)]
    w = [
        F((-1) ** j * math.comb(k, j) * math.prod(1 + j + r for r in range(k - 1))) / a[j + 1]
        for j in range(k + 1)
    ]
    expected = sum(wi * si for wi, si in zip(w, partial)) / sum(w)
    check(out.estimate, expected, c, 40 if rule != "exact_callback" else 80)
    assert out.extra["condensation_rule"] == rule
    if rule == "ratio_bound":
        assert all(x is not None for x in out.extra["conditional_tail_bounds"])


@pytest.mark.parametrize("n", [0, 1, 4])
def test_aitken_strict_formula(n):
    c = Context(get_backend("mpmath"), 100)
    s = [F(i * i + 5, 2 * i + 3) + F((-1) ** i, i + 1) for i in range(10)]
    a, b, d = s[n : n + 3]
    expected = a - (b - a) ** 2 / (d - 2 * b + a)
    out = get("accelerators", "aitken_delta2_strict")({}).step(
        Values(s, c), AlgoState(iteration=n), c
    )
    check(out.estimate, expected, c, 80)


@pytest.mark.parametrize("m", [1, 3, 7])
@pytest.mark.parametrize("k", [0, 1, 4])
@pytest.mark.parametrize("lam", ["0", "-1.5", "2.75"])
def test_wimp_1972_formula(m, k, lam):
    c = Context(get_backend("mpmath"), 100)
    s = [F(4) + F((-1) ** i, i + 3) for i in range(m)]
    w = [
        (-1) ** (r + 1) * (F(lam) + r) ** (k + m) * math.comb(m, r) / math.factorial(m)
        for r in range(1, m + 1)
    ]
    if not sum(w):
        pytest.skip("published quotient undefined")
    out = get("accelerators", "wimp_u")({"order": k, "lambda": lam}).step(
        Values(s, c), AlgoState(iteration=m - 1), c
    )
    check(out.estimate, sum(x * y for x, y in zip(w, s)) / sum(w), c, 70)


@pytest.mark.parametrize(
    "backend,solver",
    [("float64", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("mpmath", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("arb", s) for s in ("gauss_jordan", "qr", "svd", "auto", "arb_lu", "arb_precond")],
)
def test_strided_sidi_solvers(backend, solver):
    if backend not in list_backends():
        pytest.skip(backend + " unavailable")
    c = Context(get_backend(backend), 100 if backend != "float64" else 15)
    n = 2
    h = 3
    counts = [2, 1, 1]
    N = sum(counts)
    alpha = 2
    s = [F(0)] + [F(i * i + 5, i + 4) + F((-1) ** i, 2 * i + 3) for i in range(1, 30)]
    A = []
    rhs = []
    for j in range(N + 1):
        R = 1 + h * (n + j)
        row = [F(1)]
        for q, count in enumerate(counts, 1):
            delta = sum((-1) ** (q - i) * math.comb(q, i) * s[R - 1 + i] for i in range(q + 1))
            row.extend(R**q * delta / F(R + alpha) ** i for i in range(count))
        A.append(row)
        rhs.append(s[R])
    expected = fraction_solve(A, rhs)[0]
    params = {
        "order": N,
        "m": len(counts),
        "orders": ",".join(map(str, counts)),
        "alpha": str(alpha),
        "stride": h,
        "solver": solver,
        "pivot_tol": "0",
    }
    out = get("accelerators", "sidi_dm_strided")(params).step(
        Values(s[1:], c), AlgoState(iteration=n), c
    )
    check(out.estimate, expected, c, 7 if backend == "float64" else 65)


@pytest.mark.parametrize(
    "backend,solver",
    [("float64", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("mpmath", s) for s in ("gauss_jordan", "qr", "svd", "auto")]
    + [("arb", s) for s in ("gauss_jordan", "qr", "svd", "auto", "arb_lu", "arb_precond")],
)
def test_singular_system_rejected(backend, solver):
    if backend not in list_backends():
        pytest.skip(backend + " unavailable")
    c = Context(get_backend(backend), 80 if backend != "float64" else 15)
    A = [[c.number(1), c.number(2)], [c.number(1), c.number(2)]]
    rhs = [c.number(3), c.number(4)]
    with pytest.raises((ArithmeticError, ValueError, ZeroDivisionError, RuntimeError)):
        if solver == "gauss_jordan":
            _solve(A, rhs, c)
        else:
            solve_first(A, rhs, c, solver)
