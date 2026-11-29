"""Truncated odd Hilbert FIR on causal residuals. Display at the filter center."""
from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "hilbert")
class HilbertSliding(CausalBand):
    name = display_name = "hilbert"
