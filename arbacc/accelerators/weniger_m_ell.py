"""Generalized remainder quotient with integer ell.

https://arxiv.org/pdf/math/0306302 — section 9.2.
"""
from arbacc.core.registry import register
from ._literature import EllWeight, LevinSidiM


@register("accelerators","weniger_m_ell")
class WenigerMEll(EllWeight, LevinSidiM):
    """Generalized remainder quotient with integer ell."""
    LITERATURE = {'citation': 'Generalized remainder quotient with integer ell.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eqs. (9.2-7), (9.2-8)', 'relation': 'literature_family', 'implementation_note': 'Generalized remainder quotient with integer ell.'}
    name = display_name = "weniger_m_ell"
    PARAM_SPEC = {**LevinSidiM.PARAM_SPEC,"ell":{"type":"int","default":0,"min":0,"short":"ell"}}
