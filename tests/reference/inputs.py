"""Frozen input formulas and IEEE binary64 adapter from Final Push."""

import math
import mpmath as mp


class Float64BackendBase:
    name = "float64"
    SUPPORTED_ROUNDING = ("nearest",)

    def activate(self, dps):
        pass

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


def independent_reference(c):
    """Independent closed forms for the selected builtins, if available."""
    p = c["params"]
    reg = c["registry_id"]
    with mp.workdps(180):
        x = mp.mpf(p.get("x", "1"))
        pi = +mp.pi
        if reg == "zeta":
            return +mp.zeta(mp.mpf(p["s"]))
        if reg == "one":
            return x
        if reg == "one_third_pi_squared_m_nine":
            return x * (pi * pi / 3 - 3)
        if reg == "log1p":
            return +mp.log(1 + x)
        if reg == "arctan_x":
            return +mp.atan(x)
        if reg == "pi_4":
            return x * pi / 4
        if reg == "pi_squared_twelve":
            return x * pi * pi / 12
        if reg == "pi_minus_x_2":
            return (pi - x) / 2
        if reg == "x":
            return x
        if reg == "one_twelfth_x2_pi2":
            return x * (x * x - pi * pi) / 12
        if reg == "geometric":
            return 1 / (1 - mp.mpf(p["q"]))
        if reg == "one_div_two_minus_x_multi_three_plus_x":
            return 1 / ((2 - x) * (3 + x))
        if reg == "minus_3_div_4_or_x_minus_3_div_4":
            return x - mp.mpf("0.75")
        if reg == "pi_minus_3pi_4_and_pi_minus_x_minus_3pi_4":
            return pi / 4 - x
        raise ValueError("Missing independent reference for " + reg)


def independent_term(c, n):
    """Independent formula for every selected built-in term, zero-based.

    Explicitly checks a *second* level of correctness: source coefficients,
    not only the claimed analytic limit.
    """
    p = c["params"]
    reg = c["registry_id"]
    k = n + 1
    with mp.workdps(180):
        x = mp.mpf(p.get("x", "1"))
        pi = +mp.pi
        if reg == "zeta":
            return +(mp.mpf(k) ** (-mp.mpf(p["s"])))
        if reg == "one":
            return x / (k * (k + 1))
        if reg == "one_third_pi_squared_m_nine":
            return x / (k * k * (k + 1) ** 2)
        if reg == "log1p":
            return (-1) ** n * x**k / k
        if reg == "arctan_x":
            return (-1) ** n * x ** (2 * n + 1) / (2 * n + 1)
        if reg == "pi_4":
            return (-1) ** n * x / (2 * k - 1)
        if reg == "pi_squared_twelve":
            return (-1) ** n * x / k**2
        if reg == "pi_minus_x_2":
            return +mp.sin(k * x) / k
        if reg == "x":
            return +2 * (-1) ** (k - 1) * mp.sin(k * x) / k
        if reg == "one_twelfth_x2_pi2":
            return +((-1) ** k) * mp.sin(k * x) / k**3
        if reg == "geometric":
            return mp.mpf(p["q"]) ** n
        if reg == "one_div_two_minus_x_multi_three_plus_x":
            return x**n / 5 * (mp.mpf((-1) ** n) / 3 ** (n + 1) + mp.mpf(1) / 2 ** (n + 1))
        if reg == "minus_3_div_4_or_x_minus_3_div_4":
            return -6 * mp.cos((2 * k - 1) * pi * x / 3) / (pi * pi * (2 * k - 1) ** 2) + 3 * (
                -1
            ) ** n * mp.sin(k * pi * x / 3) / (pi * k)
        if reg == "pi_minus_3pi_4_and_pi_minus_x_minus_3pi_4":
            return (1 + (-1) ** n) * mp.cos(k * x) / (pi * k * k) + (-1) ** k * mp.sin(k * x) / k
        raise ValueError("Missing independent source term for " + reg)


class Prefix:
    def __init__(self, values, kind):
        self._values = values
        self.kind = kind
        self.limit = self.used = 0

    def get(self, index):
        if not 0 <= index < self.limit:
            raise AssertionError(f"prefix violation: index {index}, limit {self.limit}")
        self.used = max(self.used, index + 1)
        return self._values[index]

    def extend_to(self, index):
        self.get(index)

    def __len__(self):
        return self.used
