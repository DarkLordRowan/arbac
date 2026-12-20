"""Levin transform on uniformly spaced index nodes with stride h."""

from math import comb
from arbacc.core.registry import register
from .direct import Levin, _partials


@register("accelerators", "levin_strided")
class LevinStrided(Levin):
    """Левин с шагом h=stride. T=Δₕᵏ(Ps/ω)/Δₕᵏ(P/ω), P(n)=(n+β)^(k−1). Оценки ω строятся из
    соседних исходных членов.
    """

    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E13",
        "locator": "(3.9.13)–(3.9.14)",
        "relation": "local_extension",
        "implementation_note": "Step-h differences; consecutive original terms for omega.",
    }
    name = display_name = "levin_strided"
    PARAM_SPEC = {
        **Levin.PARAM_SPEC,
        "stride": {"type": "int", "min": 1, "default": 2, "short": "h"},
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.stride = self.params.get("stride", 2)
        if type(self.stride) != int or self.stride < 1:
            raise ValueError("stride must be a positive integer")

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return super().required_input(state) + (self.stride - 1) * self.order

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        self.beta(ctx)
        n, k, h = state.iteration, self.order, self.stride
        s = _partials(source, state, ctx, n + h * k + 1)
        estimate = s[n + h * k]
        status = "identity_order_zero"
        if k:
            b, d = ctx.backend, ctx.dps
            num, den = ctx.number(0), ctx.number(0)
            for j in range(k + 1):
                i = n + h * j
                inv = self.inverse_remainder(source, i, ctx)
                if inv is None:
                    status = "fallback_invalid_remainder"
                    break
                coeff = ctx.number((-1) ** j * comb(k, j))
                weight = b.mul(b.mul(coeff, self.weight(i, ctx), d), inv, d)
                num = b.add(num, b.mul(weight, s[i], d), d)
                den = b.add(den, weight, d)
            else:
                status = "fallback_zero_denominator"
                if b.sign(den, d):
                    estimate = b.div(num, den, d)
                    status = "full_order"
        out = state.with_estimate(estimate)
        out.extra.update(partials=s, math_status=status)
        return out
