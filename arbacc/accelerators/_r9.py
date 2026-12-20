"""Common arithmetic for local, right-aligned transforms. No conversion to float."""

from ..core.accelerator import AcceleratorBase
from .direct import _partials


class Ops:
    def __init__(self, ctx):
        self.ctx = ctx
        self.n = ctx.number
        self.one, self.two = ctx.number(1), ctx.number(2)

        def bind(method):
            return lambda *v: method(*v, ctx.dps)

        for key in ("add", "sub", "mul", "abs_val", "neg", "pow", "is_finite", "sign"):
            setattr(self, key, bind(getattr(ctx.backend, key)))

    def div(self, x, y, site):
        """Разделить x на y без округления в float. site обозначает место ошибки при
        неопределённом делителе.
        """
        if not self.is_finite(y) or not self.sign(y):
            raise ArithmeticError(site + ": zero, nonfinite or unresolved divisor")
        v = self.ctx.backend.div(x, y, self.ctx.dps)
        if not self.is_finite(v):
            raise ArithmeticError(site + ": nonfinite quotient")
        return v


class Local(AcceleratorBase):
    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + self.width

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        edge = self.required_input(state)
        p = _partials(source, state, ctx, edge)
        ops = Ops(ctx)
        try:
            estimate, meta = self.evaluate(p[edge - self.width : edge], ops)
            if not ops.is_finite(estimate):
                raise ArithmeticError(self.name + ": nonfinite estimate")
        except ArithmeticError as exc:
            # Preserve the event and enable recovery on the next window.
            meta = {"math_status": "fallback_raw", "math_warning": str(exc)}
            estimate = p[edge - 1]
        result = state.with_estimate(estimate)
        result.extra.pop("math_warning", None)
        result.extra.pop("r9_step", None)
        result.extra.update(
            partials=p, math_status=meta.pop("math_status", "full_order"), r9_step=meta
        )
        if "math_warning" in meta:
            result.extra["math_warning"] = meta["math_warning"]
        return result
