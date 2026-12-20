"""G transformation with user-supplied auxiliary sequence.

https://doi.org/10.1137/0708037 — Gray, Atchison and McWilliams (1971).
"""

from arbacc.core.registry import register
from ._literature import Model


@register("accelerators", "gray_g")
class GrayG(Model):
    """G-преобразование. В системе sᵢ=S+Σⱼcⱼxᵢ₊ⱼ используются сдвиги вспомогательной
    последовательности x, 0≤j<k.
    """

    LITERATURE = {
        "citation": "H. L. Gray, T. A. Atchison, G. V. McWilliams. Higher Order G-Transformation. SIAM J. Numer. Anal. 8 (1971)",
        "url": "https://doi.org/10.1137/0708037",
        "locator": "с. 365–381",
        "relation": "literature_family",
        "implementation_note": "G transformation with user-supplied auxiliary sequence.",
    }
    name = display_name = "gray_g"
    PARAM_SPEC = {**Model.PARAM_SPEC, "auxiliary": {"type": "str", "default": "", "short": "x"}}

    def system(self, v, n, a):
        """Собрать матрицу и правую часть по окну v с позиции n ≥ 0 в арифметике a."""
        x = [
            a.num(item.strip())
            for item in self.params.get("auxiliary", "").split(",")
            if item.strip()
        ]
        if len(x) < n + 2 * self.order:
            raise ValueError("supply at least n+2*order auxiliary values")
        return [[a.num(1)] + x[n + i : n + i + self.order] for i in range(len(v))], v
