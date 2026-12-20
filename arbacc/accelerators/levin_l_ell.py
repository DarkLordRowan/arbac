"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 7.1.
"""

from arbacc.core.registry import register
from ._literature import EllWeight, Levin


@register("accelerators", "levin_l_ell")
class LevinLEll(EllWeight, Levin):
    """Частное Левина Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(n+β)^(k−ℓ−1). ω — оценка остатка."""

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=44",
        "locator": "Eqs. (7.1-8), (7.1-9), PDF с. 44–45",
        "relation": "literature_family",
        "implementation_note": "Generalized remainder quotient with integer ell.",
    }
    name = display_name = "levin_l_ell"
    PARAM_SPEC = {
        **Levin.PARAM_SPEC,
        "ell": {"type": "int", "default": 0, "min": 0, "short": "ell"},
    }
