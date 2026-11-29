"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 7.1.
"""
from arbacc.core.registry import register
from ._literature import EllWeight, Levin


@register("accelerators","levin_l_ell")
class LevinLEll(EllWeight, Levin):
    """Generalized remainder quotient with integer ell."""
    LITERATURE = {'citation': 'Generalized remainder quotient with integer ell.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eqs. (7.1-8), (7.1-9)', 'relation': 'literature_family', 'implementation_note': 'Generalized remainder quotient with integer ell.'}
    name = display_name = "levin_l_ell"
    PARAM_SPEC = {**Levin.PARAM_SPEC,"ell":{"type":"int","default":0,"min":0,"short":"ell"}}
