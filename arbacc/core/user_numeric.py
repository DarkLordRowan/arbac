"""User functions: restricted expressions/lambda syntax, decimal CSV, or trusted API callable.
Callables take (ctx, **variables); only use in-process, not JSON or batch IDs.
"""

import csv
from pathlib import Path
from .numeric_expression import numeric_expression


def input_specs(prefix, default=""):
    """Построить поля внешнего ввода для строкового префикса prefix. default — начальное
    выражение или пустая строка.
    """
    return {
        prefix + "_expression": {
            "type": "str",
            "default": default,
            "hidden": True,
            "hint": "expression or lambda n: expression; variables n,k,beta,alpha",
        },
        prefix + "_values": {"type": "str", "default": "", "hidden": True},
        prefix + "_csv": {"type": "file", "default": "", "hidden": True},
        prefix + "_column": {
            "type": "str",
            "default": "",
            "hidden": True,
            "hint": "CSV header; blank = first column without header",
        },
    }


class NumericInput:
    def __init__(self, params, prefix, default=None):
        self.expr = params.get(prefix + "_expression") or ""
        self.fn = params.get(prefix + "_callable")
        raw = params.get(prefix + "_values") or ""
        path = params.get(prefix + "_csv") or ""
        self.values = []
        if sum(bool(x) for x in (self.expr, self.fn, raw, path)) > 1:
            raise ValueError("choose one input for " + prefix)
        if self.fn is not None and not callable(self.fn):
            raise TypeError("expected callable")
        if raw:
            self.values = [v.strip() for v in raw.split(",")] if isinstance(raw, str) else list(raw)
        if path:
            with Path(path).open(encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                col = params.get(prefix + "_column") or ""
                i = 0
                if col:
                    i = next(reader).index(col)
                self.values = [row[i].strip() for row in reader if row]
            if not self.values:
                raise ValueError("empty CSV " + str(path))
        if any(str(v).strip() == "" for v in self.values):
            raise ValueError("empty input value")
        if not self and default is not None:
            self.expr = default

    def __bool__(self):
        return bool(self.expr or self.fn or self.values)

    def at(self, index, ctx, **variables):
        """Вычислить элемент с целым индексом index ≥ 0 в контексте ctx. variables содержит
        дополнительные параметры выражения.
        """
        if self.fn is not None:
            v = ctx.number(self.fn(ctx, n=ctx.number(index), **variables))
        elif self.expr:
            v = numeric_expression(self.expr, ctx, n=ctx.number(index), **variables)
        else:
            if not 0 <= index < len(self.values):
                raise IndexError("auxiliary input exhausted at " + str(index))
            v = ctx.number(self.values[index])
        if not ctx.backend.is_finite(v, ctx.dps):
            raise ArithmeticError("nonfinite user input")
        return v
