"""Weniger B four-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.1.
"""

from arbacc.core.registry import register
from ._literature import BC


@register("accelerators", "weniger_b")
class WenigerB(BC):
    """Итерация B. Пусть x,y,z — три последовательные разности. L=x²(z−y), R=y²(y−x). Новая оценка
    s₀+xL/(L−R).
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=88",
        "locator": "Eq. (11.1-5), PDF с. 88",
        "relation": "literature_family",
        "implementation_note": "Weniger B four-point iteration.",
    }
    name = display_name = "weniger_b"
