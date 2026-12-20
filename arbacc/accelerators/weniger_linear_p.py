"""Linear factorial finite-difference transform P.

https://arxiv.org/pdf/math/0306302 — section 9.4.
"""

from arbacc.core.registry import register
from ._literature import LinearFactorial


@register("accelerators", "weniger_linear_p")
class WenigerLinearP(LinearFactorial):
    """Линейное P. Сумма wⱼsₙ₊ⱼ с wⱼ=(−1)ʲ C(k,j) (−ζ−n−j)ₖ/k!, где (z)ₖ — растущий факториал."""

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=71",
        "locator": "section 9.4, PDF с. 71–73",
        "relation": "literature_family",
        "implementation_note": "Linear factorial finite-difference transform P.",
    }
    name = display_name = "weniger_linear_p"
    parameter = "zeta"
    PARAM_SPEC = {
        **LinearFactorial.PARAM_SPEC,
        parameter: {"type": "str", "default": "1", "short": "shift"},
    }
