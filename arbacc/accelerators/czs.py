"""Cizek–Zamastil–Skala G transformation, Weniger (2003) Eq. (1.1).
Common denominator factors in weights cancel; arbitrary q_m supported.
"""

from arbacc.core.registry import register
from arbacc.core.user_numeric import NumericInput, input_specs
from ._homeier_inputs import HomeierInputs


@register("accelerators", "czs_g")
class CZS(HomeierInputs):
    """G Чижека, Замастила и Скалы. В частном Δᵏ(Ps/ω)/Δᵏ(P/ω) используем P(n)=∏ᵣ(n+qᵣ) с k−1
    множителями.
    """

    name = display_name = "czs_g"
    LITERATURE = {
        "citation": "Weniger, Mathematical Properties of a New Levin-Type Sequence Transformation Introduced by Cizek, Zamastil, and Skala. I. Algebraic Theory (2003)",
        "url": "https://arxiv.org/pdf/math-ph/0306063#page=4",
        "locator": "Eq. (1.1), Sec. 2, PDF с. 4",
        "relation": "literature_family",
        "implementation_note": "Direct weight quotient. q_m indexed from 1 in the paper, zero-based in CSV and expressions here; arithmetic progression specializes to Levin/S/M.",
    }
    PARAM_SPEC = {
        **HomeierInputs.PARAM_SPEC,
        "q_step": dict(type="str", default="1", short="qs"),
        **input_specs("q"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.q = NumericInput(self.params, "q")

    def weight(self, index, ctx):
        """Вес в узле index ≥ 0. ctx определяет числовой тип и рабочую точность."""
        b, d = ctx.backend, ctx.dps
        beta = self.beta(ctx)
        x = ctx.number(index)
        w = ctx.number(1)
        for m in range(self.order - 1):
            q = (
                self.q.at(m, ctx, beta=beta)
                if self.q
                else b.add(
                    beta, b.mul(ctx.number(m), ctx.number(self.params.get("q_step", "1")), d), d
                )
            )
            w = b.mul(w, b.add(x, q, d), d)
        return w
