"""Linear factorial finite-difference transform F.

https://arxiv.org/pdf/math/0306302 — section 8.4.
"""

from arbacc.core.registry import register
from ._literature import LinearFactorial


@register("accelerators", "weniger_linear_f")
class WenigerLinearF(LinearFactorial):
    """Линейное F. Сумма wⱼsₙ₊ⱼ с wⱼ=(−1)^(k−j) C(k,j) (α+n+j)ₖ/k!, где (z)ₖ — растущий факториал."""

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=63",
        "locator": "section 8.4, PDF с. 63–64",
        "relation": "literature_family",
        "implementation_note": "Linear factorial finite-difference transform F.",
    }
    name = display_name = "weniger_linear_f"
    parameter = "alpha"
    PARAM_SPEC = {
        **LinearFactorial.PARAM_SPEC,
        parameter: {"type": "str", "default": "1", "short": "shift"},
    }
