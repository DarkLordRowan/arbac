"""lambda three-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.2.
"""
from arbacc.core.registry import register
from ._literature import WeightedTriple


@register("accelerators","weniger_lambda")
class WenigerLambda(WeightedTriple):
    """lambda three-point iteration."""
    LITERATURE = {'citation': 'lambda three-point iteration.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eq. (11.2-1)', 'relation': 'literature_family', 'implementation_note': 'lambda three-point iteration.'}
    name = display_name = "weniger_lambda"
    parameter = "beta"
    level_shift = 0
    PARAM_SPEC = {**WeightedTriple.PARAM_SPEC,parameter:{"type":"str","default":"1","short":"shift"}}
