"""sigma three-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.2.
"""
from arbacc.core.registry import register
from ._literature import WeightedTriple


@register("accelerators","weniger_sigma")
class WenigerSigma(WeightedTriple):
    """sigma three-point iteration."""
    LITERATURE = {'citation': 'sigma three-point iteration.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eq. (11.2-2)', 'relation': 'literature_family', 'implementation_note': 'sigma three-point iteration.'}
    name = display_name = "weniger_sigma"
    parameter = "alpha"
    level_shift = 1
    PARAM_SPEC = {**WeightedTriple.PARAM_SPEC,parameter:{"type":"str","default":"1","short":"shift"}}
