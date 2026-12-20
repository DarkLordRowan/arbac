"""E transform for h^j,h^(2j),...,h^(kj) using factored shifts.
A. Fdil, Applicationes Mathematicae 24 (1997) 393–413, §1,
https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf.
Each stage applies (S-h^r I)/(1-h^r) with S the unit shift.
A reciprocal form avoids forming growing powers; signed h allowed.
For 0<h<1 this is algebraically the existing geometric Richardson transform.
"""

from ._r9 import Local
from ..core.registry import register


def eliminate(row, h, b):
    """Исключить степени h из окна row в арифметике b. Конечное h≠0 и hʲ≠1 на каждом уровне
    j.
    """
    if not b.is_finite(h) or not b.sign(h):
        raise ArithmeticError("geometric.zero_or_unresolved_ratio")
    inv = b.sign(b.sub(b.abs_val(h), b.one)) > 0
    q = b.div(b.one, h, "geometric.reciprocal") if inv else h
    power = b.one
    for level in range(1, len(row)):
        power = b.mul(power, q)
        den = b.sub(b.one, power)
        row = [
            b.div(
                b.sub(x, b.mul(power, y)) if inv else b.sub(y, b.mul(power, x)),
                den,
                f"geometric.level_{level}",
            )
            for x, y in zip(row, row[1:])
        ]
    return row[0]


@register("accelerators", "geometric_elimination")
class GeometricElimination(Local):
    """Геометрическая модель. На уровне r применяем (sₙ₊₁−hʳsₙ)/(1−hʳ), исключая ошибку h^(rn).
    Нулевые знаменатели недопустимы.
    """

    LITERATURE = {
        "citation": "A. Fdil, Some results on convergence acceleration for the E-algorithm, 1997",
        "url": "https://matwbn.icm.edu.pl/ksiazki/zm/zm24/zm2443.pdf",
        "locator": "§1, с. 393–413",
        "relation": "local_variant",
        "implementation_note": "Factored geometric error basis with reciprocal scaling for growing powers.",
    }
    name = display_name = "geometric_elimination"
    PARAM_SPEC = {
        "order": dict(type="int", min=1, max=20, default=2, short="k"),
        "ratio": dict(type="str", default="2", short="h"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.order = self.params.get("order", 2)
        if type(self.order) != int or not 1 <= self.order <= 20:
            raise ValueError("order outside 1..20")
        self.width = self.order + 1

    def evaluate(self, w, b):
        """Вычислить оценку по полному окну w в арифметике b, сохранив привязку к правому
        концу.
        """
        return eliminate(w, b.n(self.params.get("ratio", "2")), b), {"order": self.order}
