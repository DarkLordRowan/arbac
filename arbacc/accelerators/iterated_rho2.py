"""Wynn's iterated second rho transform on equidistant interpolation nodes."""

from .direct import _FixedOrder, _partials
from arbacc.core.registry import register


@register("accelerators", "iterated_rho2")
class IteratedRho2(_FixedOrder):
    """Итерация ρ₂. На уровне j≥1 берём T=s₁−2jxy/((2j−1)(y−x)), x=s₁−s₀, y=s₂−s₁."""

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=41",
        "locator": "(6.3-6b), PDF с. 41",
        "relation": "literature_family",
        "implementation_note": "Repeated rho_2 with a sliding triple.",
    }
    name = display_name = "iterated_rho2"

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 2 * self.order + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        stop = self.required_input(state)
        s = _partials(source, state, ctx, stop)
        row = s[state.iteration : stop]
        b, d = ctx.backend, ctx.dps
        for level in range(self.order):
            following = []
            for j in range(len(row) - 2):
                a = b.sub(row[j + 1], row[j], d)
                c = b.sub(row[j + 2], row[j + 1], d)
                den = b.sub(a, c, d)
                if b.sign(den, d) == 0:
                    raise ArithmeticError(
                        f"iterated_rho2.second_difference level={level + 1} j={j}"
                    )
                order = level + 1
                numerator = b.mul(ctx.number(2 * order), b.mul(a, c, d), d)
                divisor = b.mul(ctx.number(2 * order - 1), den, d)
                correction = b.div(numerator, divisor, d)
                following.append(b.add(row[j + 1], correction, d))
            row = following
        out = state.with_estimate(row[0])
        out.extra.update(
            partials=s, math_status="full_order" if self.order else "identity_order_zero"
        )
        return out
