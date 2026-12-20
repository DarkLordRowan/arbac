"""Fixed-window Richardson extrapolation on a inverse-power grid."""

from arbacc.core.registry import register
from .direct import _FixedOrder, _partials


@register("accelerators", "richardson_inverse_power")
class RichardsonInversePower(_FixedOrder):
    """Ричардсон на узлах xᵢ=(i+β)^(−p). Значение P(0) интерполяционного полинома даёт оценку
    предела.
    """

    LITERATURE = {
        "citation": "A. Sidi, Practical Extrapolation Methods (2003)",
        "url": "https://doi.org/10.1017/CBO9780511546815",
        "locator": "Chapter 1",
        "relation": "local_variant",
        "implementation_note": "Polynomial Richardson on inverse-power nodes.",
    }
    name = display_name = "richardson_inverse_power"
    PARAM_SPEC = {
        **_FixedOrder.PARAM_SPEC,
        "power": {"type": "str", "short": "p", "default": "1"},
        "beta": {"type": "str", "short": "b", "default": "1"},
    }

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + self.order + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d = ctx.backend, ctx.dps
        power = ctx.number(self.params.get("power", "1"))
        beta = ctx.number(self.params.get("beta", "1"))
        if any(not b.is_finite(v, d) or b.sign(v, d) <= 0 for v in (power, beta)):
            raise ValueError("power and beta must be finite and positive")
        stop = self.required_input(state)
        s = _partials(source, state, ctx, stop)
        row = s[state.iteration : stop]
        nodes = [
            b.pow(b.add(beta, ctx.number(i), d), b.neg(power, d), d)
            for i in range(state.iteration, stop)
        ]
        for level in range(1, self.order + 1):
            following = []
            for i in range(len(row) - 1):
                left, right = nodes[i], nodes[i + level]
                den = b.sub(left, right, d)
                if b.sign(den, d) == 0:
                    raise ArithmeticError(f"richardson_inverse_power.nodes level={level} i={i}")
                num = b.sub(b.mul(left, row[i + 1], d), b.mul(right, row[i], d), d)
                following.append(b.div(num, den, d))
            row = following
        out = state.with_estimate(row[0])
        out.extra["math_status"] = "full_order" if self.order else "identity_order_zero"
        out.extra["partials"] = s
        return out
