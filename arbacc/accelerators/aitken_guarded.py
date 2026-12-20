"""Iterated Aitken Δ², guarded on each level, preserving the common right endpoint.
E. J. Weniger, Computer Physics Reports 10 (1989), §5.1, eq. (5.1-15),
https://arxiv.org/pdf/math/0306302 . The pivot screen and order choice are local variants.
A=x-d0^2/(d1-d0). Reject differences small relative to the increment scale;
a failure to the left does not invalidate a right-aligned lower order.
"""

from ..core.registry import register
from ._r9 import Local


@register("accelerators", "aitken_guarded")
class AitkenGuarded(Local):
    """Итерация Эйткена T=x−u²/(v−u), u=y−x, v=z−y. При |v−u|≤pivot_rtol·(|u|+|v|) отбрасываем
    тройку. Возвращаем последний допустимый уровень с тем же правым концом.
    """

    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E7",
        "locator": "§3.9(iii), (3.9.7)",
        "relation": "experimental_variant",
        "implementation_note": "Right-aligned retries and relative pivot criterion added in ARBAC.",
    }
    name = display_name = "aitken_guarded"
    PARAM_SPEC = {
        "order": dict(type="int", min=1, max=32, default=4, short="k"),
        "pivot_rtol": dict(type="str", default="auto", short="pt"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.order = self.params.get("order", 4)
        if type(self.order) != int or not 1 <= self.order <= 32:
            raise ValueError("order outside 1..32")
        self.width = 2 * self.order + 1

    def evaluate(self, row, b):
        """Вычислить оценку по полному окну row в арифметике b, сохранив привязку к правому
        концу.
        """
        tol = self.params.get("pivot_rtol", "auto")
        tau = b.n("1e-" + str(max(2, b.ctx.dps // 2)) if tol == "auto" else tol)
        if b.sign(tau) < 0 or not b.is_finite(tau):
            raise ValueError("bad pivot_rtol")
        value = None
        achieved = 0
        events = []
        for k in range(1, self.order + 1):
            nxt = []
            for j, (x, y, z) in enumerate(zip(row, row[1:], row[2:])):
                if x is None or y is None or z is None:
                    nxt.append(None)
                    continue
                try:
                    dx = b.sub(y, x)
                    dy = b.sub(z, y)
                    den = b.sub(dy, dx)
                    scale = b.add(b.abs_val(dx), b.abs_val(dy))
                    if b.sign(b.sub(b.abs_val(den), b.mul(tau, scale))) <= 0:
                        raise ArithmeticError("pivot_zero_small_or_unresolved")
                    t = b.sub(x, b.mul(dx, b.div(dx, den, "aitken_guarded.pivot")))
                    if not b.is_finite(t):
                        raise ArithmeticError("nonfinite")
                except ArithmeticError as e:
                    t = None
                    events.append((k, j, str(e)))
                nxt.append(t)
            row = nxt
            if row[-1] is None:
                break
            achieved = k
            value = row[-1]
        data = dict(requested_order=self.order, achieved_order=achieved, events=events)
        if not achieved:
            return self._no_estimate(data)
        data["math_status"] = "full_order" if achieved == self.order else "reduced_order"
        return value, data

    @staticmethod
    def _no_estimate(data):
        raise ArithmeticError("aitken_guarded.no_right_triple " + str(data["events"][:3]))
