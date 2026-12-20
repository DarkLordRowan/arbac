"""Frozen input formulas and IEEE binary64 adapter from Final Push."""

import math
import mpmath as mp


from arbacc.precision.base import PrecisionBackend, register_backend


@register_backend("float64")
class Float64Backend(PrecisionBackend):
    name = "float64"
    SUPPORTED_ROUNDING = ("nearest",)

    def activate(self, dps):
        if dps != 15:
            raise ValueError("float64 has fixed precision; configure dps=15")

    def set_rounding(self, mode):
        if mode != "nearest":
            raise ValueError("float64 only nearest rounding")

    def number(self, x, dps):
        return float(x)

    def to_str(self, x, dps):
        return repr(float(x))

    def from_str(self, s, dps):
        return float(s)

    def add(self, a, b, dps):
        return a + b

    def sub(self, a, b, dps):
        return a - b

    def mul(self, a, b, dps):
        return a * b

    def div(self, a, b, dps):
        return a / b

    def pow(self, a, b, dps):
        return math.pow(a, b)

    def neg(self, a, dps):
        return -a

    def abs_val(self, a, dps):
        return abs(a)

    def sign(self, a, dps):
        return (a > 0) - (a < 0)

    def is_finite(self, a, dps):
        return math.isfinite(a)

    def abs_diff(self, a, b, dps):
        return abs(a - b)

    def factorial(self, n, dps):
        return float(math.factorial(int(n)))

    def sin(self, a, dps):
        return math.sin(a)

    def cos(self, a, dps):
        return math.cos(a)

    def log(self, a, dps):
        return math.log(a)

    def exp(self, a, dps):
        return math.exp(a)

    def atan(self, a, dps):
        return math.atan(a)

    def asin(self, a, dps):
        return math.asin(a)

    def gamma(self, a, dps):
        return math.gamma(a)

    def erf(self, a, dps):
        return math.erf(a)

    def pi(self, dps):
        return math.pi

    def euler_constant(self, dps):
        return float(mp.euler)

    def digits_of(self, value, reference, dps):
        e = abs(value - reference)
        return 16 if e == 0 else int(math.floor(-math.log10(e)))

    def with_error(self, value, error, dps):
        return value

    def _mpf(self, name, *args):
        with mp.workdps(40):
            return float(getattr(mp, name)(*args))

    def zeta(self, a, dps):
        return self._mpf("zeta", a)

    def si(self, a, dps):
        return self._mpf("si", a)

    def ci(self, a, dps):
        return self._mpf("ci", a)

    def bessel_j(self, a, x, dps):
        return self._mpf("besselj", a, x)

    def gamma_lower(self, a, x, dps):
        with mp.workdps(40):
            return float(mp.gammainc(a, 0, x))

    def lambertw(self, x, dps):
        return self._mpf("lambertw", x)

    def ellipk(self, m, dps):
        return self._mpf("ellipk", m)

    def ellipe(self, m, dps):
        return self._mpf("ellipe", m)

    def legendre(self, n, x, dps):
        return self._mpf("legendre", n, x)
