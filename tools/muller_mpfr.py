"""Проверка двух наборов Парфенова и Крейнина на последовательности Мюллера.

Из корня проекта выполните python -m tools.muller_mpfr --out out/muller.
Основная траектория заканчивается при первом срыве. Остальные окна
обрабатываются независимо и помечаются как диагностические.
"""

import argparse
import csv
import json
import platform
from fractions import Fraction
from pathlib import Path

import gmpy2 as g

import arbacc.accelerators  # noqa: F401  регистрация алгоритмов
import arbacc.series  # noqa: F401  регистрация рекурсии
from arbacc.core import AlgoState, Context, get

PLAN = Path(__file__).with_suffix(".json")


class Arithmetic:
    """Операции шести конфигураций в активном контексте MPFR.

    Параметр d задаёт число десятичных цифр для интерфейса ARBAC.
    Точность округления задаётся числом битов при входе в контекст.
    Аргументы a, b — операнды текущей точности, b при делении ненулевой.
    x — проверяемое число. Параметр mode допускает только nearest.
    Для F32 и F64 не пересчитываем число битов через dps.
    """

    name = "mpfr"

    def activate(self, d):
        self.bits = g.get_context().precision

    def set_rounding(self, mode):
        if mode != "nearest" or g.get_context().round != g.RoundToNearest:
            raise ValueError("This experiment uses round to nearest, ties to even")

    def check(self, x):
        if not isinstance(x, g.mpfr) or x.precision != self.bits:
            raise TypeError("Unexpected value or precision")
        if not g.is_finite(x):
            raise FloatingPointError("nonfinite")
        return x

    def number(self, x, d):
        if isinstance(x, float):
            raise TypeError("Use exact inputs, not Python floats")
        return self.check(g.mpfr(x))

    def add(self, a, b, d):
        return self.check(a + b)

    def sub(self, a, b, d):
        return self.check(a - b)

    def mul(self, a, b, d):
        return self.check(a * b)

    def div(self, a, b, d):
        if not b:
            raise ZeroDivisionError
        return self.check(a / b)

    def sign(self, x, d):
        return g.sign(x)

    def abs_val(self, x, d):
        return self.check(abs(x))

    def is_finite(self, x, d):
        return g.is_finite(x)


class Prefix:
    """Доступ только к x[0], …, x[m-1], m от 1 до длины последовательности."""

    kind = "sequence"

    def __init__(self, x, m):
        self.x = x[:m]
        self.last = -1

    def get(self, n):
        if not 0 <= n < len(self.x):
            raise IndexError(n)
        self.last = max(n, self.last)
        return self.x[n]

    def extend_to(self, n):
        self.get(n)

    def __len__(self):
        return len(self.x)


def orbit(ctx, count):
    """Первые count ≥ 2 членов rump_seq3 в MPFR и сверка с буквальной записью рекурсии из tools/README.md."""
    source = get("series", "rump_seq3")({"evaluation": "backend"}).build_stream(ctx)
    x = [ctx.backend.check(source.get(i)) for i in range(count)]
    f = g.mpfr
    y = [f(g.mpq(11, 2)), f(g.mpq(61, 11))]
    for i in range(2, count):
        y.append(f(111) - (f(1130) - f(3000) / y[-2]) / y[-1])
    if x != y:
        raise RuntimeError("The two recurrences disagree")
    return x


def attempt(model, x, m, index, ctx):
    """Вычислить одно окно с нулевым индексом index и бюджетом m."""
    src = Prefix(x, m)
    state = AlgoState(iteration=index)
    if model.required_input(state) != m:
        raise ValueError("Bad grid")
    ctx.extra.clear()
    g.get_context().clear_flags()
    try:
        out = model.step(src, state, ctx)
        status = out.extra["math_status"]
        value = ctx.backend.check(out.estimate)
        if status == "full_order":
            if src.last != m - 1:
                raise RuntimeError("Wrong number of samples")
            if (
                model.name.startswith("sidi")
                and ctx.extra["dense"]["solver"] != "gauss_jordan"
            ):
                raise RuntimeError("Wrong Sidi solver")
        return (
            status,
            value,
            out.extra.get(
                "achieved_order", model.order if status == "full_order" else 0
            ),
        )
    except ZeroDivisionError:
        return "zero_denominator", None, 0
    except FloatingPointError:
        return "overflow" if g.get_context().overflow else "nonfinite", None, 0
    except ArithmeticError as exc:
        if "pivot" not in str(exc):
            raise
        return str(exc), None, 0


def rational(x):
    """Точное рациональное представление конечного числа MPFR."""
    return Fraction(*map(int, x.as_integer_ratio()))


def decimal(x):
    """Округление для экспорта. Критерии проверяются до форматирования."""
    if x is None:
        return ""
    with g.context(precision=500):
        return format(g.mpfr(g.mpq(x.numerator, x.denominator)), ".112g")


def run_mode(plan, mode):
    """Рассчитать все окна для одного режима из muller_mpfr.json."""
    d, b = plan["modes"][mode]
    config = (
        g.ieee(int(mode[1:]))
        if mode.startswith("F")
        else g.context(precision=b, round=g.RoundToNearest)
    )
    if config.precision != b:
        raise ValueError("Wrong bit count")
    rows = []
    with config:
        ctx = Context(Arithmetic(), d)
        x = orbit(ctx, max(plan["budgets"]))
        for spec in [dict(code="X", first=1, step=1), *plan["algorithms"]]:
            code = spec["code"]
            if code != "X":
                model = get("accelerators", spec["method"])(spec["params"])
            stopped = False
            for i, m in enumerate(range(spec["first"], len(x) + 1, spec["step"])):
                status, v, order = (
                    ("full_order", x[m - 1], 0)
                    if code == "X"
                    else attempt(model, x, m, i, ctx)
                )
                success = status == "full_order"
                u = rational(v) if success else None
                raw = rational(x[m - 1])
                rows.append(
                    dict(
                        mode=mode,
                        bits=b,
                        code=code,
                        m=m,
                        status=status,
                        after_break=int(stopped),
                        order_actual=order,
                        returned=str(v) if v is not None else "",
                        fraction=u,
                        raw_fraction=raw,
                        D6=abs(u - 6) if success else None,
                        D100=abs(u - 100) if success else None,
                        raw_D6=abs(raw - 6),
                    )
                )
                stopped = stopped or not success
    return rows


def summary(group, budget):
    """Основные метрики до первого срыва. При равенстве ошибок берётся первое m."""
    data = [r for r in group if r["m"] <= budget and not r["after_break"]]
    valid = [r for r in data if r["D6"] is not None]
    fail = next((r for r in data if r["D6"] is None), {})
    best = min(valid, key=lambda r: r["D6"], default={})

    def first(test):
        return next((r["m"] for r in valid if test(r)), None)

    def series(test):
        return next(
            (
                r["m"]
                for i, r in enumerate(valid[:-2])
                if all(test(x) for x in valid[i : i + 3])
            ),
            None,
        )

    entry = first(lambda r: r["D6"] <= Fraction(3, 50))
    gain = ""
    if best and best["D6"] and best["raw_D6"]:
        ratio = best["raw_D6"] / best["D6"]
        with g.context(precision=500):
            gain = format(
                g.log10(g.mpfr(g.mpq(ratio.numerator, ratio.denominator))), ".16g"
            )
    return dict(
        mode=group[0]["mode"],
        code=group[0]["code"],
        N=budget,
        valid=len(valid),
        first_break=fail.get("m"),
        reason=fail.get("status"),
        best_m=best.get("m"),
        best_D6=decimal(best.get("D6")),
        raw_at_best=decimal(best.get("raw_D6")),
        G=gain,
        in6=entry,
        L6=series(
            lambda r: entry is not None and r["m"] > entry and r["D6"] > Fraction(3, 50)
        ),
        in100=first(lambda r: r["D100"] <= 1),
        L100=series(lambda r: r["D100"] <= 1),
        near100=first(lambda r: r["D100"] <= Fraction(1, 10**50)),
        last6=max((r["m"] for r in valid if r["D6"] <= Fraction(3, 50)), default=None),
        last_valid=valid[-1]["m"] if valid else None,
    )


def export(path, rows):
    """Записать непустую таблицу в новый CSV с заголовком."""
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="Новая папка для результатов"
    )
    dest = parser.parse_args().out
    if dest.exists():
        parser.error("Choose a new output directory")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if plan["source"] != "rump_seq3" or plan["rounding"] != "nearest_even":
        raise ValueError("Unexpected plan")
    all_rows = []
    tables = []
    for mode in plan["modes"]:
        rows = run_mode(plan, mode)
        all_rows.extend(rows)
        for limit in plan["budgets"]:
            for code in dict.fromkeys(r["code"] for r in rows):
                tables.append(summary([r for r in rows if r["code"] == code], limit))
        print(mode, len(rows), flush=True)
    for r in all_rows:
        for key in ["D6", "D100", "raw_D6"]:
            r[key] = decimal(r[key])
    dest.mkdir(parents=True)
    export(dest / "trajectory.csv", all_rows)
    export(dest / "summary.csv", tables)
    export(
        dest / "breaks.csv",
        [r for r in all_rows if r["status"] != "full_order" and not r["after_break"]],
    )
    plan["versions"] = dict(
        python=platform.python_version(), gmpy2=g.version(), mpfr=g.mpfr_version()
    )
    (dest / "run.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
