"""Bjorstad, Dahlquist, Grosse (1981), Eq. (2.4), p.57.
Positive exponent alpha. The authors specify identity when the forward and backward
first differences agree. A ball containing zero is not proof of equality.
"""

from arbacc.core.registry import register
from ._literature import WeightedTriple, Arithmetic, _partials


@register("accelerators", "bdg")
class Bdg(WeightedTriple):
    """Итерация BDG. Для x=Δs₀, y=Δs₁ и t=α+2j на уровне j берём s₁−(1+1/t)xy/(y−x). Требуется α>0."""

    LITERATURE = {
        "citation": "Bjorstad, Dahlquist, Grosse (1981), BIT 21, 56–65",
        "url": "https://doi.org/10.1007/BF01934071",
        "locator": "Eq. (2.4), p.57 and zero difference rule",
        "relation": "literature_family",
        "implementation_note": "Positive exponent; published zero difference rule or legacy strict refusal.",
    }
    name = display_name = "bdg"
    parameter = "alpha"
    level_shift = 0
    PARAM_SPEC = {
        **WeightedTriple.PARAM_SPEC,
        "alpha": {"type": "str", "default": "1", "short": "shift"},
        "on_zero": {
            "type": "enum",
            "values": ["raise", "published"],
            "default": "raise",
            "short": "zero",
        },
    }

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d = ctx.backend, ctx.dps
        a = Arithmetic(ctx)
        alpha = ctx.number(self.params.get("alpha", "1"))
        if not b.is_finite(alpha, d) or b.sign(alpha, d) <= 0:
            raise ValueError("BDG requires positive alpha")
        mode = self.params.get("on_zero", "raise")
        if mode not in ("raise", "published"):
            raise ValueError("invalid on_zero")
        stop = self.required_input(state)
        n = state.iteration
        s = _partials(source, state, ctx, stop)
        row = s[n:stop]
        degenerate = 0
        for level in range(self.order):
            following = []
            for j in range(len(row) - 2):
                v = row[j : j + 3]
                x = a.sub(v[1], v[0])
                y = a.sub(v[2], v[1])
                den = a.sub(y, x)
                if mode == "published" and den == 0:
                    value = v[1]
                    degenerate += 1
                else:
                    value = self.cell(v, n + j, level, a)
                if not b.is_finite(value, d):
                    raise ArithmeticError("nonfinite BDG cell")
                following.append(value)
            row = following
        out = state.with_estimate(row[0])
        out.extra.update(
            partials=s,
            math_status="identity_order_zero"
            if not self.order
            else "published_degenerate"
            if degenerate
            else "full_order",
            published_zero_cells=degenerate,
        )
        return out
