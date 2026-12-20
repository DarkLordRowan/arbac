"""Causal optional filtering and jump detection, with no access to true limit.
Raw estimates are always preserved. Backend comparisons do not invent order
between overlapping balls: an uncertain median fails closed.
"""

from collections import deque


class OnlineDiagnostics:
    """Каузальные фильтры и детектор скачка. Исходная оценка сохраняется отдельно.

    ctx — числовой контекст. smoothing — словарь или None. type задаёт none,
    trailing_mean, trailing_median, ema либо hampel. Целое window ≥ 1, для
    медианы нечётное. EMA вычисляет yᵢ=αxᵢ+(1−α)yᵢ₋₁ при 0<alpha≤1, y₀=x₀.
    Для Hampel нужны window≥3 и multiplier>0. Точка заменяется медианой
    предыдущего окна при |xᵢ−med|>atol+multiplier·MAD без поправки 1.4826.

    jump — None либо словарь. Скачок обнаружен, если |Δx| больше максимума
    из atol≥0 и factor·med|Δx| по предыдущим разностям. factor>0, window≥3.
    Определения статистик и рекурсии экспоненциального сглаживания приведены в
    https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm
    и https://www.itl.nist.gov/div898/handbook/pmc/section4/pmc431.htm .
    Правило сброса истории и пороги выбраны в ARBAC.
    """

    def __init__(self, ctx, smoothing=None, jump=None):
        self.ctx = ctx
        self.b = ctx.backend
        self.d = ctx.dps
        self.smooth = smoothing or {}
        self.mode = self.smooth.get("type", "none")
        self.window = int(self.smooth.get("window", 3))
        if (
            self.mode not in ("none", "trailing_mean", "trailing_median", "ema", "hampel")
            or self.window < 1
            or (self.mode == "trailing_median" and self.window % 2 == 0)
        ):
            raise ValueError("invalid causal smoothing")
        self.buffer = deque(maxlen=self.window)
        self.jump = jump or {}
        self.enabled = bool(jump)
        self.diff = deque(maxlen=int(self.jump.get("window", 9)))
        if self.diff.maxlen < 3:
            raise ValueError("jump window must be >=3")
        self.factor = ctx.number(self.jump.get("factor", "10"))
        self.floor = ctx.number(self.jump.get("atol", "1e-12"))
        if self.b.sign(self.factor, self.d) <= 0 or self.b.sign(self.floor, self.d) < 0:
            raise ValueError("invalid jump thresholds")
        self.prev = None
        self.events = []
        self.ema = None
        self.alpha = ctx.number(self.smooth.get("alpha", "0.3"))
        self.mult = ctx.number(self.smooth.get("multiplier", "4"))
        if self.mode == "ema" and not (self.alpha > 0 and self.alpha <= 1):
            raise ValueError("bad EMA coefficient")
        if self.mode == "hampel" and (not self.mult > 0 or self.window < 3):
            raise ValueError("bad Hampel settings")

    def median(self, values):
        """Медиана непустой коллекции values. Для чётной длины берётся полусумма центральной
        пары.
        """
        b, d = self.b, self.d
        ordered = list(values)
        for i in range(1, len(ordered)):
            for j in range(i, 0, -1):
                a, c = ordered[j - 1 : j + 1]
                if hasattr(a, "rad"):
                    ordered[j - 1], ordered[j] = a.min(c), a.max(c)
                elif b.sign(b.sub(a, c, d), d) > 0:
                    ordered[j - 1], ordered[j] = c, a
        m = len(ordered) // 2
        return (
            ordered[m]
            if len(ordered) % 2
            else b.div(b.add(ordered[m - 1], ordered[m], d), self.ctx.number(2), d)
        )

    def observe(self, value, m, valid):
        """Принять число value после m исходных отсчётов. valid=False сбрасывает историю."""
        b, d = self.b, self.d
        if not valid:
            self.buffer.clear()
            self.diff.clear()
            self.prev = None
            self.ema = None
            return value, False
        jumped = False
        if self.enabled and self.prev is not None:
            diff = b.abs_val(b.sub(value, self.prev, d), d)
            if len(self.diff) == self.diff.maxlen:
                threshold = b.mul(self.factor, self.median(self.diff), d)
                if b.sign(b.sub(self.floor, threshold, d), d) > 0:
                    threshold = self.floor
                if b.sign(b.sub(diff, threshold, d), d) > 0:
                    self.events.append(
                        {
                            "n_used": m,
                            "delta": b.to_str(diff, d),
                            "threshold": b.to_str(threshold, d),
                            "event_type": "jump",
                        }
                    )
                    jumped = True
                    self.buffer.clear()
                    self.diff.clear()
            self.diff.append(diff)
        self.prev = value
        if jumped:
            self.ema = None
            self.diff.clear()
            return value, False
        if self.mode == "ema":
            if self.ema is None:
                self.ema = value
            else:
                self.ema = b.add(
                    b.mul(self.alpha, value, d),
                    b.mul(b.sub(self.ctx.number(1), self.alpha, d), self.ema, d),
                    d,
                )
            return self.ema, True
        if self.mode == "hampel":
            # Prior-only median and MAD. Raw observations enter the next window.
            filtered = value
            if len(self.buffer) == self.window:
                center = self.median(self.buffer)
                mad = self.median([b.abs_val(b.sub(t, center, d), d) for t in self.buffer])
                threshold = b.add(self.floor, b.mul(self.mult, mad, d), d)
                if b.sign(b.sub(b.abs_val(b.sub(value, center, d), d), threshold, d), d) > 0:
                    filtered = center
                    self.events.append(dict(event_type="hampel_replace", n_used=m))
            self.buffer.append(value)
            return filtered, True
        if self.mode == "none":
            return value, True
        self.buffer.append(value)
        if len(self.buffer) < self.window:
            return value, False
        if self.mode == "trailing_median":
            return self.median(self.buffer), True
        total = self.ctx.number(0)
        for x in self.buffer:
            total = b.add(total, x, d)
        return b.div(total, self.ctx.number(len(self.buffer)), d), True
