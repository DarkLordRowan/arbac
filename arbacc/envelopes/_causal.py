"""Causal bands on real estimates. The decision index includes all filter delays."""

from collections import deque
import math
from numbers import Real
from arbacc.core.prefix import band
import mpmath as mp
from arbacc.core.envelope import EnvelopeBase


class CausalBand(EnvelopeBase):
    PARAM_SPEC = {
        "window": dict(type="int", min=3, default=11, short="w"),
        "detrend_window": dict(type="int", min=2, default=11, short="dw"),
        "min_history": dict(type="int", min=1, default=20, short="mh"),
        "threshold": dict(type="float", min=0, max=1, default=0.5, short="th"),
        "confirm": dict(type="int", min=1, default=3, short="cf"),
        "atol": dict(type="str", default="1e-8", short="at"),
        "rtol": dict(type="str", default="1e-8", short="rt"),
        "run_mode": dict(type="enum", values=["after", "during"], default="after", short="rm"),
        "used_as": dict(
            type="enum", values=["observer", "stopping_criterion"], default="observer", short="ua"
        ),
    }

    def __init__(self, params=None):
        super().__init__(params)
        cfg = {**self.default_params(), **self.params}
        self.window, self.detrend, self.confirm, self.minimum = (
            int(cfg[k]) for k in ("window", "detrend_window", "confirm", "min_history")
        )
        if self.window < 3 or self.detrend < 2 or min(self.confirm, self.minimum) < 1:
            raise ValueError("invalid band window, history or confirmation count")
        if self.name == "hilbert" and self.window % 2 == 0:
            raise ValueError("hilbert requires an odd FIR window")
        self.atol, self.rtol = str(cfg["atol"]), str(cfg["rtol"])
        self.threshold = float(cfg["threshold"])
        if not 0 <= self.threshold <= 1 or any(
            not mp.isfinite(mp.mpf(t)) or mp.mpf(t) < 0 for t in (self.atol, self.rtol)
        ):
            raise ValueError("invalid tolerance or threshold")
        self.used_as, self.run_mode = cfg["used_as"], cfg["run_mode"]
        self.raw = deque(maxlen=max(2 * self.window, self.detrend))
        self.res = deque(maxlen=self.window)
        self.centers = deque(maxlen=self.window)
        self.radii = deque(maxlen=max(self.detrend + self.window, 2 * self.window))
        self.upper, self.lower, self.amp, self.indices = [], [], [], []
        self.count = self.streak = self.invalid = 0
        self.peak = 0
        self.stop = self.stop_m = self.previous_m = None
        self.prec = mp.mp.clone()
        self.decision_m = []
        self.center_m = []
        self.budgets = deque(maxlen=self.window + 1)
        self.precise = []
        self.escapes = []

    def push(self, value):
        """Добавить текущую числовую оценку value на следующей позиции потока."""
        self.observe(value, self.count + 1)

    def observe(self, value, m, valid=True):
        """One call per emitted estimate, including gaps and fallbacks."""
        i = self.count
        self.count += 1
        if not valid or (self.previous_m is not None and m <= self.previous_m):
            self._gap()
            return
        self.previous_m = m
        p = self.prec
        rad = 0
        if hasattr(value, "rad") and hasattr(value, "man_exp"):
            if not value.is_finite():
                self._gap()
                return
            mant, exp = value.mid().man_exp()
            rm, re = value.rad().man_exp()
            from flint import ctx as flint_ctx

            p.prec = flint_ctx.prec
            v = p.ldexp(p.mpf(int(mant)), int(exp))
            rad = p.ldexp(p.mpf(int(rm)), int(re))
        elif hasattr(value, "precision") and hasattr(value, "as_integer_ratio"):
            # У mpfr своя мантисса. Глобальная точность mpmath может быть
            # гораздо ниже, а ноль имеет иное внутреннее представление.
            if not value.is_finite():
                self._gap()
                return
            p.prec = int(value.precision)
            num, den = value.as_integer_ratio()
            v = p.mpf(int(num)) / int(den)
        elif hasattr(value, "_mpf_"):
            p.prec = getattr(value, "context", mp.mp).prec
            v = p.mpf(value)
        elif isinstance(value, Real):
            v = value if type(value).__name__ == "float32" else float(value)
        else:
            self._gap()
            return
        if not (p.isfinite(v) if hasattr(v, "_mpf_") else math.isfinite(v)):
            self._gap()
            return
        number = p.mpf if hasattr(v, "_mpf_") else type(v)
        self.raw.append(v)
        self.budgets.append(m)
        self.radii.append(rad)
        w = self.window
        values = list(self.raw)
        local = values[-self.detrend :]
        # Offset summation preserves small variations around a large level.
        center = local[0] + sum(x - local[0] for x in local) / len(local)
        self.centers.append(center)
        self.res.append(v - center)
        if len(values) < w:
            return
        recent = values[-w:]
        idx = i
        if self.name == "hilbert":
            half = w // 2
            pi = p.pi if hasattr(v, "_mpf_") else number(math.pi)
            quadrature = sum(
                self.res[j] * (number(2) / (pi * (half - j))) for j in range(w) if (half - j) % 2
            )
            amp = (
                p.hypot(self.res[half], quadrature)
                if hasattr(v, "_mpf_")
                else number(math.hypot(self.res[half], quadrature))
            )
            center = self.centers[half]
            lo, hi = center - amp, center + amp
            idx -= half
        elif self.name in ("mad_band", "turning_band", "predictive_quantile"):
            if self.name == "predictive_quantile":
                if len(values) <= w:
                    return
                lo, hi = band(values[-w - 1 : -1], "quantile")
                # Conservative escape after allowing both observation and prior uncertainty.
                pad = rad + max(list(self.radii)[-w - 1 : -1])
                if v + pad < lo or v - pad > hi:
                    self.escapes.append(m)
            elif self.name == "turning_band":
                pair = band(recent, "turning")
                if pair is None:
                    self.streak = 0
                    return
                lo, hi = pair
            else:
                lo, hi = band(recent, "mad")
            amp = (hi - lo) / 2
        elif self.name == "emd":
            amp = max(abs(x) for x in self.res)
            lo, hi = center - amp, center + amp
        else:
            ordered = sorted(recent)
            trim = (w - 1) // 10 if self.name == "quantile_band" else 0
            lo, hi = ordered[trim], ordered[-1 - trim]
            amp = (hi - lo) / 2
        finite = p.isfinite if hasattr(v, "_mpf_") else math.isfinite
        if not all(finite(x) for x in (lo, hi, amp)):
            self._gap()
            return
        self.indices.append(idx)
        self.decision_m.append(m)
        self.center_m.append(self.budgets[-1 - (i - idx)])

        def chart(x):
            z = float(x)
            return z if math.isfinite(z) else None

        self.lower.append(chart(lo))
        self.upper.append(chart(hi))
        self.amp.append(chart(amp))
        if hasattr(v, "_mpf_"):
            self.precise.append([str(lo), str(hi), str(amp)])
        self.peak = max(self.peak, amp)
        if len(values) < 2 * w or i + 1 < self.minimum:
            return
        tol = number(self.atol) + number(self.rtol) * abs(v)
        old = values[-2 * w : -w]
        drift = abs(sum(x - old[0] for x in recent) - sum(x - old[0] for x in old)) / w
        # A quantile band or a delayed FIR can miss a fresh outlier.
        width = max(recent) - min(recent)
        quiet = max(width, drift, 2 * amp) + 2 * max(self.radii) <= tol and (
            amp <= self.threshold * self.peak or self.peak <= tol / 2
        )
        self.streak = self.streak + 1 if quiet else 0
        if self.stop is None and self.streak >= self.confirm:
            self.stop, self.stop_m = i, m

    def _gap(self):
        self.invalid += 1
        self.streak = self.peak = 0
        for q in (self.raw, self.radii, self.centers, self.res, self.budgets):
            q.clear()

    def says_stop(self):
        """Проверить, разрешено ли использовать полученный сигнал для остановки."""
        return self.stop is not None and self.used_as == "stopping_criterion"

    def result(self):
        """Собрать границы и диагностику сигнала по уже обработанной истории."""
        return dict(
            envelope=self.name,
            suggested_stop_at=self.stop,
            suggested_stop_m=self.stop_m,
            window=self.window,
            detrend_window=self.detrend,
            threshold=self.threshold,
            n_values=self.count,
            invalid=self.invalid,
            n_amplitudes=len(self.amp),
            envelope_length=len(self.amp),
            last_amplitude=self.amp[-1] if self.amp else None,
            peak_amplitude=max((a for a in self.amp if a is not None), default=None),
            envelope_center_m=list(self.center_m),
            decision_m=list(self.decision_m),
            envelope_text=self.precise,
            escape_m=self.escapes,
            envelope_values=list(self.amp),
            envelope_indices=list(self.indices),
            envelope_upper=list(self.upper),
            envelope_lower=list(self.lower),
        )
