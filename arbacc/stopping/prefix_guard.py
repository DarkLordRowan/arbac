"""Causal detector of widening, jumps, previous-band escape and optional peer disagreement.
Local research criterion. The stop is a warning, not a proof of convergence.
MAD background: https://www.mathworks.com/help/signal/ref/hampel.html
"""

from arbacc.core.stopping import StoppingBase
from arbacc.core.registry import register
from arbacc.core.prefix import PrefixGuard


def choice(default, values, short):
    """Описание перечисления. default принадлежит списку values, short задаёт краткую метку."""
    return dict(type="enum", values=values, default=default, short=short)


@register("stopping", "prefix_guard")
class GuardCriterion(StoppingBase):
    """Правило ARBAC по доступному префиксу. Сохраняет кандидата и проверяет рост разброса или
    стабилизацию по короткому и длинному окнам. Подробности в core/prefix.py.

    Определение ARBAC.
    """

    name = display_name = "prefix_guard"
    PARAM_SPEC = {
        "window": dict(type="int", min=3, default=5, short="w"),
        "long_window": dict(type="int", min=3, default=11, short="lw"),
        "band_kind": choice("range", ["range", "mad", "quantile", "turning"], "bk"),
        "jump": dict(type="int", min=2, default=8, short="j"),
        "growth": dict(type="int", min=2, default=4, short="g"),
        "confirm": dict(type="int", min=1, default=2, short="cf"),
        "votes": dict(type="int", min=1, max=3, default=2, short="v"),
        "arm": choice("immediate", ["immediate", "source_turn"], "arm"),
        "mode": choice("rise", ["rise", "quiet", "either"], "md"),
        "gap_policy": choice("reset", ["reset", "return_saved"], "gap"),
        "candidate": choice("median5", ["last", "median3", "median5", "before"], "ret"),
        "on_budget": choice("last", ["last", "saved"], "bg"),
        "atol": dict(type="str", default="0", short="at"),
        "rtol": dict(type="str", default="1e-10", short="rt"),
        "floor": dict(type="str", default="auto", short="fl"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.guard = None
        self.on_budget = self.params.get("on_budget", "last")
        if self.params.get("votes", 2) > 3:
            raise ValueError("at most three votes without an external peer")
        if self.on_budget not in ("saved", "last"):
            raise ValueError("on_budget")

    def should_stop(self, state, ctx):
        """Проверить состояние state после шага в вычислительном контексте ctx."""
        if self.guard is None:
            self.guard = PrefixGuard(
                ctx, **{k: v for k, v in self.params.items() if k != "on_budget"}
            )
        m = state.extra.get("source_m")
        if m is None:
            raise ValueError("prefix_guard needs the actual input count")
        tag = state.extra.get("math_status", "unreported")
        ok = state.extra.get("fresh_raw", False) and (
            tag.startswith("full_order")
            or tag in ("identity_order_zero", "reduced_order", "regularized")
        )
        original = None
        if self.guard.arm == "source_turn":
            path = state.extra.get("partials")
            if path is None or len(path) != m:
                raise ValueError(
                    "source_turn requires original partials ending exactly at source_m"
                )
            original = path[m - 1]
        if self.guard.observe(state.estimate, m, ok, state.extra.get("peer_at_m"), original):
            self._reason = "prefix_guard:" + self.guard.reason
            return True
        return False
