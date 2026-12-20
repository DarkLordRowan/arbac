"""Homeier (2000), https://arxiv.org/abs/math/0005209, equations 137–139, 150–174.
Real-valued backend implementation. K's recurrence coefficients come from
cross products of P,Q, or explicit user coefficients; scaling matters above order 1.
"""

from arbacc.core.registry import register
from arbacc.core.user_numeric import NumericInput, input_specs
from .homeier import _Homeier, HomeierF
from .direct import _partials


class StrictHomeier(_Homeier):
    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        result = super().step(source, state, ctx)
        if result.extra["math_status"].startswith("fallback"):
            raise ArithmeticError(self.name + ": singular or unavailable remainder/denominator")
        return result


class SecondDifference(StrictHomeier):
    PARAM_SPEC = {**StrictHomeier.PARAM_SPEC, **input_specs("delta")}

    def __init__(self, params=None):
        super().__init__(params)
        self.delta_input = NumericInput(self.params, "delta", "1")

    def span(self):
        """Вернуть расстояние между крайними узлами рабочего окна в шагах ряда."""
        return 2 * self.order

    def coefficients(self, index, level, ctx):
        """Коэффициенты в узле index ≥ 0 на уровне level ≥ 0. ctx задаёт арифметику."""
        raise NotImplementedError

    def reduce(self, num, den, n, ctx):
        """Преобразовать строки num и den одинаковой длины с начальным индексом n ≥ 0 в контексте
        ctx.
        """
        b, d = ctx.backend, ctx.dps
        for level in range(self.order):
            for j in range(2 * (self.order - level) - 1):
                a, c, e = self.coefficients(n + j, level, ctx)
                delta = self.delta_input.at(n + j, ctx, k=ctx.number(level), beta=self.beta(ctx))
                if b.sign(delta, d) == 0:
                    raise ArithmeticError("zero/unresolved delta")
                for row in (num, den):
                    row[j] = b.div(
                        b.add(
                            b.add(b.mul(a, row[j], d), b.mul(c, row[j + 1], d), d),
                            b.mul(e, row[j + 2], d),
                            d,
                        ),
                        delta,
                        d,
                    )


@register("accelerators", "homeier_jd")
class HomeierJD(SecondDifference):
    """J с разностью второго порядка. К строкам s/ω и 1/ω применяем vᵢ ← (vᵢ−2vᵢ₊₁+vᵢ₊₂)/δᵢ.
    При δ=1 получается Драммонд порядка 2k.
    """

    name = display_name = "homeier_jd"
    LITERATURE = {
        "citation": "H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147",
        "url": "https://arxiv.org/pdf/math/0005209#page=8",
        "locator": "Eqs. (34), (150)–(152), PDF с. 8, 23",
        "relation": "literature_family",
        "implementation_note": "Second generalized differences; delta=1 reduces to Drummond order 2k.",
    }

    def coefficients(self, index, level, ctx):
        """Коэффициенты в узле index ≥ 0 на уровне level ≥ 0. ctx задаёт арифметику."""
        return ctx.number(1), ctx.number(-2), ctx.number(1)


@register("accelerators", "homeier_i")
class HomeierI(SecondDifference):
    """I-преобразование. К строкам s/ω и 1/ω применяем vᵢ ← (vᵢ−2cos(α)vᵢ₊₁+vᵢ₊₂)/δᵢ. Результат
    — отношение преобразованных строк.
    """

    name = display_name = "homeier_i"
    PARAM_SPEC = {
        **SecondDifference.PARAM_SPEC,
        "alpha": dict(type="str", default="0.7", short="a"),
    }
    LITERATURE = {
        "citation": "H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147",
        "url": "https://arxiv.org/pdf/math/0005209#page=8",
        "locator": "Eqs. (35), (164)–(166), PDF с. 8, 25",
        "relation": "literature_family",
        "implementation_note": "Generalized second difference with fixed cosine frequency.",
    }

    def coefficients(self, index, level, ctx):
        """Коэффициенты в узле index ≥ 0 на уровне level ≥ 0. ctx задаёт арифметику."""
        b, d = ctx.backend, ctx.dps
        return (
            ctx.number(1),
            b.mul(ctx.number(-2), b.cos(ctx.number(self.params.get("alpha", "0.7")), d), d),
            ctx.number(1),
        )


@register("accelerators", "homeier_k")
class HomeierK(SecondDifference):
    """K-преобразование. Обе строки s/ω и 1/ω сворачиваются по формуле (ζ₀vᵢ+ζ₁vᵢ₊₁+ζ₂vᵢ₊₂)/δᵢ.
    Коэффициенты задают явно или получают векторным произведением троек P и Q.
    """

    name = display_name = "homeier_k"
    PARAM_SPEC = {
        **SecondDifference.PARAM_SPEC,
        "basis_preset": dict(
            type="enum",
            values=["sin_cos", "power_pair", "exponential_pair", "custom", "coefficients"],
            default="sin_cos",
            short="basis",
        ),
        "alpha": dict(type="str", default="0.7", short="a"),
        **input_specs("p"),
        **input_specs("q"),
        **input_specs("zeta0"),
        **input_specs("zeta1"),
        **input_specs("zeta2"),
    }
    LITERATURE = {
        "citation": "H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147",
        "url": "https://arxiv.org/pdf/math/0005209#page=8",
        "locator": "Eqs. (36), (171)–(175), PDF с. 8, 26",
        "relation": "literature_family",
        "implementation_note": "Cross product supplies a three-term recurrence; explicit coefficients preserve user normalization.",
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.mode = self.params.get("basis_preset", "sin_cos")
        presets = {
            "sin_cos": ("sin(alpha*n)", "cos(alpha*n)"),
            "power_pair": ("1/(n+beta)", "1/(n+beta)**2"),
            "exponential_pair": ("0.7**n", "0.9**n"),
            "custom": (None, None),
            "coefficients": (None, None),
        }
        p, q = presets[self.mode]
        self.p = NumericInput(self.params, "p", p)
        self.q = NumericInput(self.params, "q", q)
        self.zetas = [NumericInput(self.params, "zeta" + str(i)) for i in range(3)]
        if self.mode == "coefficients":
            if not all(self.zetas):
                raise ValueError("three zeta inputs required")
        elif not self.p or not self.q or any(self.zetas):
            raise ValueError("choose P,Q or three recurrence coefficients")

    def coefficients(self, index, level, ctx):
        """Коэффициенты в узле index ≥ 0 на уровне level ≥ 0. ctx задаёт арифметику."""
        b, d = ctx.backend, ctx.dps
        i = index + level
        args = dict(beta=self.beta(ctx), alpha=ctx.number(self.params.get("alpha", "0.7")))
        if self.mode == "coefficients":
            return tuple(z.at(i, ctx, **args) for z in self.zetas)
        p = [self.p.at(i + j, ctx, **args) for j in range(3)]
        q = [self.q.at(i + j, ctx, **args) for j in range(3)]
        c = tuple(
            b.sub(b.mul(p[j], q[k], d), b.mul(p[k], q[j], d), d)
            for j, k in ((1, 2), (2, 0), (0, 1))
        )
        if all(b.sign(x, d) == 0 for x in c):
            raise ArithmeticError("P,Q locally dependent/unresolved")
        return c


@register("accelerators", "homeier_h_generalized")
class HomeierGeneralH(StrictHomeier):
    """Обобщённое H. Для оператора сдвига E строим P(E)=∏(E−r)∏(E²−2cos(θ)E+1). К строкам s/ω и
    1/ω после умножения на (i+β)^(k−1) применяем P(E)ᵏ и делим результаты. Нужен хотя бы
    один корень или угол.
    """

    name = display_name = "homeier_h_generalized"
    PARAM_SPEC = {
        **StrictHomeier.PARAM_SPEC,
        "real_roots": dict(type="str", default="", hidden=True),
        "angles": dict(
            type="str",
            default="0.7",
            hidden=True,
            hint="conjugate pairs exp(±i alpha); comma separated",
        ),
    }
    LITERATURE = {
        "citation": "H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147",
        "url": "https://arxiv.org/pdf/math/0005209#page=24",
        "locator": "Eqs. (160)–(163), PDF с. 24–25",
        "relation": "literature_family",
        "implementation_note": "Real roots and conjugate unit-circle pairs; direct polynomial formula (161).",
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.roots = [
            x.strip() for x in str(self.params.get("real_roots", "")).split(",") if x.strip()
        ]
        self.angles = [
            x.strip() for x in str(self.params.get("angles", "0.7")).split(",") if x.strip()
        ]
        if not self.roots and not self.angles:
            raise ValueError("at least one root required")

    def span(self):
        """Вернуть расстояние между крайними узлами рабочего окна в шагах ряда."""
        return self.order * (len(self.roots) + 2 * len(self.angles))

    def initial_scale(self, index, ctx):
        """Множитель нормировки строки в узле index ≥ 0 для контекста ctx."""
        b, d = ctx.backend, ctx.dps
        return b.pow(b.add(ctx.number(index), self.beta(ctx), d), ctx.number(self.order - 1), d)

    def reduce(self, num, den, n, ctx):
        """Преобразовать строки num и den одинаковой длины с начальным индексом n ≥ 0 в контексте
        ctx.
        """
        b, d = ctx.backend, ctx.dps
        one = ctx.number(1)
        zero = ctx.number(0)
        factors = [[b.neg(ctx.number(x), d), one] for x in self.roots] + [
            [one, b.mul(ctx.number(-2), b.cos(ctx.number(x), d), d), one] for x in self.angles
        ]
        weights = [one]
        for factor in factors * self.order:
            out = [zero] * (len(weights) + len(factor) - 1)
            for i, a in enumerate(weights):
                for j, c in enumerate(factor):
                    out[i + j] = b.add(out[i + j], b.mul(a, c, d), d)
            weights = out
        for row in (num, den):
            value = zero
            for w, x in zip(weights, row):
                value = b.add(value, b.mul(w, x, d), d)
            row[0] = value


@register("accelerators", "mosig_michalski")
class MosigMichalski(HomeierF):
    """Взвешивание Мозига — Михальского. При r≥0 берём (vᵢ+ηvᵢ₊₁)/(1+η), где
    η=−(ωᵢ/ωᵢ₊₁)(xᵢ₊₁/xᵢ)^(2r). Сетка возрастает, xᵢ>1.
    """

    name = display_name = "mosig_michalski"
    LITERATURE = {
        "citation": "H. H. H. Homeier. Scalar Levin-Type Sequence Transformations. J. Comput. Appl. Math. 122 (2000), 81–147",
        "url": "https://arxiv.org/pdf/math/0005209#page=21",
        "locator": "Eqs. (137)–(139), PDF с. 21–22",
        "relation": "literature_family",
        "implementation_note": "Weighted averages with auxiliary grid >1, increasing, tending to infinity; special case of J.",
    }

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        self.validate(ctx)
        b, d, n = ctx.backend, ctx.dps, state.iteration
        s = _partials(source, state, ctx, n + self.order + 1)
        row = s[n : n + self.order + 1]
        one = ctx.number(1)
        if self.order:
            x = [self.node(n + j, ctx) for j in range(self.order + 1)]
            inv = [self.inverse_remainder(source, n + j, ctx) for j in range(self.order + 1)]
            if any(v is None or b.sign(v, d) == 0 for v in inv):
                raise ArithmeticError("invalid omega")
            for j in range(self.order):
                if b.sign(b.sub(x[j + 1], x[j], d), d) <= 0:
                    raise ValueError("grid not increasing")
            for k in range(self.order):
                for j in range(self.order - k):
                    eta = b.neg(
                        b.mul(
                            b.div(inv[j + 1], inv[j], d),
                            b.pow(b.div(x[j + 1], x[j], d), ctx.number(2 * k), d),
                            d,
                        ),
                        d,
                    )
                    divisor = b.add(one, eta, d)
                    if b.sign(divisor, d) == 0:
                        raise ArithmeticError("Mosig divisor zero/unresolved")
                    row[j] = b.div(b.add(row[j], b.mul(eta, row[j + 1], d), d), divisor, d)
        if not b.is_finite(row[0], d):
            raise ArithmeticError("nonfinite Mosig estimate")
        out = state.with_estimate(row[0])
        out.extra.update(
            partials=s, math_status="full_order" if self.order else "identity_order_zero"
        )
        return out
