"""Publication-correct name for legacy levin_sidi_m.

E.J. Weniger (1989), Eqs. (9.2-5), (9.2-6), (9.4-1).
This is NOT an additional mathematical algorithm. Legacy registration preserved.
"""

from arbacc.core.registry import register
from arbacc.accelerators.additional_transforms import LevinSidiM


@register("accelerators", "weniger_m")
class WenigerM(LevinSidiM):
    """Взвешенное частное Δᵏ(Ps/ω)/Δᵏ(P/ω), P(n)=(−n−γ)_{k−1}. ω — оценка остатка. Индекс в
    фигурных скобках обозначает растущий факториал.
    """

    LITERATURE = {
        "citation": "E. J. Weniger. Nonlinear Sequence Transformations for the Acceleration of Convergence and the Summation of Divergent Series. Computer Physics Reports 10 (1989), 189–371",
        "url": "https://arxiv.org/abs/math/0306302",
        "locator": "(9.2-5), (9.2-6), PDF с. 68–69",
        "relation": "alias",
        "implementation_note": "Published-name alias for legacy levin_sidi_m; not an independent algorithm.",
    }
    name = display_name = "weniger_m"
