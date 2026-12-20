"""Special-function series, using backend-native independent reference values.

Sources: https://dlmf.nist.gov/10.2#E2 (Bessel J), /8.7 (lower gamma),
/19.5 (elliptic modulus k; backend parameter m=k^2), /4.13 (Lambert W),
/27.4 (totient Dirichlet series), /18.12 (Legendre generating functions).
Domains below are explicit real convergence domains, not analytic continuation.
"""

from math import comb
from arbacc.core.registry import register
from arbacc.series.taylor import _Taylor
from arbacc.series.rational_catalogue import _Arithmetic


class _AlphaSeries(_Taylor):
    PARAM_SPEC = {
        **_Taylor.PARAM_SPEC,
        "alpha": {"type": "str", "required": True, "default": "0.5", "short": "a"},
    }

    def alpha(self, ctx, allow_zero=False):
        """Прочитать α в арифметике ctx. Требуется α>0, при allow_zero=True допустим и нуль."""
        value = ctx.number(self.params["alpha"])
        sign = ctx.backend.sign(value, ctx.dps)
        if not ctx.backend.is_finite(value, ctx.dps) or sign < 0 or (sign == 0 and not allow_zero):
            raise ValueError(
                "alpha must be positive" if not allow_zero else "alpha must be nonnegative"
            )
        return value

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        value = super().argument(ctx)
        if ctx.backend.sign(value, ctx.dps) < 0:
            raise ValueError("This real series requires x >= 0")
        return value


@register("series", "bessel_first_kind")
class BesselFirstKind(_AlphaSeries):
    """aₙ=(−1)ⁿ(x/2)^(2n+α)/(n!Γ(n+α+1)), S=J_α(x). Здесь x≥0, α≥0.

    NIST DLMF, §10.2.2.
    https://dlmf.nist.gov/10.2.E2
    """

    name = display_name = "bessel_first_kind"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        alpha = self.alpha(ctx, allow_zero=True)
        exponent = b.add(ctx.number(2 * n), alpha, d)
        numerator = b.pow(b.div(self.argument(ctx), ctx.number(2), d), exponent, d)
        denominator = b.mul(b.factorial(n, d), b.gamma(b.add(ctx.number(n + 1), alpha, d), d), d)
        return b.div(b.mul(ctx.number((-1) ** n), numerator, d), denominator, d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.bessel_j(self.alpha(ctx, allow_zero=True), self.argument(ctx), ctx.dps)


@register("series", "incomplete_Gamma_func")
class LowerGamma(_AlphaSeries):
    """aₙ=(−1)ⁿx^(n+α)/(n!(n+α)), S=γ(α,x). Здесь x≥0, α>0.

    NIST DLMF, формула 8.7.1.
    https://dlmf.nist.gov/8.7.E1
    """

    name = display_name = "incomplete_Gamma_func"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        alpha = self.alpha(ctx)
        exponent = b.add(ctx.number(n), alpha, d)
        numerator = b.mul(ctx.number((-1) ** n), b.pow(self.argument(ctx), exponent, d), d)
        return b.div(numerator, b.mul(b.factorial(n, d), exponent, d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.gamma_lower(self.alpha(ctx), self.argument(ctx), ctx.dps)


@register("series", "k_x")
class EllipticK(_Taylor):
    """S=K(x), модуль x. Члены π C(2n,n)² x^(2n)/(2·16ⁿ). Требуется |x|<1.

    NIST DLMF, формула 19.5.1.
    https://dlmf.nist.gov/19.5.E1
    """

    name = display_name = "k_x"
    unit_domain = True

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return 2 * n, comb(2 * n, n) ** 2, 16**n

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        value = super().generate(n, ctx)
        return ctx.backend.mul(
            value, ctx.backend.div(ctx.backend.pi(ctx.dps), ctx.number(2), ctx.dps), ctx.dps
        )

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        x = self.argument(ctx)
        return ctx.backend.ellipk(ctx.backend.mul(x, x, ctx.dps), ctx.dps)


@register("series", "e_x")
class EllipticE(EllipticK):
    """S=E(x), модуль x. Члены ряда K(x) делятся на 1−2n. Требуется |x|<1.

    NIST DLMF, формула 19.5.2.
    https://dlmf.nist.gov/19.5.E2
    """

    name = display_name = "e_x"

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return 2 * n, comb(2 * n, n) ** 2, 16**n * (1 - 2 * n)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        x = self.argument(ctx)
        return ctx.backend.ellipe(ctx.backend.mul(x, x, ctx.dps), ctx.dps)


@register("series", "lambert_W_func")
class LambertW(_Taylor):
    """aₙ=(−k)^(k−1)xᵏ/k!, S=W₀(x) при |x|<1/e.

    NIST DLMF, формула 4.13.5.
    https://dlmf.nist.gov/4.13.E5
    """

    name = display_name = "lambert_W_func"
    PARAM_SPEC = {"x": {"type": "str", "required": True, "default": "0.1", "short": "x"}}

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        value = super().argument(ctx)
        b, d = ctx.backend, ctx.dps
        radius = b.exp(ctx.number(-1), d)
        if b.sign(b.sub(radius, b.abs_val(value, d), d), d) <= 0:
            raise ValueError("Lambert Taylor series requires |x| < 1/e")
        return value

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        k = n + 1
        b, d = ctx.backend, ctx.dps
        numerator = b.mul(
            ctx.number((-1) ** n * k**n), b.pow(self.argument(ctx), ctx.number(k), d), d
        )
        return b.div(numerator, b.factorial(k, d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.lambertw(self.argument(ctx), ctx.dps)


def _totient(n):
    """Exact Euler phi by factorization; no floating-point divisibility tests."""
    result, left = n, n
    prime = 2
    while prime * prime <= left:
        if left % prime == 0:
            result -= result // prime
            while left % prime == 0:
                left //= prime
        prime += 1
    if left > 1:
        result -= result // left
    return result


@register("series", "riemann_zeta_func_xmin1_div_Riemann_zeta_func_x")
class TotientDirichlet(_Taylor):
    """aₙ=φ(k)/kˣ, S=ζ(x−1)/ζ(x) при x>2.

    NIST DLMF, формула 27.4.6.
    https://dlmf.nist.gov/27.4.E6
    """

    name = "riemann_zeta_func_xmin1_div_Riemann_zeta_func_x"
    display_name = "totient_dirichlet"
    PARAM_SPEC = {"x": {"type": "str", "required": True, "default": "3", "short": "s"}}

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        value = super().argument(ctx)
        if ctx.backend.sign(ctx.backend.sub(value, ctx.number(2), ctx.dps), ctx.dps) <= 0:
            raise ValueError("Totient Dirichlet series requires s > 2")
        return value

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        denominator = b.pow(ctx.number(n + 1), self.argument(ctx), d)
        return b.div(ctx.number(_totient(n + 1)), denominator, d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d, s = ctx.backend, ctx.dps, self.argument(ctx)
        return b.div(b.zeta(b.sub(s, ctx.number(1), d), d), b.zeta(s, d), d)


@register("series", "legendre1")
class LegendreExpansion(_Taylor):
    """aₙ=−Pₙ(x)/((2n−1)(2n+3)), S=√((1−x)/8). Используется базис Лежандра. Требуется |x|<1.

    NIST DLMF, §18.18.
    https://dlmf.nist.gov/18.18
    """

    name = display_name = "legendre1"
    unit_domain = True

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        value = b.legendre(n, self.argument(ctx), d)
        return b.div(b.neg(value, d), ctx.number((2 * n - 1) * (2 * n + 3)), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        a = _Arithmetic(ctx)
        return a.power(a.div(a.sub(1, self.argument(ctx)), 8), "0.5")
