"""Linear factorial finite-difference transform F.

https://arxiv.org/pdf/math/0306302 — section 8.4.
"""
from arbacc.core.registry import register
from ._literature import LinearFactorial


@register("accelerators","weniger_linear_f")
class WenigerLinearF(LinearFactorial):
    """Linear factorial finite-difference transform F."""
    LITERATURE = {'citation': 'Linear factorial finite-difference transform F.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'section 8.4', 'relation': 'literature_family', 'implementation_note': 'Linear factorial finite-difference transform F.'}
    name = display_name = "weniger_linear_f"
    parameter = "alpha"
    PARAM_SPEC = {**LinearFactorial.PARAM_SPEC,parameter:{"type":"str","default":"1","short":"shift"}}
