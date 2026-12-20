"""One-sided bands, no lookahead or subtraction of a known limit.
Hampel identifier: https://www.mathworks.com/help/signal/ref/hampel.html
Quantiles, type 7: https://search.r-project.org/R/refmans/stats/html/quantile.html
The extrema band is local and delayed by one sample. It is not a full EMD sift.
"""

from arbacc.core.registry import register
from ._causal import CausalBand


@register("envelopes", "mad_band")
class MadBand(CausalBand):
    """Полоса c±3·med|x−c|, c=med(x). Коэффициент 3 выбран в проекте.

    NIST Dataplot. Median Absolute Deviation, Definition.
    https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm
    """

    name = display_name = "mad_band"


@register("envelopes", "turning_band")
class TurningBand(CausalBand):
    """Границы — минимум локальных впадин и максимум вершин. Экстремум подтверждается правым
    соседом. Нужны оба типа точек.

    Определение ARBAC.
    """

    name = display_name = "turning_band"


@register("envelopes", "predictive_quantile")
class PredictiveQuantile(CausalBand):
    """Q₀.₁ и Q₀.₉ вычисляются линейной интерполяцией по предыдущему окну. Выход текущей точки
    проверяется с учётом радиусов.

    Определение ARBAC.
    """

    name = display_name = "predictive_quantile"
