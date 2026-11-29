"""Rolling sample minimum and maximum."""
from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "range_band")
class RangeBand(CausalBand):
    name = display_name = "range_band"
