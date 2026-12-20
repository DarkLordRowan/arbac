"""Geometric E with a ratio inferred from the three preceding samples.
A. Fdil, Applicationes Mathematicae 24 (1997) 393–413, §1,
https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf
Experimental ARBAC rule: estimate h=(x2-x1)/(x1-x0) strictly before
the k+1 extrapolation nodes. This is a local model, not an error bound.
"""

from .geometric_elimination import GeometricElimination, eliminate
from ..core.registry import register


@register("accelerators", "geometric_local")
class GeometricLocal(GeometricElimination):
    """Оцениваем h=(s₂−s₁)/(s₁−s₀) на первых трёх точках. На следующих точках исключаем степени
    h по формуле (sₙ₊₁−hʳsₙ)/(1−hʳ). Требуются ненулевые знаменатели.
    """

    LITERATURE = {
        "citation": "A. Fdil, Some results on convergence acceleration for the E-algorithm, 1997",
        "url": "https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf",
        "locator": "§1, с. 393–413",
        "relation": "experimental_variant",
        "implementation_note": "The disjoint three-sample ratio estimator is an ARBAC extension.",
    }
    name = display_name = "geometric_local"
    PARAM_SPEC = {"order": GeometricElimination.PARAM_SPEC["order"]}

    def __init__(self, params=None):
        super().__init__(params)
        self.width += 3

    def evaluate(self, w, b):
        """Вычислить оценку по полному окну w в арифметике b, сохранив привязку к правому
        концу.
        """
        h = b.div(b.sub(w[2], w[1]), b.sub(w[1], w[0]), "geometric_local.ratio")
        return eliminate(w[3:], h, b), {"order": self.order, "ratio_source": "preceding_three"}
