"""Linear factorial finite-difference transform P.

https://arxiv.org/pdf/math/0306302 — section 9.4.
"""
from arbacc.core.registry import register
from ._literature import LinearFactorial


@register("accelerators","weniger_linear_p")
class WenigerLinearP(LinearFactorial):
    """Linear factorial finite-difference transform P."""
    LITERATURE = {'citation': 'Linear factorial finite-difference transform P.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'section 9.4', 'relation': 'literature_family', 'implementation_note': 'Linear factorial finite-difference transform P.'}
    name = display_name = "weniger_linear_p"
    parameter = "zeta"
    PARAM_SPEC = {**LinearFactorial.PARAM_SPEC,parameter:{"type":"str","default":"1","short":"shift"}}
