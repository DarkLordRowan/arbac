"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 8.2.
"""
from arbacc.core.registry import register
from ._literature import EllWeight, Levin


@register("accelerators","weniger_s_ell")
class WenigerSEll(EllWeight, Levin):
    """Generalized remainder quotient with integer ell."""
    LITERATURE = {'citation': 'Generalized remainder quotient with integer ell.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eqs. (8.2-8), (8.2-9)', 'relation': 'literature_family', 'implementation_note': 'Generalized remainder quotient with integer ell.'}
    name = display_name = "weniger_s_ell"
    PARAM_SPEC = {**Levin.PARAM_SPEC,"ell":{"type":"int","default":0,"min":0,"short":"ell"}}
