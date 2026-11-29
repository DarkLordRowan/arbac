"""Weniger C four-point iteration.

https://arxiv.org/pdf/math/0306302 — section 11.1.
"""
from arbacc.core.registry import register
from ._literature import BC


@register("accelerators","weniger_c")
class WenigerC(BC):
    """Weniger C four-point iteration."""
    LITERATURE = {'citation': 'Weniger C four-point iteration.', 'url': 'https://arxiv.org/pdf/math/0306302', 'locator': 'Eq. (11.1-12)', 'relation': 'literature_family', 'implementation_note': 'Weniger C four-point iteration.'}
    name = display_name = "weniger_c"
