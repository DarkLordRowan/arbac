"""Direct sequence transforms, with backend arithmetic throughout.

Shanks: https://dlmf.nist.gov/3.9#iv, Eq. 3.9.9.
Levin/Weniger: https://dlmf.nist.gov/3.9#v, Eqs. 3.9.13-3.9.16.
Richardson here assumes errors in successive powers of 4**(-n), as in
shanks-university; this assumption is not appropriate for arbitrary series.
"""

from math import comb
from arbacc.core.accelerator import AcceleratorBase
from arbacc.core.registry import register
from arbacc.core.stream import extend_partials, series_term


def _partials(source, state, ctx, count):
    return extend_partials(source, state.extra.get("partials", []), ctx, count)


def _det(matrix, ctx):
    """Gaussian elimination with partial pivoting; None means singular."""
    b, d = ctx.backend, ctx.dps
    a = [row[:] for row in matrix]
    result = ctx.number(1)
    for k in range(len(a)):
        pivot = k
        for i in range(k + 1, len(a)):
            if b.sign(b.sub(b.abs_val(a[i][k], d), b.abs_val(a[pivot][k], d), d), d) > 0:
                pivot = i
        if b.sign(a[pivot][k], d) == 0:
            # An Arb ball containing zero is not necessarily exactly zero.
            return (
                ctx.number(0) if all(a[i][k] == ctx.number(0) for i in range(k, len(a))) else None
            )
        if pivot != k:
            a[pivot], a[k] = a[k], a[pivot]
            result = b.neg(result, d)
        result = b.mul(result, a[k][k], d)
        for i in range(k + 1, len(a)):
            ratio = b.div(a[i][k], a[k][k], d)
            for j in range(k + 1, len(a)):
                a[i][j] = b.sub(a[i][j], b.mul(ratio, a[k][j], d), d)
    return result


class _FixedOrder(AcceleratorBase):
    PARAM_SPEC = {"order": {"type": "int", "min": 0, "default": 2, "short": "k"}}

    def __init__(self, params=None):
        super().__init__(params)
        self.order = self.params.get("order", 2)
        if isinstance(self.order, bool) or not isinstance(self.order, int) or self.order < 0:
            raise ValueError("order must be a nonnegative integer")


@register("accelerators", "shanks")
class Shanks(_FixedOrder):
    """Шенкс. T=Hₖ₊₁(s)/Hₖ(Δ²s), где Hᵣ(u)=det(u[n+i+j]) для 0≤i,j<r."""

    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E9",
        "locator": "(3.9.9)–(3.9.10)",
        "relation": "literature_family",
        "implementation_note": "Hankel determinant Shanks transformation; independently see DLMF 3.9(iv).",
    }
    name = display_name = "shanks"

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 2 * self.order + 1

    def step(self, source, state, ctx):
        # Scientific gate: preserve determinant formula, guard numerical rank.
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        from arbacc.accelerators._shanks_rank_guard import shanks_guarded

        n, k = state.iteration, self.order
        s = _partials(source, state, ctx, self.required_input(state))
        estimate, achieved, status, reason = shanks_guarded(s, n, k, ctx, _det)
        result = state.with_estimate(estimate)
        result.extra.update(
            partials=s, math_status=status, requested_order=k, achieved_order=achieved
        )
        if reason:
            result.extra["math_warning"] = reason
        return result


@register("accelerators", "richardson")
class Richardson(AcceleratorBase):
    """Таблица Ричардсона для отношения 1/4. На уровне j поправка к правой оценке равна
    (s₁−s₀)/(4ʲ−1).
    """

    LITERATURE = {
        "citation": "Sidi, Practical Extrapolation Methods (2003)",
        "url": "https://doi.org/10.1017/CBO9780511546815",
        "locator": "ch. 1 (Richardson extrapolation)",
        "relation": "local_variant",
        "implementation_note": "Specialized Romberg-style error grid with ratio 1/4; not generic Richardson.",
    }
    name = display_name = "richardson"
    PARAM_SPEC = {}

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d = ctx.backend, ctx.dps
        s = _partials(source, state, ctx, self.required_input(state))
        # Append the right diagonal. Each cell has the same two operands
        # and the same rounding order as in the full triangular tableau.
        prev = state.extra.get("richardson_diagonal", ())
        if len(prev) != len(s) - 1:
            prev = ()
        for idx in range(len(prev), len(s)):
            diag = [s[idx]]
            for order, left in enumerate(prev, 1):
                power = 4**order
                num = b.sub(b.mul(ctx.number(power), diag[-1], d), left, d)
                diag.append(b.div(num, ctx.number(power - 1), d))
            prev = diag
        result = state.with_estimate(prev[-1])
        result.extra["math_status"] = "full_order" if len(s) > 1 else "identity_order_zero"
        result.extra["richardson_diagonal"] = prev
        result.extra["partials"] = s
        return result


@register("accelerators", "levin")
class Levin(_FixedOrder):
    """Частное Левина Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)^(k−1). ω — оценка остатка.

    Levin transform with explicit beta and remainder estimates.

    Weniger (1989), Sections 7.1 and 7.3:
    https://arxiv.org/pdf/math/0306302
    Default next-term remainder and beta=1 retain the original DLMF form.
    """

    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E13",
        "locator": "(3.9.13)–(3.9.14)",
        "relation": "literature_family",
        "implementation_note": "Current implementation has configurable remainder estimates and beta.",
    }
    name = display_name = "levin"
    PARAM_SPEC = {
        **_FixedOrder.PARAM_SPEC,
        "beta": {"type": "str", "default": "1", "short": "b"},
        "remainder": {
            "type": "enum",
            "values": ["next", "t", "u", "v", "v_shift"],
            "default": "next",
            "short": "r",
        },
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.remainder = self.params.get("remainder", "next")
        if self.remainder not in self.PARAM_SPEC["remainder"]["values"]:
            raise ValueError("Unknown remainder estimate")

    def beta(self, ctx):
        """Прочитать и проверить сдвиг узлов в арифметике ctx."""
        value = ctx.number(self.params.get("beta", "1"))
        if not ctx.backend.is_finite(value, ctx.dps) or ctx.backend.sign(value, ctx.dps) <= 0:
            raise ValueError("beta must be finite and positive")
        return value

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        lookahead = {"next": 1, "t": 0, "u": 0, "v": 1, "v_shift": 2}[self.remainder]
        return state.iteration + self.order + 1 + (lookahead if self.order else 0)

    def weight(self, index, ctx):
        """Вес в узле index ≥ 0. ctx определяет числовой тип и рабочую точность."""
        b, d = ctx.backend, ctx.dps
        return b.pow(b.add(ctx.number(index), self.beta(ctx), d), ctx.number(self.order - 1), d)

    def inverse_remainder(self, source, index, ctx):
        """Вычислить 1/ω для узла index ≥ 0 из потока source в контексте ctx."""
        b, d = ctx.backend, ctx.dps
        offset = int(self.remainder in ("next", "v_shift"))
        a = series_term(source, index + offset, ctx)
        if self.remainder in ("v", "v_shift"):
            following = series_term(source, index + offset + 1, ctx)
            product = b.mul(a, following, d)
            if b.sign(product, d) == 0:
                return None
            return b.div(b.sub(following, a, d), product, d)
        if self.remainder == "u":
            a = b.mul(b.add(ctx.number(index), self.beta(ctx), d), a, d)
        return None if b.sign(a, d) == 0 else b.div(ctx.number(1), a, d)

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d, n, k = ctx.backend, ctx.dps, state.iteration, self.order
        self.beta(ctx)
        s = _partials(source, state, ctx, n + k + 1)
        numerator, denominator = ctx.number(0), ctx.number(0)
        estimate = s[n + k]
        math_status = "fallback_uncomputed"
        if k == 0:
            estimate = s[n]
            math_status = "identity_order_zero"
        else:
            for j in range(k + 1):
                inverse = self.inverse_remainder(source, n + j, ctx)
                if inverse is None:
                    math_status = "fallback_invalid_remainder"
                    break
                coefficient = b.mul(ctx.number((-1) ** j * comb(k, j)), self.weight(n + j, ctx), d)
                weight = b.mul(coefficient, inverse, d)
                denominator = b.add(denominator, weight, d)
                numerator = b.add(numerator, b.mul(weight, s[n + j], d), d)
            else:
                if b.sign(denominator, d) != 0:
                    estimate = b.div(numerator, denominator, d)
                    math_status = "full_order"
                else:
                    math_status = "fallback_zero_denominator"
        result = state.with_estimate(estimate)
        result.extra["partials"] = s
        result.extra["math_status"] = math_status
        return result


@register("accelerators", "weniger")
class Weniger(Levin):
    """Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)_{k−1}. ω — оценка остатка. Индекс в фигурных
    скобках обозначает растущий факториал.
    """

    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E16",
        "locator": "(3.9.16)",
        "relation": "literature_family",
        "implementation_note": "Factorial Levin-type transform; distinct parameter/remainder choices do not imply distinct methods.",
    }
    name = display_name = "weniger"

    def weight(self, index, ctx):
        """Вес в узле index ≥ 0. ctx определяет числовой тип и рабочую точность."""
        b, d, value = ctx.backend, ctx.dps, ctx.number(1)
        start = b.add(ctx.number(index), self.beta(ctx), d)
        for j in range(self.order - 1):
            value = b.mul(value, b.add(start, ctx.number(j), d), d)
        return value


@register("accelerators", "drummond")
class Drummond(Levin):
    """Преобразование Драммонда. T=Δᵏ(s/ω)/Δᵏ(1/ω), ω — оценка остатка.

    Finite differences of s_n/omega_n and 1/omega_n.

    https://arxiv.org/pdf/math/0306302, Eqs. (9.5-3)-(9.5-4).
    The default remainder is a_(n+1); select t for Drummond's a_n variant.
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=74",
        "locator": "section 9.5 (Drummond transformation), PDF с. 74–75",
        "relation": "literature_family",
        "implementation_note": "Difference-quotient scheme with configurable remainder choice.",
    }
    name = display_name = "drummond"

    def weight(self, index, ctx):
        """Вес в узле index ≥ 0. ctx определяет числовой тип и рабочую точность."""
        return ctx.number(1)
