"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 9.2.
"""

from arbacc.core.registry import register
from ._literature import EllWeight, LevinSidiM


@register("accelerators", "weniger_m_ell")
class WenigerMEll(EllWeight, LevinSidiM):
    """Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(−n−γ+ℓ)_{k−ℓ−1}. ω — оценка остатка. Индекс в
    фигурных скобках обозначает растущий факториал.
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302",
        "locator": "Eqs. (9.2-7), (9.2-8), PDF с. 69",
        "relation": "literature_family",
        "implementation_note": "Generalized remainder quotient with integer ell.",
    }
    name = display_name = "weniger_m_ell"
    PARAM_SPEC = {
        **LevinSidiM.PARAM_SPEC,
        "ell": {"type": "int", "default": 0, "min": 0, "short": "ell"},
    }
