"""Joint solver and order control for Sidi d^(m), Eq. (6.2.3).
https://doi.org/10.1017/CBO9780511546815
The guard and stop thresholds are experimental ARBAC heuristics.
"""

from dataclasses import replace
from .sidi_dm_strided import SidiDMStrided
from arbacc.core.registry import register


class _Aligned(SidiDMStrided):
    def R(self, state, j):
        """Индекс Rⱼ члена ряда. state задаёт текущую итерацию, j — номер узла от 0 до order."""
        return super().R(state, j) + self.offset


@register("accelerators", "sidi_joint")
class JointSidi(SidiDMStrided):
    """Преобразование d⁽ᵐ⁾ Сиди. A_R=d+Σⱼ RʲΔʲA[R−1] Σᵢ bⱼᵢ/(R+α)ⁱ, j=1…m. Искомая оценка —
    свободный коэффициент d.
    """

    LITERATURE = {
        "citation": "A. Sidi, Practical Extrapolation Methods (2003)",
        "url": "https://doi.org/10.1017/CBO9780511546815",
        "locator": "определение 6.2.2, (6.2.3)",
        "relation": "experimental_variant",
        "implementation_note": "Point backends use right-aligned QR/SVD and TSVD with guards. Arb uses verified preconditioning or LU with decreasing order.",
    }
    name = display_name = "sidi_joint"
    PARAM_SPEC = {
        k: v
        for k, v in SidiDMStrided.PARAM_SPEC.items()
        if k not in ("solver", "pivot_tol", "orders")
    }

    def __init__(self, params=None):
        super().__init__(params)
        if not self.order:
            raise ValueError("positive order required")

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        if ctx.backend.name == "arb":
            # Verified solve of the original ball system. Never truncate singular
            # directions of endpoints or use a midpoint as an interval solution.
            attempts = []
            edge = self.required_input(state)
            for k in range(self.order, 0, -1):
                for solver in ("arb_precond", "arb_lu"):
                    a = _Aligned(
                        dict(
                            order=k,
                            m=self.m,
                            stride=self.stride,
                            alpha=self.params.get("alpha", "0"),
                            solver=solver,
                        )
                    )
                    a.offset = 0
                    a.offset = edge - a.required_input(state)
                    try:
                        out = a.step(source, state, ctx)
                    except (ArithmeticError, ZeroDivisionError) as exc:
                        attempts.append((k, solver, str(exc)))
                        continue
                    out.extra.update(
                        requested_order=self.order,
                        retries=attempts,
                        math_status="reduced_order" if k < self.order else "full_order",
                        dense=dict(ctx.extra["dense"]),
                    )
                    return out
            if state.estimate is None:
                raise ArithmeticError(str(attempts))
            out = state.with_estimate(state.estimate)
            out.extra.update(math_status="held_previous", achieved_order=0, retries=attempts)
            return out
        ctx.extra.pop("dense", None)
        edge = self.required_input(state)
        one = ctx.number(1)
        if ctx.backend.name in ("float64", "binary32"):
            import numpy as np

            eps = ctx.number(
                np.finfo(np.float32 if ctx.backend.name == "binary32" else np.float64).eps
            )
        elif ctx.backend.name == "mpfr":
            # Шаг от единицы до следующего числа при p битах равен 2^(1-p).
            from arbacc.precision.mpfr_backend import bits

            eps = ctx.number(2) ** (1 - bits(ctx.dps))
        else:
            from mpmath import mp

            eps = ctx.number(mp.eps)
        floor = ctx.backend.pow(eps, ctx.number("0.5"), ctx.dps)
        attempts = []
        prev = state.estimate

        def try_order(k, solvers):
            for solver in solvers:
                a = _Aligned(
                    dict(
                        order=k,
                        m=self.m,
                        stride=self.stride,
                        alpha=self.params.get("alpha", "0"),
                        solver=solver,
                    )
                )
                a.offset = 0
                a.offset = edge - a.required_input(state)
                local = replace(ctx, extra=dict(ctx.extra, check_residual=True))
                try:
                    out = a.step(source, state, local)
                    info = local.extra["dense"]
                    if info["eta"] > floor:
                        raise ArithmeticError("residual " + str(info["eta"]))
                    return out, info
                except ArithmeticError as exc:
                    attempts.append((k, solver, str(exc)))

        chosen = None
        for solvers in [("scaled_qr", "scaled_svd"), ("scaled_tsvd",)]:
            for k in range(self.order, 0, -1):
                trial = try_order(k, solvers)
                if trial is None:
                    continue
                if chosen is None:
                    chosen = trial
                    if prev is None:
                        break
                    continue
                hi = chosen[0].estimate
                lo = trial[0].estimate
                scale = max(one, abs(prev), abs(lo))
                # Prefer a lower order only for a large isolated excursion.
                if abs(hi - lo) > floor * scale and abs(hi - prev) > ctx.number(8) * max(
                    abs(lo - prev), floor * scale
                ):
                    attempts.append((chosen[0].extra["achieved_order"], "guard", "jump"))
                    chosen = trial
                break
            if chosen:
                break
        if not chosen:
            if prev is None:
                raise ArithmeticError(str(attempts))
            out = state.with_estimate(prev)
            out.extra.update(math_status="held_previous", achieved_order=0, retries=attempts)
            return out
        out, info = chosen
        ctx.extra["dense"] = info
        k = out.extra["achieved_order"]
        status = (
            "regularized"
            if info["rank"] < info["size"]
            else "reduced_order"
            if k < self.order
            else "full_order"
        )
        out.extra.update(
            requested_order=self.order, retries=attempts, math_status=status, dense=dict(info)
        )
        return out
