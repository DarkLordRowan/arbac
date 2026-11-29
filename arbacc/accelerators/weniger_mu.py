"""mu three-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.2.
"""
from arbacc.core.registry import register
from ._literature import WeightedTriple


@register("accelerators","weniger_mu")
class WenigerMu(WeightedTriple):
    """mu three-point iteration."""
    LITERATURE = {'citation': 'mu three-point iteration.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eq. (11.2-3)', 'relation': 'literature_family', 'implementation_note': 'mu three-point iteration.'}
    name = display_name = "weniger_mu"
    parameter = "zeta"
    level_shift = -1
    PARAM_SPEC = {**WeightedTriple.PARAM_SPEC,parameter:{"type":"str","default":"1","short":"shift"}}
