"""Moving step-h factorial weights; consecutive original terms for omega."""

from arbacc.core.registry import register
from .direct import Weniger
from .levin_strided import LevinStrided


@register("accelerators", "weniger_strided")
class WenigerStrided(LevinStrided):
    """Венигер с шагом h=stride. T=Δₕᵏ(Ps/ω)/Δₕᵏ(P/ω), P(n)=(n+β)_{k−1} — растущий факториал."""

    LITERATURE = {
        "citation": "NIST DLMF, Weniger factorial weights",
        "url": "https://dlmf.nist.gov/3.9.E16",
        "locator": "3.9.13 and 3.9.16",
        "relation": "local_extension",
        "implementation_note": "Evaluate the rising-factorial weights at spaced indices; h=1 recovers Weniger.",
    }
    name = display_name = "weniger_strided"
    weight = Weniger.weight
