#!/usr/bin/env python3
"""Stage B frozen, auditable convergence catalogue: 7*10 ordinary + 7 Rump.

Synthetic tasks give sequence VALUES S_n with independently known S=1.
Built-ins give TERMS a_n and use Arbac's analytic_sum, recalculated at 180 dps.
Rump always x=0, evaluation=backend: intentionally distinct stress group.
Precision backends are inherited from verified Stage A pilot.
"""

from __future__ import annotations
from collections import Counter
from functools import lru_cache
import math

CAT = {}


def add(group, name, source, **kw):
    if name in CAT:
        raise ValueError("duplicate " + name)
    CAT[name] = dict(
        group=group, kind=("terms" if source == "builtin" else "sequence"), source=source, **kw
    )


def synth(group, name, model, **kw):
    add(group, name, "synthetic", model=model, params=kw, truth="1", reference_kind="known_limit")


def builtin(group, name, regid, **params):
    add(
        group,
        name,
        "builtin",
        registry_id=regid,
        params=params,
        reference_kind="arbac_analytic_sum",
    )


# P: power-law errors. Builtin zeta(s) has asymptotic tail n^(1-s).
for name, p in [
    ("P_power025", ".25"),
    ("P_power050", ".5"),
    ("P_power075", ".75"),
    ("P_power150", "1.5"),
    ("P_power250", "2.5"),
]:
    synth("power", name, "power", p=p, b="2")
builtin("power", "P_zeta115", "zeta", s="1.15")
builtin("power", "P_zeta150", "zeta", s="1.5")
builtin("power", "P_zeta250", "zeta", s="2.5")
builtin("power", "P_telescoping", "one", x="1")
builtin("power", "P_rational_power", "one_third_pi_squared_m_nine", x="1")

# L: 1/log^p and 1/(log log)^p, shifted to avoid negative/zero logs.
for k, p in enumerate(["0.4", "0.7", "1", "1.4", "2"], 1):
    synth("logarithmic", f"L_invlog_{k:02d}", "invlog", p=p, b="4")
for k, p in enumerate(["0.5", "0.8", "1", "1.3", "1.8"], 1):
    synth("logarithmic", f"L_loglog_{k:02d}", "loglog", p=p, b="16")

# A: alternating signed error; builtin Taylor series with alternating terms.
for k, p in enumerate(["0.2", "0.5", "1", "1.5", "2.5"], 1):
    synth("alternating", f"A_alt_{k:02d}", "alternating", p=p, b="2")
builtin("alternating", "A_log08", "log1p", x="0.8")
builtin("alternating", "A_log099", "log1p", x="0.99")
builtin("alternating", "A_atan099", "arctan_x", x="0.99")
builtin("alternating", "A_leibniz", "pi_4", x="1")
builtin("alternating", "A_eta2", "pi_squared_twelve", x="1")

# O: damped oscillations, not necessarily simple alternation.
for k, (p, omega, phi) in enumerate(
    [
        ("0.5", "0.37", "0.21"),
        ("1", "0.91", "0.31"),
        ("1.5", "1.27", "0.13"),
        ("0.7", "1.87", "0.45"),
        ("2", "2.23", "0.18"),
    ],
    1,
):
    synth("oscillatory", f"O_wave_{k:02d}", "oscillatory", p=p, omega=omega, phi=phi, b="2")
builtin("oscillatory", "O_fourier037", "pi_minus_x_2", x="0.37")
builtin("oscillatory", "O_fourier111", "pi_minus_x_2", x="1.11")
builtin("oscillatory", "O_fourier229", "pi_minus_x_2", x="2.29")
builtin("oscillatory", "O_fourier_x093", "x", x="0.93")
builtin("oscillatory", "O_fourier_cubic", "one_twelfth_x2_pi2", x="1.33")

# E: sums of exponentials, including close roots and alternating components.
for k, (q1, q2, w) in enumerate(
    [
        ("0.2", "0.6", "0.6"),
        ("0.5", "0.85", "0.4"),
        ("0.8", "0.95", "0.5"),
        ("0.90", "0.93", "0.5"),
        ("0.95", "0.97", "0.6"),
        ("0.98", "0.985", "0.5"),
        ("0.75", "-0.7", "0.55"),
        ("-0.9", "0.91", "0.65"),
    ],
    1,
):
    synth("exponential_sums", f"E_twoexp_{k:02d}", "twoexp", q1=q1, q2=q2, w=w)
builtin("exponential_sums", "E_geometric095", "geometric", q="0.95")
builtin(
    "exponential_sums", "E_partial_fraction", "one_div_two_minus_x_multi_three_plus_x", x="1.85"
)

# M: mixtures of power, alternating, exponential, and logarithmic tails.
for k, (p, q, w, sign) in enumerate(
    [
        ("0.4", "0.8", "0.4", "0"),
        ("0.8", "0.95", "0.55", "0"),
        ("1.2", "0.99", "0.35", "0"),
        ("0.5", "0.7", "0.45", "1"),
        ("1", "0.95", "0.5", "1"),
        ("1.8", "-0.8", "0.3", "1"),
        ("0.4", "0.8", "0.8", "2"),
        ("0.9", "0.95", "0.6", "2"),
    ],
    1,
):
    synth("mixed", f"M_mix_{k:02d}", "mixed", p=p, q=q, w=w, sign=sign, b="2")
builtin("mixed", "M_fourier_first", "minus_3_div_4_or_x_minus_3_div_4", x="1.2")
builtin("mixed", "M_fourier_second", "pi_minus_3pi_4_and_pi_minus_x_minus_3pi_4", x="0.7")

# I: nonstationary but provably convergent stepwise / bounded perturbations.
for k, (model, p, block) in enumerate(
    [
        ("plateau", "0.5", 4),
        ("plateau", "1", 8),
        ("plateau", "1.5", 16),
        ("jumps", "0.4", 5),
        ("jumps", "0.8", 7),
        ("jumps", "1.5", 11),
        ("spikes", "0.5", 8),
        ("spikes", "1.2", 13),
        ("modulated", "0.4", 5),
        ("modulated", "1", 9),
    ],
    1,
):
    synth("irregular", f"I_{model}_{k:02d}", model, p=p, b="2", block=block)

# Rump x=0, no reference for 1/2/4 (exact recurrence hits pole).
for k in range(1, 8):
    add(
        "rump",
        f"R_rump{k}",
        "rump",
        registry_id=f"rump_seq{k}",
        params={"x": "0", "evaluation": "backend"},
        reference_kind=("undefined_exact_recurrence" if k in (1, 2, 4) else "known_exact_limit"),
    )

GROUPS = (
    "power",
    "logarithmic",
    "alternating",
    "oscillatory",
    "exponential_sums",
    "mixed",
    "irregular",
    "rump",
)
assert Counter(c["group"] for c in CAT.values()) == dict.fromkeys(GROUPS[:7], 10) | {"rump": 7}
assert sum(c["source"] == "builtin" for c in CAT.values()) == 19
assert sum(c["source"] == "synthetic" for c in CAT.values()) == 51


def pval(params, name, typ):
    return typ(params[name])


def synthetic_error(case, n, kind="mpmath"):
    """Return E_n where S_n=1+E_n, all E_n -> 0. Works with math or mp."""
    if n < 0:
        raise ValueError("n<0")
    c = case
    p = c["params"]
    model = c["model"]
    if kind == "mpmath":
        import mpmath as m

        f = lambda s: m.mpf(str(s))
        log = m.log
        cos = m.cos
        power = m.power
    elif kind == "float64":
        f = lambda s: float(s)
        log = math.log
        cos = math.cos
        power = math.pow
    else:
        raise ValueError(kind)
    z = f(n)
    a = f(p.get("p", "1"))
    b = f(p.get("b", "2"))
    if model == "power":
        return power(z + b, -a)
    if model == "invlog":
        return power(log(z + b), -a)
    if model == "loglog":
        return power(log(log(z + b)), -a)
    if model == "alternating":
        return (-1 if n % 2 else 1) * power(z + b, -a)
    if model == "oscillatory":
        return power(z + b, -a) * cos(f(p["omega"]) * (z + 1) + f(p["phi"]))
    if model == "twoexp":
        q = f(p["q1"])
        r = f(p["q2"])
        w = f(p["w"])
        return w * power(q, z + 1) + (f(1) - w) * power(r, z + 1)
    if model == "mixed":
        q = f(p["q"])
        w = f(p["w"])
        t = int(p["sign"])
        tail = power(z + b, -a)
        if t == 1:
            tail *= -1 if n % 2 else 1
        if t == 2:
            tail = power(log(z + f(4)), -a)
        return w * tail + (f(1) - w) * power(q, z + 1)
    if model == "plateau":
        block = int(p["block"])
        return power(f(n // block + 2), -a)
    if model == "jumps":
        block = int(p["block"])
        factor = f("0.6") if (n // block) % 2 else f("1.4")
        return power(z + b, -a) * factor
    if model == "spikes":
        block = int(p["block"])
        factor = f("2") if n % block == block - 1 else f("0.7")
        return power(z + b, -a) * factor
    if model == "modulated":
        block = int(p["block"])
        factor = f("1") + f("0.3") * cos(f(n // block) * f("2.7"))
        return power(z + b, -a) * factor
    raise ValueError("unknown synthetic model " + model)


def synthetic_value(case, n, kind="mpmath"):
    # Normalization is only applied if it does not change convergence class.
    # It gives E_0=1 for every synthetic case (known limit S=1).
    return synthetic_error(case, n, kind) / synthetic_error(case, 0, kind) + 1


def check_static():
    assert len(CAT) == 77
    assert len(set(CAT)) == 77
    for id, c in CAT.items():
        assert c["group"] in GROUPS
        if c["source"] in ("builtin", "rump"):
            assert c["registry_id"] and isinstance(c["params"], dict)
        elif c["source"] == "synthetic":
            # Limit is known by construction. Check domain and sample finiteness.
            import mpmath as mp

            with mp.workdps(80):
                vals = [synthetic_value(c, n) for n in (0, 1, 10, 100, 1000, 10000)]
                if not all(mp.isfinite(v) for v in vals):
                    raise ValueError("nonfinite " + id)
                if abs(vals[-1] - 1) >= abs(vals[0] - 1):
                    raise ValueError("no decay " + id)
                if abs(vals[0] - 2) > mp.mpf("1e-70"):
                    raise ValueError("not normalized " + id)


if __name__ == "__main__":
    check_static()
    print("CATALOGUE PASS:", len(CAT), "cases; ", dict(Counter(c["group"] for c in CAT.values())))
