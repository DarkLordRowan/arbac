"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 8.2.
"""

from arbacc.core.registry import register
from ._literature import EllWeight, Levin


@register("accelerators", "weniger_s_ell")
class WenigerSEll(EllWeight, Levin):
    """Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β+ℓ)_{k−ℓ−1}. ω — оценка остатка. Индекс в
    фигурных скобках обозначает растущий факториал.
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=61",
        "locator": "Eqs. (8.2-8), (8.2-9), PDF с. 61",
        "relation": "literature_family",
        "implementation_note": "Generalized remainder quotient with integer ell.",
    }
    name = display_name = "weniger_s_ell"
    PARAM_SPEC = {
        **Levin.PARAM_SPEC,
        "ell": {"type": "int", "default": 0, "min": 0, "short": "ell"},
    }
