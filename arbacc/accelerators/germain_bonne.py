"""Collocation in powers of the first forward difference.

https://dlmf.nist.gov/3.3 — interpolation basis.
"""

from arbacc.core.registry import register
from ._literature import Model


@register("accelerators", "germain_bonne")
class GermainBonne(Model):
    """Коллокация по разностям. Решаем sᵢ=S+Σⱼcⱼ(Δsᵢ)ʲ для j=1…k. Идентификатор исторический,
    ссылка относится к интерполяции.
    """

    LITERATURE = {
        "citation": "NIST DLMF. Interpolation",
        "url": "https://dlmf.nist.gov/3.3",
        "locator": "§3.3(i), модель интерполяции по узлам Δs реализована в ARBAC",
        "relation": "literature_family",
        "implementation_note": "Collocation in powers of the first forward difference.",
    }
    name = display_name = "germain_bonne"

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return super().required_input(state) + int(self.order > 0)

    def system(self, v, n, a):
        """Собрать матрицу и правую часть по окну v с позиции n ≥ 0 в арифметике a."""
        rows = [
            [a.num(1)] + [a.pow(a.sub(y, x), a.num(j)) for j in range(1, self.order + 1)]
            for x, y in zip(v, v[1:])
        ]
        return rows, v[:-1]
