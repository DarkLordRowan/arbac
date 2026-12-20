"""Rump/Muller/Kahan recurrences as sequences, with explicit arithmetic modes.

S. M. Rump, ETNA 52 (2020), 358-369 and 571-575:
https://doi.org/10.1553/etna_vol52s358
https://etna.ricam.oeaw.ac.at/vol.52.2020/pp571-575.dir/pp571-575.pdf

The unperturbed exact recurrences 1,2,4 have poles; the repeller is
only a comparison target. Backend arithmetic intentionally exposes finite-precision drift.
"""

from fractions import Fraction
from arbacc.core.registry import register
from arbacc.core.series import SequenceBase

# A + outer*(B + inner*C/u_(n-1))/u_n, followed in this order even when
# algebraic simplification would change floating-point rounding.
RUMP_SPECS = {
    1: (
        Fraction(-1305),
        Fraction(-1440),
        Fraction(6496),
        -1,
        Fraction(4305920),
        1,
        Fraction(19979468800),
    ),
    2: (Fraction(3), Fraction(170), Fraction(-256), 1, Fraction(0), 1, Fraction(131072)),
    3: (Fraction(11, 2), Fraction(61, 11), Fraction(111), -1, Fraction(1130), -1, Fraction(3000)),
    4: (
        Fraction(109225, 43691),
        Fraction(10923, 4369),
        Fraction(113, 2),
        1,
        Fraction(160),
        -1,
        Fraction(1475, 2),
    ),
    5: (Fraction(4), Fraction(17, 4), Fraction(108), -1, Fraction(815), -1, Fraction(1500)),
    6: (Fraction(-6), Fraction(64), Fraction(82), -1, Fraction(1824), -1, Fraction(6048)),
    7: (Fraction(8), Fraction(-31), Fraction(3, 2), 1, Fraction(972), 1, Fraction(128)),
}


# S.M. Rump, ETNA 52 (2020), 358–369, Muller second start and
# recurrence (15), Table 4. IDs 9–13 vary only the initial data.
# https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf
RUMP_SPECS[8] = (Fraction(2), Fraction(-4), *RUMP_SPECS[3][2:])
for _i, _x in enumerate(map(Fraction, ("-288", "-1/2", "-3/16", "9/16", "64")), 9):
    RUMP_SPECS[_i] = (_x, 40 - 144 / _x, *RUMP_SPECS[6][2:])
# Local control with roots 12,4,1. x_n=(4**(n+1)+1)/(4**n+1).
RUMP_SPECS[14] = (Fraction(5, 2), Fraction(17, 5), Fraction(17), -1, Fraction(64), -1, Fraction(48))


class UndefinedRecurrence(ArithmeticError):
    """The requested recurrence step divides by zero or an unresolved zero ball."""


# Repeller beta is a mathematical fixed point. For cases 1/2/4 the exact
# orbit terminates at a division-by-zero pole, so beta is only a benchmark.
# Original recurrence coefficients in RUMP_SPECS are intentionally unchanged.
RUMP_TRUE_LIMIT_CASES = frozenset((3, 5, 6, 7, *range(8, 15)))
RUMP_EXACT_POLES = {1: 7, 2: 7, 4: 17}  # first UNDEFINED x_n; x_{n-1}=0
RUMP_REPELLER_FORMULAS = {
    1: "928*(1+sqrt(6))",
    2: "middle real root of t^3+256*t^2-131072=0 (between -24 and -23)",
    3: "6",
    4: "-5",
    5: "5",
    6: "36",
    7: "(-61-sqrt(3657))/4",
}
RUMP_ATTRACTOR_FORMULAS = {
    1: "4640",
    2: "most negative root of t^3+256*t^2-131072=0 (between -255 and -253)",
    3: "100",
    4: "59",
    5: "100",
    6: "42",
    7: "32",
}


for _i in range(8, 15):
    RUMP_REPELLER_FORMULAS[_i] = "6" if _i == 8 else "4" if _i == 14 else "36"
    RUMP_ATTRACTOR_FORMULAS[_i] = "100" if _i == 8 else "12" if _i == 14 else "42"
RUMP_GAMMA_FORMULAS = {
    1: "928*(1-sqrt(6))",
    2: "positive root of t^3+256*t^2-131072",
    3: "5",
    4: "2.5",
    5: "3",
    6: "4",
    7: "(-61+sqrt(3657))/4",
    8: "5",
    **{j: "4" for j in range(9, 14)},
    14: "1",
}


def _rump2_cubic_root(ctx, guess):
    """Newton root, solely in the precision backend, no float/decimal oracle.

    χ(t) = t^3+256*t^2-131072. Seeds -24/-254 select beta/alpha.
    Number of iterations exceeds the quadratic-convergence requirement
    for normal scientific precision. Convergence is checked explicitly.
    """
    b, d = ctx.backend, ctx.dps
    x = ctx.number(guess)
    # A few guard digits compensate for roundoff in the Newton update.
    tolerance = ctx.number("1e-" + str(max(4, int(d) - 4)))
    c3, c256, c512, c131072 = (ctx.number(v) for v in (3, 256, 512, 131072))
    for _ in range(max(16, int(d).bit_length() + 8)):
        x2 = b.mul(x, x, d)
        fx = b.sub(b.add(b.mul(x2, x, d), b.mul(c256, x2, d), d), c131072, d)
        dfx = b.add(b.mul(c3, x2, d), b.mul(c512, x, d), d)
        if b.sign(dfx, d) == 0:
            raise ArithmeticError("Rump #2 cubic derivative vanished")
        new = b.sub(x, b.div(fx, dfx, d), d)
        step = b.abs_val(b.sub(new, x, d), d)
        if b.sign(b.sub(step, tolerance, d), d) < 0:
            return new
        x = new
    raise ArithmeticError("Rump #2 cubic root did not converge at this precision")


class RumpSequence(SequenceBase):
    PARAM_SPEC = {
        "x": {
            "type": "str",
            "default": "0",
            "short": "x",
            "hint": "Perturbation of the first initial value",
        },
        "evaluation": {
            "type": "enum",
            "values": ["backend", "backend_shared", "exact"],
            "default": "backend",
            "short": "ev",
        },
        "reference_mode": {
            "type": "enum",
            "values": ["auto", "true_limit", "repeller", "none"],
            "default": "auto",
            "short": "ref",
            "hint": "auto: true limit if exists; otherwise repeller benchmark",
        },
    }

    def __init__(self, params, **kwargs):
        super().__init__(params, **kwargs)
        self.offset = Fraction(self.params.get("x", "0"))
        self.evaluation = self.params.get("evaluation", "backend")
        if self.evaluation not in ("backend", "backend_shared", "exact"):
            raise ValueError("evaluation must be backend or exact")
        self.reference_mode = self.params.get("reference_mode", "auto")
        if self.reference_mode not in ("auto", "true_limit", "repeller", "none"):
            raise ValueError("reference_mode must be auto, true_limit, repeller, or none")

    @property
    def true_limit_exists(self):
        """Known theorem for the UNPERTURBED exact rational initial values."""
        return self.offset == 0 and self.index in RUMP_TRUE_LIMIT_CASES

    @property
    def theoretical_pole_index(self):
        """First undefined sample in unperturbed exact arithmetic, or None."""
        return RUMP_EXACT_POLES.get(self.index) if self.offset == 0 else None

    @property
    def repeller_formula(self):
        return RUMP_REPELLER_FORMULAS[self.index]

    @property
    def attractor_formula(self):
        return RUMP_ATTRACTOR_FORMULAS[self.index]

    @property
    def reference_kind(self):
        """Explicit provenance so downstream summaries cannot mislabel beta."""
        if self._exact_sum_str is not None:
            return "user_supplied_reference_unverified"
        mode = self.reference_mode
        if mode == "none":
            return "no_reference"
        if mode == "true_limit":
            return (
                "exact_arithmetic_sequence_limit"
                if self.true_limit_exists
                else "unavailable_true_limit"
            )
        if mode == "repeller":
            if self.true_limit_exists:
                return "exact_arithmetic_sequence_limit"
            return (
                "theoretical_repeller_surrogate_no_true_limit"
                if self.offset == 0
                else "theoretical_repeller_surrogate_perturbed"
            )
        # Default auto: perturbations do not get an invented true limit.
        if self.offset:
            return "unavailable_perturbed_sequence"
        return (
            "exact_arithmetic_sequence_limit"
            if self.true_limit_exists
            else "theoretical_repeller_surrogate_no_true_limit"
        )

    @property
    def reference_is_true_limit(self):
        """Whether SeriesBase.exact_sum() is a validated mathematical limit."""
        return (
            self._exact_sum_str is None and self.true_limit_exists and self.reference_mode != "none"
        )

    @property
    def gamma_formula(self):
        return RUMP_GAMMA_FORMULAS[self.index]

    def fixed_points(self, ctx):
        """Both nonattracting roots and the attractor. Beta may be a surrogate."""
        return dict(
            alpha=self.theoretical_attractor(ctx),
            beta=self.theoretical_repeller(ctx),
            gamma=self.theoretical_gamma(ctx),
        )

    def theoretical_gamma(self, ctx):
        if self.index == 2:
            return _rump2_cubic_root(ctx, "22")
        if self.index in (1, 7):
            # Product beta*gamma avoids cancellation for R7.
            return ctx.backend.div(
                ctx.number(-4305920 if self.index == 1 else 4),
                self.theoretical_repeller(ctx),
                ctx.dps,
            )
        return ctx.number(self.gamma_formula)

    def theoretical_repeller(self, ctx):
        if self.index >= 8:
            return ctx.number(self.repeller_formula)
        b, d = ctx.backend, ctx.dps
        if self.index == 1:
            sq = b.pow(ctx.number(6), ctx.number("0.5"), d)
            return b.mul(ctx.number(928), b.add(ctx.number(1), sq, d), d)
        if self.index == 2:
            return _rump2_cubic_root(ctx, "-24")
        if self.index in (3, 4, 5, 6):
            return ctx.number({3: 6, 4: -5, 5: 5, 6: 36}[self.index])
        sq = b.pow(ctx.number(3657), ctx.number("0.5"), d)
        return b.div(b.sub(ctx.number(-61), sq, d), ctx.number(4), d)

    def theoretical_attractor(self, ctx):
        if self.index >= 8:
            return ctx.number(self.attractor_formula)
        if self.index == 2:
            return _rump2_cubic_root(ctx, "-254")
        return ctx.number({1: 4640, 3: 100, 4: 59, 5: 100, 6: 42, 7: 32}[self.index])

    def true_limit(self, ctx):
        """Mathematical exact-orbit limit, never a finite-precision attractor."""
        return self.theoretical_repeller(ctx) if self.true_limit_exists else None

    @staticmethod
    def _number(value, ctx):
        return ctx.backend.div(ctx.number(value.numerator), ctx.number(value.denominator), ctx.dps)

    # each numeric Rump stream owns an independent
    # mpmath context. The GLOBAL mp context is not thread safe under PyQt.
    # No guard digits: mpmath precision is exactly ctx.dps, as before.
    def _isolated_mpmath_step(self, n, state, ctx):
        import mpmath as _mpmath

        local = state.get("rump_v5_mp_context")
        if local is None:
            local = _mpmath.mp.clone()
            local.dps = int(ctx.dps)
            rounding = {
                "nearest": "n",
                "floor": "f",
                "ceiling": "c",
                "toward_zero": "d",
                "away_from_zero": "u",
            }
            if getattr(ctx, "rounding", "nearest") not in rounding:
                raise ValueError("unsupported Rump rounding mode")
            local.rounding = rounding[getattr(ctx, "rounding", "nearest")]
            state["rump_v5_mp_context"] = local
            state["rump_v5_values"] = []
        elif local.dps != int(ctx.dps):
            raise ValueError("Rump precision changed within one stream")

        history = state["rump_v5_values"]
        if len(history) != n:
            raise AssertionError("Rump sequence requested out of order")

        def fraction(value):
            # Convert rational coefficients without binary64 intermediates.
            return local.mpf(value.numerator) / local.mpf(value.denominator)

        u0, u1, a, outer, b, inner, c = RUMP_SPECS[self.index]
        if n == 0:
            value = fraction(u0 + self.offset)
        elif n == 1:
            value = fraction(u1)
        else:
            left, right = history[-2:]
            if left == 0 or right == 0:
                raise UndefinedRecurrence(f"rump_seq{self.index}: zero denominator at index {n}")
            inverse = fraction(c) / left
            middle = fraction(b) + inverse if inner == 1 else fraction(b) - inverse
            quotient = middle / right
            value = fraction(a) + quotient if outer == 1 else fraction(a) - quotient

        if not local.isfinite(value):
            raise UndefinedRecurrence(f"rump_seq{self.index}: non-finite at {n}")
        history.append(value)
        # The local-context mpf carries its precision with its class. Return
        # it unchanged so series and accelerated calculations see same value.
        return value

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        u0, u1, a, outer, b, inner, c = RUMP_SPECS[self.index]
        if self.evaluation == "backend" and getattr(ctx.backend, "name", "") == "mpmath":
            return self._isolated_mpmath_step(n, state, ctx)
        if self.evaluation == "exact":
            exact = state.setdefault("exact_values", [])
            if n == 0:
                value = u0 + self.offset
            elif n == 1:
                value = u1
            else:
                left, right = exact[-2:]
                if not left or not right:
                    raise UndefinedRecurrence(f"rump_seq{self.index}: exact pole at index {n}")
                value = a + outer * (b + inner * c / left) / right
            exact.append(value)
            return self._number(value, ctx)
        if n == 0:
            return self._number(u0 + self.offset, ctx)
        if n == 1:
            return self._number(u1, ctx)
        backend, dps = ctx.backend, ctx.dps
        left, right = values[-2:]
        if backend.sign(left, dps) == 0 or backend.sign(right, dps) == 0:
            raise UndefinedRecurrence(
                f"rump_seq{self.index}: zero or unresolved denominator at index {n}"
            )
        inverse = backend.div(self._number(c, ctx), left, dps)
        middle = (backend.add if inner == 1 else backend.sub)(self._number(b, ctx), inverse, dps)
        quotient = backend.div(middle, right, dps)
        value = (backend.add if outer == 1 else backend.sub)(self._number(a, ctx), quotient, dps)
        if not backend.is_finite(value, dps):
            raise UndefinedRecurrence("Non-finite recurrence value")
        return value

    def analytic_sum(self, ctx):
        """Selected numeric reference, NOT necessarily a genuine sum/limit.

        In auto mode cases 1,2,4 yield beta as a *surrogate reference*.
        This is required for numeric benchmarking but must not be described
        as convergence to the true limit (the exact orbit has a pole).
        """
        if self.reference_mode == "none":
            return None
        if self.reference_mode == "true_limit":
            return self.true_limit(ctx)
        if self.reference_mode == "repeller":
            return self.theoretical_repeller(ctx)
        if self.offset:
            return None  # no theorem for perturbed data under auto mode
        return self.true_limit(ctx) if self.true_limit_exists else self.theoretical_repeller(ctx)


_DESCRIPTIONS = {
    "rump_seq1": (
        "u₀=-1305+x, u₁=-1440. uₙ₊₁=6496−(4305920+19979468800/uₙ₋₁)/uₙ. При x=0 точная орбита обрывается на n=7. Репеллер служит ориентиром, предела нет.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), дополнение, с. 573–574.\n"
        "https://epub.oeaw.ac.at/0xc1aa5572%200x003be109.pdf#page=3"
    ),
    "rump_seq2": (
        "u₀=3+x, u₁=170. uₙ₊₁=-256+(0+131072/uₙ₋₁)/uₙ. При x=0 точная орбита обрывается на n=7. Репеллер служит ориентиром, предела нет.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), дополнение, с. 574–575.\n"
        "https://epub.oeaw.ac.at/0xc1aa5572%200x003be109.pdf#page=4"
    ),
    "rump_seq3": (
        "u₀=11/2+x, u₁=61/11. uₙ₊₁=111−(1130−3000/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (2), PDF с. 2.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=2"
    ),
    "rump_seq4": (
        "u₀=109225/43691+x, u₁=10923/4369. uₙ₊₁=113/2+(160−1475/2/uₙ₋₁)/uₙ. При x=0 точная орбита обрывается на n=17. Репеллер служит ориентиром, предела нет.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (14), PDF с. 7.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=7"
    ),
    "rump_seq5": (
        "u₀=4+x, u₁=17/4. uₙ₊₁=108−(815−1500/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (1), PDF с. 2.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=2"
    ),
    "rump_seq6": (
        "u₀=-6+x, u₁=64. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), PDF с. 8.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=8"
    ),
    "rump_seq7": (
        "u₀=8+x, u₁=-31. uₙ₊₁=3/2+(972+128/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (17), PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq8": (
        "u₀=2+x, u₁=-4. uₙ₊₁=111−(1130−3000/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (2), второй старт, PDF с. 2.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=2"
    ),
    "rump_seq9": (
        "u₀=-288+x, u₁=81/2. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), табл. 4, PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq10": (
        "u₀=-1/2+x, u₁=328. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), табл. 4, PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq11": (
        "u₀=-3/16+x, u₁=808. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), табл. 4, PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq12": (
        "u₀=9/16+x, u₁=-216. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), табл. 4, PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq13": (
        "u₀=64+x, u₁=151/4. uₙ₊₁=82−(1824−6048/uₙ₋₁)/uₙ.\n"
        "\n"
        "S. M. Rump. ETNA 52 (2020), 358–369, (15), табл. 4, PDF с. 10.\n"
        "https://www.tuhh.de/ti3/paper/rump/Ru20a.pdf#page=10"
    ),
    "rump_seq14": (
        "u₀=5/2+x, u₁=17/5. uₙ₊₁=17−(64−48/uₙ₋₁)/uₙ. Контроль ARBAC с корнями 12, 4, 1.\n"
        "\n"
        "Определение ARBAC."
    ),
}

for _index in sorted(RUMP_SPECS):
    _name = f"rump_seq{_index}"
    _class_name = f"RumpSequence{_index}"
    _cls = type(
        _class_name,
        (RumpSequence,),
        {
            "__module__": __name__,
            "name": _name,
            "display_name": _name,
            "index": _index,
            "__doc__": _DESCRIPTIONS[_name],
        },
    )
    globals()[_class_name] = register("series", _name)(_cls)
