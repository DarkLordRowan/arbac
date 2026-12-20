"""One-sided diagnostics on valid, strictly increasing input budgets.

The detector is an ARBAC heuristic. No true limit, error, horizon or future
observations are arguments. MAD: https://www.mathworks.com/help/signal/ref/hampel.html
Quantiles (type 7): https://search.r-project.org/R/refmans/stats/html/quantile.html
The warning uses the previous band; a confirmed decision is immutable.
"""

from collections import deque
from dataclasses import dataclass
import math
import mpmath as mp


def finite(x):
    """Проверить конечность числа или числового шара x."""
    if hasattr(x, "is_finite"):
        return bool(x.is_finite())
    if hasattr(x, "_mpf_"):
        return bool(mp.isfinite(x))
    return math.isfinite(x)


def midrad(x):
    """Вернуть центр и радиус числа x. У точечного значения радиус равен нулю."""
    if hasattr(x, "rad"):
        return x.mid(), x.rad()
    return x, 0


def median(seq):
    """For balls use interval min/max, never an ordering of overlapping balls."""
    x = list(seq)
    if not x:
        raise ValueError("empty window")
    if hasattr(x[0], "rad"):
        for i in range(1, len(x)):
            for j in range(i, 0, -1):
                a, b = x[j - 1 : j + 1]
                x[j - 1], x[j] = a.min(b), a.max(b)
    else:
        x.sort()
    i = len(x) // 2
    return x[i] if len(x) % 2 else x[i - 1] / 2 + x[i] / 2


def band(seq, kind):
    """Use ordered point centers. Endpoints of the interval input are dealt with separately."""
    a = sorted(seq)
    if kind == "range":
        return a[0], a[-1]
    if kind == "quantile":
        j, r = divmod(len(a) - 1, 10)
        return a[j] + (a[j + 1] - a[j]) * r / 10, a[-1 - j] + (a[-2 - j] - a[-1 - j]) * r / 10
    if kind == "mad":
        c = median(a)
        d = 3 * median(abs(x - c) for x in a)
        return c - d, c + d
    if kind == "turning":
        up = [c for p, c, n in zip(seq, seq[1:], seq[2:]) if c > p and c >= n]
        dn = [c for p, c, n in zip(seq, seq[1:], seq[2:]) if c < p and c <= n]
        return (min(dn), max(up)) if dn and up and min(dn) <= max(up) else None
    raise ValueError("unknown band type")


@dataclass(frozen=True)
class Saved:
    m: int
    value: object
    first_m: int
    last: object


class PrefixGuard:
    """Track a narrow, slowly drifting window; freeze on warning, confirm on new outputs."""

    def __init__(
        self,
        ctx,
        window=5,
        long_window=11,
        band_kind="range",
        jump=8,
        growth=4,
        confirm=2,
        votes=2,
        mode="rise",
        atol="0",
        rtol="1e-10",
        candidate="median5",
        gap_policy="reset",
        floor="auto",
        arm="immediate",
    ):
        if not (
            3 <= window <= long_window
            and (candidate != "median5" or long_window >= 5)
            and confirm >= 1
            and 1 <= votes <= 4
            and jump > 1
            and growth > 1
        ):
            raise ValueError("invalid prefix window, votes, thresholds or confirmation")
        if candidate not in ("last", "median3", "median5", "before"):
            raise ValueError("bad candidate")
        if mode not in ("rise", "quiet", "either") or gap_policy not in ("reset", "return_saved"):
            raise ValueError("bad mode or gap policy")
        if band_kind not in ("range", "mad", "quantile", "turning"):
            raise ValueError("bad band")
        if arm not in ("immediate", "source_turn"):
            raise ValueError("bad arming rule")
        self.arm = arm
        self.armed_at = None
        self.last_source = None
        self.min_rate = None
        self.up = 0
        self.ctx = ctx
        self.window = window
        self.long = long_window
        self.kind = band_kind
        self.jump = jump
        self.growth = growth
        self.confirm = confirm
        self.votes = votes
        self.mode = mode
        self.method = candidate
        self.gap_policy = gap_policy
        self.atol, self.rtol = ctx.number(atol), ctx.number(rtol)
        self.eps = ctx.number("1e-" + str(max(1, ctx.dps - 1)) if floor == "auto" else floor)
        for t in (self.atol, self.rtol, self.eps):
            if not finite(t) or not (t == 0 or t > 0):
                raise ValueError("negative or unresolved tolerance")
        self.q = deque(maxlen=long_window + 1)
        self.best = self.low = self.saved = self.frozen = None
        self.first_warning = self.warning = self.decision = self.seen = None
        self.reason = None
        self.last_flags = []
        self.warning_flags = []
        self.gaps = self.duplicates = self.zeros = self.resets = self.streak = self.quiet = 0
        self.highest = 0
        self.warn_count = 0
        self.max_episode = 0

    def _value(self, seq):
        count = 1 if self.method in ("last", "before") else int(self.method[-1])
        part = seq[-count:]
        return Saved(seq[-1][0], median(a[1] for a in part), part[0][0], part[-1][1])

    def _decide(self, m, why):
        self.decision = m
        self.reason = why
        return True

    def _arm(self, m, source):
        """Experimental prior for a repeller. Observe an initial decrease, then
        three increases in |dx/dm| with at least an eightfold rise from its low.
        The source must be the current original estimate at the same m.
        """
        if self.arm == "immediate" or self.armed_at is not None:
            return True
        if source is None or not finite(source):
            self.last_source = None
            self.min_rate = None
            self.up = 0
            return False
        x = midrad(source)[0]
        if self.last_source is None:
            self.last_source = (m, x, None, None)
            return False
        prev, y, rate, initial = self.last_source
        now = abs(x - y) / (m - prev)
        if initial is None:
            initial = now
        self.last_source = (m, x, now, initial)
        if self.min_rate is None or now < self.min_rate:
            self.min_rate = now
        self.up = self.up + 1 if rate is not None and now > rate else 0
        if (
            self.up >= 3
            and self.min_rate < initial
            and now > 8 * max(self.min_rate, self.eps * max(1, abs(x)))
        ):
            self.armed_at = m
            return True
        return False

    def observe(self, value, m, valid=True, peer=None, original=None):
        """Оценка value на бюджете m, valid отмечает пригодность. peer — дополнительная
        оценка для сравнения, original — значение источника для определения разворота. Оба
        необязательны.
        """
        if self.decision is not None:
            return True
        if not isinstance(m, int) or m < 1:
            raise ValueError("m is a positive input count")
        if self.seen is not None and m <= self.seen:
            self.duplicates += 1
            return False
        self.seen = m
        if not self._arm(m, original):
            return False
        if not valid or value is None or not finite(value):
            self.gaps += 1
            if self.gap_policy == "return_saved" and self.saved is not None:
                self.frozen = self.frozen or self.saved
                return self._decide(m, "failure_return")
            self.q.clear()
            self.streak = self.quiet = 0
            self.warning = self.frozen = self.low = self.best = None
            self.warning_flags = []
            return False
        x, r = midrad(value)
        prev = list(self.q)
        if prev and x == prev[-1][2]:
            self.zeros += 1
        self.q.append((m, value, x, r))
        w = self.window
        if len(self.q) < max(w, 5 if self.method == "median5" else 3):
            return False
        seq = list(self.q)
        short = seq[-w:]
        z = [v[2] for v in short]
        recent = band(z, self.kind)
        if recent is None:
            self.streak = self.quiet = 0
            self.frozen = self.warning = None
            return False
        width = recent[1] - recent[0]
        rad = max(v[3] for v in short)
        scale = max([self.ctx.number(1)] + [abs(t) for t in z])
        floor = scale * self.eps
        absolute = max(z) - min(z) + 2 * rad
        center = median(z)
        old = [t[2] for t in prev[-w:]]
        drift = abs(center - median(old)) if old else absolute
        long_values = [v[2] for v in seq[-self.long :]]
        span = max(long_values) - min(long_values)
        # Score uses both branches and a drift cost. A spike cannot improve a robust candidate.
        score = max(width, absolute / 4, 2 * drift) + 2 * rad
        flags = []
        if len(old) >= w and self.low is not None:
            before = band(old, self.kind)
            increments = [abs(q[2] - p[2]) / (q[0] - p[0]) for p, q in zip(prev, prev[1:])]
            speed = abs(x - prev[-1][2]) / (m - prev[-1][0])
            tol = max(self.low, floor, 2 * rad, 2 * max(v[3] for v in prev))
            if (
                speed > self.jump * max(median(increments), floor)
                and abs(x - prev[-1][2]) > 2 * rad
            ):
                flags.append("jump")
            if width > self.growth * tol:
                flags.append("widening")
            if before is not None and (x > before[1] + tol or x < before[0] - tol):
                flags.append("breakout")
            if peer is not None and finite(peer):
                pm, pr = midrad(peer)
                if abs(pm - x) > self.growth * tol + r + pr:
                    flags.append("order_gap")
        self.last_flags = flags
        if self.mode != "quiet" and len(flags) >= self.votes:
            if not self.streak:
                self.warning = m
                self.warn_count += 1
                self.warning_flags = list(flags)
                if self.first_warning is None:
                    self.first_warning = m
                self.frozen = self._value(prev) if self.method == "before" else self.saved
            self.streak += 1
            self.quiet = 0
            self.max_episode = max(self.max_episode, self.streak)
            if self.streak >= self.confirm and self.frozen is not None:
                return self._decide(m, "deterioration")
            return False
        if self.streak:
            self.resets += 1
        self.streak = 0
        self.warning = None
        self.frozen = None
        self.warning_flags = []
        if self.best is None or score < self.best:
            self.saved = self._value(seq)
            self.best = score
        # A low robust width alone (e.g. zero MAD on a plateau) is not sufficient.
        newlow = max(width, absolute / 4, 2 * rad)
        if self.low is None or newlow < self.low:
            self.low = newlow
        quiet_tol = self.atol + self.rtol * abs(center)
        if (
            self.mode != "rise"
            and len(seq) >= self.long
            and max(absolute, span + 2 * max(t[3] for t in seq[-self.long :])) <= quiet_tol
        ):
            self.quiet += 1
            if self.quiet >= self.confirm:
                self.frozen = self._value(seq)
                return self._decide(m, "quiet_window")
        else:
            self.quiet = 0
        return False

    @property
    def chosen(self):
        """Вернуть зафиксированную или последнюю сохранённую оценку, если она существует."""
        return self.frozen or self.saved

    def summary(self):
        """Сформировать сведения о бюджете, решении и выбранной оценке."""
        item = self.chosen
        return dict(
            arm=self.arm,
            armed_at=self.armed_at,
            reason=self.reason or ("budget" if item else "insufficient"),
            first_warning_m=self.first_warning,
            warning_m=self.warning,
            decision_m=self.decision,
            candidate_m=item.m if item else None,
            first_candidate_input=item.first_m if item else None,
            candidate_value=self.ctx.backend.to_str(item.value, self.ctx.dps) if item else None,
            flags=self.warning_flags or self.last_flags,
            warnings=self.warn_count,
            cleared=self.resets,
            zeros=self.zeros,
            duplicates=self.duplicates,
            gaps=self.gaps,
            classification="heuristic",
        )
