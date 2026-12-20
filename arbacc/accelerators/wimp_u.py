"""Normalized Wimp U transform on the first m samples.

https://doi.org/10.1090/S0025-5718-1972-0303674-X — p. 251, equations 1–2.
"""

from arbacc.core.registry import register
from ._literature import Window
from math import comb
from ._literature import Arithmetic, _partials


@register("accelerators", "wimp_u")
class WimpU(Window):
    """Преобразование Вимпа. T=Σwᵣsᵣ₋₁/Σwᵣ с wᵣ=(−1)^(r+1)C(m,r)(λ+r)^(k+m), r=1…m."""

    LITERATURE = {
        "citation": "J. Wimp. Some transformations of monotone sequences. Math. Comp. 26 (1972), 251–254",
        "url": "https://doi.org/10.1090/S0025-5718-1972-0303674-X",
        "locator": "p. 251, equations 1–2",
        "relation": "literature_family",
        "implementation_note": "Normalized Wimp U transform on the first m samples.",
    }
    name = display_name = "wimp_u"
    PARAM_SPEC = {**Window.PARAM_SPEC, "lambda": {"type": "str", "default": "0", "short": "lam"}}

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        m = self.required_input(state)
        s = _partials(source, state, ctx, m)
        a = Arithmetic(ctx)
        num, den = a.num(0), a.num(0)
        for r, y in enumerate(s, 1):
            x = a.add(a.num(self.params.get("lambda", "0")), a.num(r))
            w = a.mul(a.num((-1) ** (r + 1) * comb(m, r)), a.pow(x, a.num(self.order + m)))
            num, den = a.add(num, a.mul(w, y)), a.add(den, w)
        out = state.with_estimate(a.quotient(num, den, "wimp.normalization"))
        out.extra.update(partials=s, math_status="full_order")
        return out
