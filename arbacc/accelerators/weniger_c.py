"""Weniger C four-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.1.
"""

from arbacc.core.registry import register
from ._literature import BC


@register("accelerators", "weniger_c")
class WenigerC(BC):
    """Итерация C. Пусть x,y,z — три последовательные разности. L=y²(z−y), R=z²(y−x). Новая оценка
    s₂+zL/(L−R).
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=89",
        "locator": "Eq. (11.1-12), PDF с. 89",
        "relation": "literature_family",
        "implementation_note": "Weniger C four-point iteration.",
    }
    name = display_name = "weniger_c"
