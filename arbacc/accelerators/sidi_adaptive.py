"""Adaptive variant of Sidi (2003), Practical Extrapolation Methods, Eq. 6.2.3.
Retry smaller balanced systems at the same right edge after arithmetic failure.
The order selection is experimental and uses no known limit.
https://doi.org/10.1017/CBO9780511546815
Optional continue policy explicitly marks a gap and continues at the next m.
"""

from dataclasses import replace
from .sidi_d_m import SidiDM
from arbacc.core.registry import register


@register("accelerators", "sidi_adaptive")
class AdaptiveSidi(SidiDM):
    """Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка —
    свободный коэффициент d.
    """

    LITERATURE = {
        "citation": "A. Sidi, Practical Extrapolation Methods (2003)",
        "url": "https://doi.org/10.1017/CBO9780511546815",
        "locator": "определение 6.2.2, (6.2.3)",
        "relation": "experimental_variant",
        "implementation_note": "Right-aligned adaptive retries are an ARBAC extension.",
    }
    name = "sidi_adaptive"
    display_name = "Sidi adaptive"
    PARAM_SPEC = {
        **SidiDM.PARAM_SPEC,
        "on_exhaustion": dict(
            type="enum", values=["raise", "continue"], default="raise", short="fail"
        ),
    }

    def __init__(self, params=None):
        opts = dict(params or {})
        self.on_exhaustion = opts.pop("on_exhaustion", "raise")
        if self.on_exhaustion not in ("raise", "continue"):
            raise ValueError("bad on_exhaustion")
        super().__init__(opts)
        if params and "on_exhaustion" in params:
            self.params["on_exhaustion"] = self.on_exhaustion

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        failed = []
        edge = self.required_input(state)
        for k in range(self.order, 0, -1):
            method = SidiDM(
                dict(
                    {k: v for k, v in self.params.items() if k != "on_exhaustion"},
                    order=k,
                    orders="" if k != self.order else self.params.get("orders", ""),
                )
            )
            at = state.iteration + edge - method.required_input(state)
            try:
                out = method.step(source, replace(state, iteration=at), ctx)
                if not ctx.backend.is_finite(out.estimate, ctx.dps):
                    raise ArithmeticError("nonfinite")
            except ArithmeticError as exc:
                failed.append((k, str(exc)))
                continue
            out.iteration = state.iteration + 1
            out.extra.pop("math_warning", None)
            out.extra["adaptive_last_valid"] = out.estimate
            out.extra.update(
                requested_order=self.order,
                achieved_order=k,
                retries=failed,
                math_status="reduced_order" if failed else out.extra["math_status"],
            )
            return out
        if not self.order:
            return super().step(source, state, ctx)
        if self.on_exhaustion == "raise":
            raise ArithmeticError(f"Sidi exhausted: {failed}")
        from arbacc.core.stream import extend_partials

        part = extend_partials(source, state.extra.get("partials", []), ctx, edge)
        last = state.extra.get("adaptive_last_valid")
        out = state.with_estimate(last if last is not None else part[-1])
        out.extra.pop("linear_system", None)
        ctx.extra.pop("dense", None)
        out.extra.update(
            partials=part,
            requested_order=self.order,
            achieved_order=0,
            retries=failed,
            math_status="held_previous" if last is not None else "fallback_raw",
            math_warning="all tested Sidi orders rejected",
        )
        return out
