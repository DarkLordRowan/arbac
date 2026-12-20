"""Frozen Stop70 catalogue, exposed in GUI without 70 duplicate plugin classes."""

from arbacc.core.series import SeriesBase, SequenceBase
from arbacc.core.registry import register, get
from ._benchmark70_data import CASES

MODELS = [
    "power",
    "invlog",
    "loglog",
    "alternating",
    "oscillatory",
    "twoexp",
    "mixed",
    "plateau",
    "jumps",
    "spikes",
    "modulated",
]


@register("series", "benchmark_synthetic")
class BenchmarkSynthetic(SequenceBase):
    """Синтетическая последовательность Sₙ=L+A·E(n)/E(0). Требуется E(0)≠0. Формы ошибки для каждой
    модели заданы в error().

    Определение ARBAC.
    """

    name = display_name = "benchmark_synthetic"
    reference_is_true_limit = True
    PARAM_SPEC = {
        "model": dict(type="enum", values=MODELS, default="power", short="model"),
        **{
            k: dict(type="str", default=v, short=k)
            for k, v in dict(
                p="1",
                b="2",
                q1="0.2",
                q2="0.6",
                q="0.8",
                w="0.5",
                omega="0.37",
                phi="0.21",
                limit="1",
                amplitude="1",
            ).items()
        },
        "sign": dict(type="enum", values=["0", "1", "2"], default="0", short="sgn"),
        "block": dict(type="int", default=4, min=1, short="blk"),
    }

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.number(self.params.get("limit", "1"))

    def error(self, n, ctx):
        """Вернуть E(n) до нормировки, где n ≥ 0, ctx — арифметика источника. Требуется
        E(0)≠0.
        """
        p = self.params
        b = ctx.backend
        d = ctx.dps
        f = ctx.number
        add = lambda a, c: b.add(a, c, d)
        mul = lambda a, c: b.mul(a, c, d)
        pow = lambda a, c: b.pow(a, c, d)
        log = lambda a: b.log(a, d)
        cos = lambda a: b.cos(a, d)
        z = f(n)
        a = f(p.get("p", "1"))
        shift = f(p.get("b", "2"))
        model = p.get("model", "power")
        w = f(p.get("w", "0.5"))
        if b.sign(a, d) <= 0:
            raise ValueError("p must be positive")
        tail = lambda: pow(add(z, shift), b.neg(a, d))
        if model == "power":
            return tail()
        if model == "invlog":
            return pow(log(add(z, shift)), b.neg(a, d))
        if model == "loglog":
            return pow(log(log(add(z, shift))), b.neg(a, d))
        if model == "alternating":
            return mul(f(-1 if n % 2 else 1), tail())
        if model == "oscillatory":
            return mul(
                tail(),
                cos(add(mul(f(p.get("omega", "0.37")), add(z, f(1))), f(p.get("phi", "0.21")))),
            )

        def expq(key, default):
            q = f(p.get(key, default))
            if b.sign(b.sub(f(1), b.abs_val(q, d), d), d) <= 0:
                raise ValueError("|q| must be <1")
            # integer exponent: avoid negative-base noninteger ambiguity in Arb
            v = pow(b.abs_val(q, d), f(n + 1))
            return b.neg(v, d) if b.sign(q, d) < 0 and (n + 1) % 2 else v

        if model == "twoexp":
            return add(mul(w, expq("q1", "0.2")), mul(b.sub(f(1), w, d), expq("q2", "0.6")))
        if model == "mixed":
            t = int(p.get("sign", "0"))
            v = tail()
            if t == 1:
                v = mul(v, f(-1 if n % 2 else 1))
            if t == 2:
                v = pow(log(add(z, f(4))), b.neg(a, d))
            if t not in (0, 1, 2):
                raise ValueError("invalid mixture sign")
            return add(mul(w, v), mul(b.sub(f(1), w, d), expq("q", "0.8")))
        block = int(p.get("block", 4))
        if block < 1:
            raise ValueError("block must be positive")
        if model == "plateau":
            return pow(f(n // block + 2), b.neg(a, d))
        if model == "jumps":
            return mul(tail(), f("0.6" if (n // block) % 2 else "1.4"))
        if model == "spikes":
            return mul(tail(), f("2" if n % block == block - 1 else "0.7"))
        if model == "modulated":
            return mul(tail(), add(f(1), mul(f("0.3"), cos(mul(f(n // block), f("2.7"))))))
        raise ValueError("unknown model " + model)

    def sequence_step(self, n, values, state, ctx):
        """Получить sₙ при n ≥ 0. values — предыдущие отсчёты, state — изменяемый кэш потока, ctx —
        числовой контекст.
        """
        b, d = ctx.backend, ctx.dps
        if "e0" not in state:
            state["e0"] = self.error(0, ctx)
        e0 = state["e0"]
        if b.sign(e0, d) == 0:
            raise ArithmeticError("normalization E0 is zero or unresolved")
        v = b.add(
            self.analytic_sum(ctx),
            b.mul(
                ctx.number(self.params.get("amplitude", "1")), b.div(self.error(n, ctx), e0, d), d
            ),
            d,
        )
        if not b.is_finite(v, d):
            raise ArithmeticError("nonfinite synthetic sample")
        return v


@register("series", "benchmark70")
class Benchmark70(SeriesBase):
    """Выбор источника по ключу case_id в _benchmark70_data.CASES. Семь классов по десять задач.
    Вид исходных данных определяется выбранным классом источника.

    Определение ARBAC.
    """

    name = display_name = "benchmark70"
    PARAM_SPEC = {
        "case_id": dict(type="enum", values=list(CASES), default=next(iter(CASES)), short="case")
    }

    def __init__(self, params, exact_sum=None):
        super().__init__(params, exact_sum)
        self.case_id = params.get("case_id", next(iter(CASES)))
        c = CASES[self.case_id]
        self.reference_kind = c["reference_kind"]
        self.reference_is_true_limit = True
        if c["source"] == "synthetic":
            self.inner = BenchmarkSynthetic(dict(c["params"], model=c["model"]))
        else:
            self.inner = get("series", c["registry_id"])(dict(c["params"]))

    def build_stream(self, ctx):
        """Построить поток значений или членов ряда для числового контекста ctx."""
        return self.inner.build_stream(ctx)

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        return self.inner.generate(n, ctx)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return self.inner.exact_sum(ctx)
