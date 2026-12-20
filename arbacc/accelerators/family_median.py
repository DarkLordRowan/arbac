"""Experimental, contemporaneous family median with optional abstention.
For the component transforms see Weniger (1989), §§5, 6, 8,
https://arxiv.org/abs/math/0306302 and Sidi (2003), Eq. (6.2.3),
https://doi.org/10.1017/CBO9780511546815 . The voting rule belongs to ARBAC.
At each common right endpoint, reject failures and fallback estimates first.
"""

from arbacc.core.accelerator import AcceleratorBase, AlgoState
from arbacc.core.registry import register, get
from arbacc.core.consensus import consensus
from arbacc.core.stream import extend_partials
from dataclasses import replace


@register("accelerators", "family_median")
class FamilyMedian(AcceleratorBase):
    """Ансамбль ARBAC. T=median(T₁,…,Tᵣ) по доступным оценкам на одном бюджете. Разброс служит
    диагностикой согласия.
    """

    name = display_name = "family_median"
    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/abs/math/0306302",
        "locator": "Sections 5 and 6 for component transforms",
        "relation": "experimental_variant",
        "implementation_note": "Same-budget ARBAC ensemble. See Sidi (2003) Eq. 6.2.3 for d^(m). No independence assumption.",
    }
    PARAM_SPEC = {
        "order": dict(type="int", min=1, max=16, default=4, short="k"),
        "minimum": dict(type="int", min=3, max=4, default=3, short="min"),
        "split_factor": dict(type="int", min=0, default=8, short="sf"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        k = self.params.get("order", 4)
        self.minimum = self.params.get("minimum", 3)
        self.split = self.params.get("split_factor", 8)
        if any(type(q) != int for q in (k, self.minimum, self.split)) or not (
            1 <= k <= 16 and 3 <= self.minimum <= 4 and self.split >= 0
        ):
            raise ValueError("bad family-median configuration")
        self.algos = []
        for name in ("iterated_aitken", "lubkin_w", "wynn_epsilon_fixed", "sidi_d_m"):
            m = get("accelerators", name)(dict(order=k))
            self.algos.append((name, m, m.required_input(AlgoState())))
        self.width = max(v[2] for v in self.algos)

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + self.width

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        edge = self.required_input(state)
        p = extend_partials(source, state.extra.get("partials", []), ctx, edge)
        samples = []
        statuses = {}
        for name, method, start in self.algos:
            local = AlgoState(iteration=edge - start, extra={"partials": p})
            if method.required_input(local) != edge:
                raise RuntimeError("unaligned component")
            try:
                out = method.step(source, local, replace(ctx, extra=dict(ctx.extra)))
                tag = out.extra.get("math_status", "unreported")
                statuses[name] = tag
                samples.append((name, edge, out.estimate, tag.startswith("full_order")))
            except ArithmeticError as exc:
                statuses[name] = type(exc).__name__ + ": " + str(exc)[:180]
        y, reason = consensus(samples, edge, self.minimum, True, self.split)
        out = state.with_estimate(p[-1] if y is None else y)
        out.extra.pop("math_warning", None)
        out.extra.update(
            partials=p,
            math_status="fallback_raw" if y is None else "full_order",
            r9_step=dict(votes=statuses, reason=reason),
        )
        if y is None:
            out.extra["math_warning"] = "family_median." + reason
        return out
