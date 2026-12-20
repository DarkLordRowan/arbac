"""Fixed-window Richardson extrapolation on a geometric error grid."""

from arbacc.core.registry import register
from .direct import _FixedOrder, _partials


@register("accelerators", "richardson_geometric")
class RichardsonGeometric(_FixedOrder):
    """Ричардсон на геометрической сетке. Tⱼ=(s₁−qʲs₀)/(1−qʲ) для уровня j≥1."""

    LITERATURE = {
        "citation": "A. Sidi, Practical Extrapolation Methods (2003)",
        "url": "https://doi.org/10.1017/CBO9780511546815",
        "locator": "Chapter 1",
        "relation": "local_variant",
        "implementation_note": "Moving window with errors in powers of q^n.",
    }
    name = display_name = "richardson_geometric"
    PARAM_SPEC = {
        **_FixedOrder.PARAM_SPEC,
        "ratio": {"type": "str", "default": "0.25", "short": "q"},
    }

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + self.order + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d = ctx.backend, ctx.dps
        q, one = ctx.number(self.params.get("ratio", "0.25")), ctx.number(1)
        if not b.is_finite(q, d) or b.sign(q, d) <= 0 or b.sign(b.sub(one, q, d), d) <= 0:
            raise ValueError("ratio must lie in (0,1)")
        s = _partials(source, state, ctx, self.required_input(state))
        row = s[state.iteration : self.required_input(state)]
        power = one
        for level in range(self.order):
            power = b.mul(power, q, d)
            den = b.sub(one, power, d)
            if b.sign(den, d) == 0:
                raise ArithmeticError(f"richardson_geometric.denominator level={level + 1}")
            row = [b.div(b.sub(y, b.mul(power, x, d), d), den, d) for x, y in zip(row, row[1:])]
        out = state.with_estimate(row[0])
        out.extra["math_status"] = "full_order" if self.order else "identity_order_zero"
        out.extra["partials"] = s
        return out
