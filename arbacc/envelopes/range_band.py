"""Rolling sample minimum and maximum."""

from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "range_band")
class RangeBand(CausalBand):
    """Границы [min xᵢ, max xᵢ] в скользящем окне. Амплитуда равна половине размаха.

    Определение ARBAC.
    """

    name = display_name = "range_band"
