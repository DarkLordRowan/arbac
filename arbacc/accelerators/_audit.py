"""Opt-in arithmetic events, one JSONL file per process."""

import ast
from collections import Counter
from copy import copy
from functools import lru_cache, wraps
import json
import os
from pathlib import Path
import sys


@lru_cache(maxsize=128)
def denominator_tests(filename):
    """Index sign tests of expressions also used as divisors in that function."""
    try:
        tree = ast.parse(Path(filename).read_text(encoding="utf-8-sig"))
    except (SyntaxError, OSError):
        return set()
    sites = set()
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef):
            continue
        calls = [
            node
            for node in ast.walk(function)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        ]
        divisors = {
            ast.dump(node.args[1])
            for node in calls
            if node.func.attr == "div" and len(node.args) >= 2
        }
        for node in calls:
            if node.func.attr == "sign" and node.args and ast.dump(node.args[0]) in divisors:
                sites.add(node.lineno)
    return sites


class ObservedBackend:
    def __init__(self, backend, counts):
        self.original = backend
        self.counts = counts

    def __getattr__(self, name):
        return getattr(self.original, name)

    def record(self, op, value):
        """Зафиксировать операцию op и проверяемое значение value в счётчиках."""
        frame = sys._getframe(2)
        if op == "zero_sign_test" and frame.f_lineno in denominator_tests(frame.f_code.co_filename):
            op = "denominator_test"
        kind = "exact_zero" if value == 0 else "unresolved_sign"
        loc = (frame.f_globals["__name__"], frame.f_code.co_name, frame.f_lineno)
        self.counts[(op, kind, *loc)] += 1

    def sign(self, value, dps):
        """Проверить знак числа value при рабочей точности dps>0."""
        result = self.original.sign(value, dps)
        if result == 0:
            self.record("zero_sign_test", value)
        return result

    def div(self, numerator, denominator, dps):
        """Разделить numerator на ненулевой denominator при dps>0 и зарегистрировать событие."""
        if self.original.sign(denominator, dps) == 0:
            self.record("division_attempt", denominator)
        return self.original.div(numerator, denominator, dps)


def instrument(step):
    """Обернуть функцию шага step для учёта арифметических событий в текущем контексте."""

    @wraps(step)
    def wrapped(self, source, state, ctx):
        folder = os.environ.get("ARBAC_EVENT_DIR")
        if not folder or isinstance(ctx.backend, ObservedBackend):
            return step(self, source, state, ctx)
        counts = Counter()
        observed = copy(ctx)
        object.__setattr__(observed, "backend", ObservedBackend(ctx.backend, counts))
        status = "returned"
        try:
            out = step(self, source, state, observed)
            status = out.extra.get("math_status", status)
            return out
        except Exception as exc:
            status = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            if counts or status not in ("returned", "full_order", "identity_order_zero"):
                path = Path(folder)
                path.mkdir(parents=True, exist_ok=True)
                row = dict(
                    method=self.name,
                    params=self.params,
                    iteration=state.iteration,
                    backend=ctx.backend.name,
                    precision=ctx.dps,
                    status=status,
                    context=ctx.extra.get("audit_case"),
                    events=[[*key, count] for key, count in counts.items()],
                )
                with (path / f"events-{os.getpid()}.jsonl").open("a", encoding="utf8") as log:
                    log.write(json.dumps(row, default=str) + "\n")

    return wrapped
