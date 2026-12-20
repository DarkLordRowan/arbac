"""mu three-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.2.
"""

from arbacc.core.registry import register
from ._literature import WeightedTriple


@register("accelerators", "weniger_mu")
class WenigerMu(WeightedTriple):
    """Трёхточечная итерация. При x=Δs₀, y=Δs₁ вычисляем s₁−txy/((t+1)y−tx), t=ζ+n−j, j — уровень с
    нуля.
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/pdf/math/0306302#page=91",
        "locator": "Eq. (11.2-3), PDF с. 91",
        "relation": "literature_family",
        "implementation_note": "mu three-point iteration.",
    }
    name = display_name = "weniger_mu"
    parameter = "zeta"
    level_shift = -1
    PARAM_SPEC = {
        **WeightedTriple.PARAM_SPEC,
        parameter: {"type": "str", "default": "1", "short": "shift"},
    }
