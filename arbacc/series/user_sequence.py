"""User-defined sequence samples, never interpreted as additive terms."""

from arbacc.core.series import SequenceBase
from arbacc.core.registry import register
from arbacc.core.numeric_expression import numeric_expression


@register("series", "sequence_formula")
class FormulaSequence(SequenceBase):
    """sₙ=f(n) по выражению пользователя с n≥0. Доступны только операции из
    core.numeric_expression.

    Определение ARBAC.
    """

    name = display_name = "sequence_formula"
    PARAM_SPEC = {
        "expression": {"type": "str", "default": "1+1/(n+1)", "short": "expr", "hidden": True}
    }

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        return numeric_expression(self.params.get("expression", "1+1/(n+1)"), ctx, n=ctx.number(n))


@register("series", "sequence_values")
class ValuesSequence(SequenceBase):
    """sₙ — элемент списка с индексом n. Передаётся без накопления суммы.

    Определение ARBAC.
    """

    name = display_name = "sequence_values"
    PARAM_SPEC = {
        "values": {"type": "str", "default": "2,1.5,1.25", "short": "vals", "hidden": True}
    }

    def __init__(self, params, **kwargs):
        super().__init__(params, **kwargs)
        self.values = [x.strip() for x in self.params.get("values", "2,1.5,1.25").split(",")]
        if not all(self.values):
            raise ValueError("empty sequence value")

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        if n >= len(self.values):
            raise IndexError("sequence_values: input exhausted")
        v = ctx.number(self.values[n])
        if not ctx.backend.is_finite(v, ctx.dps):
            raise ArithmeticError("nonfinite sample")
        return v


from arbacc.core.user_numeric import NumericInput, input_specs


@register("series", "sequence_csv")
class CSVSequence(SequenceBase):
    """sₙ — очередное числовое значение выбранного столбца CSV. Повторного суммирования нет.

    Определение ARBAC.
    """

    name = display_name = "sequence_csv"
    PARAM_SPEC = {
        "path": dict(type="file", default="", required=True, hidden=True),
        "column": dict(type="str", default="", hidden=True),
    }

    def __init__(self, params, exact_sum=None):
        super().__init__(params, exact_sum)
        self.input = None

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        if self.input is None:
            if not self.params.get("path"):
                raise ValueError("path required")
            self.input = NumericInput(
                {"sample_csv": self.params["path"], "sample_column": self.params.get("column", "")},
                "sample",
            )
        return self.input.at(n, ctx)


class CallableSequence(SequenceBase):
    """Trusted Python API, not a serialized GUI/plugin source."""

    def __init__(self, fn, exact_sum=None):
        super().__init__({}, exact_sum)
        self.input = NumericInput({"sample_callable": fn}, "sample")

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        return self.input.at(n, ctx)
