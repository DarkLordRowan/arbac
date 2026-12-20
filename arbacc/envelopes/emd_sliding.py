"""Local maximum absolute residual around a trailing mean. EMD-compatible ID."""

from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "emd")
class EMDSliding(CausalBand):
    """Локальная полоса c±max|xᵢ−cᵢ| по окну с подвижным средним c. Имя emd историческое.
    Разложение на эмпирические моды здесь не выполняется.

    Определение ARBAC.
    """

    name = display_name = "emd"
    PARAM_SPEC = {**CausalBand.PARAM_SPEC, "window": dict(type="int", min=3, default=15, short="w")}
