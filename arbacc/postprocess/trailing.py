"""Right-aligned filters. Output j first becomes available at input j+window-1."""

from collections import deque
from math import fsum
from arbacc.core.postprocess import PostprocessorBase, PostResult
from arbacc.core.registry import register


class TrailingFilter(PostprocessorBase):
    PARAM_SPEC = {"window": dict(type="int", default=3, min=1, short="w")}

    def __init__(self, params=None):
        super().__init__(params)
        self.window = int(self.params.get("window", 3))
        if self.window < 1 or (self.name == "trailing_median" and self.window % 2 == 0):
            raise ValueError("positive window required, odd for median")

    def apply(self, estimates, ctx):
        """Обработать estimates в порядке поступления. Числа должны принадлежать арифметике
        контекста ctx.
        """
        q = deque(maxlen=self.window)
        output = []
        for x in estimates:
            q.append(x)
            if len(q) == self.window:
                output.append(self.evaluate(q, ctx))
        return PostResult(
            self.name,
            dict(self.params),
            output,
            output[-1] if output else None,
            {"first_input_index": self.window - 1, "window": self.window},
        )


@register("postprocess", "trailing_mean")
class TrailingMean(TrailingFilter):
    """Среднее yᵢ=Σⱼ₌₀^(w−1)xᵢ₋ⱼ/w по последним w отсчётам, i≥w−1.

    NIST/SEMATECH. Measures of Location, §1.3.5.1, определение статистики.
    https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm
    """

    name = display_name = "trailing_mean"

    def evaluate(self, q, ctx):
        """Свернуть заполненное окно q в одно число в контексте ctx."""
        if isinstance(q[0], float):
            return fsum(q) / len(q)
        return sum(q, ctx.number(0)) / len(q)


@register("postprocess", "trailing_median")
class TrailingMedian(TrailingFilter):
    """Медиана yᵢ=med(xᵢ₋w₊₁,…,xᵢ) по полному нечётному окну w≥1.

    NIST/SEMATECH. Measures of Location, §1.3.5.1, определение статистики.
    https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm
    """

    name = display_name = "trailing_median"

    def evaluate(self, q, ctx):
        """Свернуть заполненное окно q в одно число в контексте ctx."""
        if hasattr(q[0], "rad"):
            # Interval min/max propagate the uncertainty of overlapping balls.
            ordered = list(q)
            for i in range(1, len(q)):
                for j in range(i, 0, -1):
                    a, b = ordered[j - 1 : j + 1]
                    ordered[j - 1], ordered[j] = a.min(b), a.max(b)
        else:
            ordered = sorted(q)
        return ordered[len(q) // 2]
