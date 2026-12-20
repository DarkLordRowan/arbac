"""Rolling order-statistic band, trimming floor((w-1)/10) samples per tail."""

from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "quantile_band")
class QuantileBand(CausalBand):
    """Упорядочиваем w значений, отбрасываем ⌊(w−1)/10⌋ с каждого края. Границы — крайние
    оставшиеся значения.

    Определение ARBAC.
    """

    name = display_name = "quantile_band"
