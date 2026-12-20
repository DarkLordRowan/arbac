"""Finite-depth Van Wijngaarden condensation followed by Weniger delta.
Jentschura et al., Eqs. (2.2)–(2.4), (3.14), https://arxiv.org/pdf/math/9809111
"""

from .cnct_weniger import _PrecomputedTerms
from .direct import Weniger, _FixedOrder
from arbacc.core.accelerator import AlgoState
from arbacc.core.registry import register


@register("accelerators", "cnct_prefix")
class CNCTPrefix(_FixedOrder):
    """Конденсация Aⱼ=Σᵣ 2ʳ a[2ʳ(j+1)−1] с ограничением глубины. К суммам (−1)ʲAⱼ применяется
    δ-преобразование Венигера. Нужны неотрицательные члены ряда.
    """

    LITERATURE = {
        "citation": "Jentschura et al., combined nonlinear-condensation transformation",
        "url": "https://arxiv.org/pdf/math/9809111#page=4",
        "locator": "(2.2)–(2.4), (3.14), PDF с. 4, 6",
        "relation": "local_variant",
        "implementation_note": "Explicit finite condensation depth.",
    }
    name = display_name = "cnct_prefix"
    PARAM_SPEC = {
        "order": Weniger.PARAM_SPEC["order"],
        "beta": Weniger.PARAM_SPEC["beta"],
        "depth": {"type": "int", "default": 3, "min": 1, "max": 32, "short": "d"},
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.depth = self.params.get("depth", 3)
        if type(self.depth) != int or not 1 <= self.depth <= 32:
            raise ValueError("depth must be in [1,32]")

    def columns(self, state):
        """Число столбцов конденсации для текущего состояния state, включая резерв для ω."""
        return state.iteration + self.order + 1 + int(self.order > 0)

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return self.columns(state) << (self.depth - 1)

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        if getattr(source, "kind", "terms") != "terms":
            raise ValueError("CNCT requires nonnegative series terms")
        b, d = ctx.backend, ctx.dps
        terms = []
        for j in range(self.columns(state)):
            total = ctx.number(0)
            previous = None
            for power in range(self.depth):
                weight = 1 << power
                value = source.get((j + 1) * weight - 1)
                if (
                    not b.is_finite(value, d)
                    or not value >= 0
                    or (previous is not None and not previous >= value)
                ):
                    raise ValueError("CNCT requires nonnegative decreasing sampled terms")
                total = b.add(total, b.mul(ctx.number(weight), value, d), d)
                previous = value
            terms.append(b.neg(total, d) if j % 2 else total)
        inner = Weniger(
            {"order": self.order, "remainder": "next", "beta": self.params.get("beta", "1")}
        )
        result = inner.step(_PrecomputedTerms(terms), AlgoState(iteration=state.iteration), ctx)
        out = state.with_estimate(result.estimate)
        out.extra.update(
            math_status=result.extra["math_status"],
            condensation_depth=self.depth,
            condensation_rigorous=False,
        )
        return out
