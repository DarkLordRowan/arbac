"""Further verified C++ series, with original registry ids and indexing.

NIST DLMF: https://dlmf.nist.gov/4.6, /4.19, /4.24, /6.6, /7.6.
In the historical catalogue `erf` denotes integral_0^x exp(-t^2) dt,
NOT the normalized error function. Constants use backend precision.
"""

from math import comb

from arbacc.core.registry import register
from arbacc.series.taylor import _Taylor, ArctanSeries, ArcsinSeries, ExpSeries


@register("series", "bin")
class BinomialSeries(_Taylor):
    """aₙ=C(α,n)xⁿ, S=(1+x)^α. Требуется |x|<1.

    NIST DLMF, формула 4.6.7.
    https://dlmf.nist.gov/4.6.E7
    """

    name = display_name = "bin"
    unit_domain = True
    PARAM_SPEC = {
        **_Taylor.PARAM_SPEC,
        "alpha": {"type": "str", "required": True, "default": "0.5", "short": "a"},
    }

    def exponent(self, ctx):
        """Проверить конечность показателя бинома в контексте ctx."""
        alpha = ctx.number(self.params["alpha"])
        if not ctx.backend.is_finite(alpha, ctx.dps):
            raise ValueError("alpha must be finite")
        return alpha

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d, x, alpha = ctx.backend, ctx.dps, self.argument(ctx), self.exponent(ctx)
        coefficient = ctx.number(1)
        for j in range(n):
            coefficient = b.div(
                b.mul(coefficient, b.sub(alpha, ctx.number(j), d), d), ctx.number(j + 1), d
            )
        return b.mul(coefficient, b.pow(x, ctx.number(n), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        return b.pow(b.add(ctx.number(1), self.argument(ctx), d), self.exponent(ctx), d)


@register("series", "m_fact_1mx_mp1_inverse")
class GeometricDerivative(_Taylor):
    """Производная геометрического ряда. aₙ=(n+m)!xⁿ/n!, S=m!/(1−x)^(m+1). Требуется |x|<1.

    NIST DLMF, формула 4.6.7.
    https://dlmf.nist.gov/4.6.E7
    """

    name = "m_fact_1mx_mp1_inverse"
    display_name = "geom_derivative"
    unit_domain = True
    PARAM_SPEC = {
        **_Taylor.PARAM_SPEC,
        "m": {"type": "int", "required": True, "default": 2, "min": 0, "short": "m"},
    }

    def __init__(self, params, **kwargs):
        super().__init__(params, **kwargs)
        self.m = self.params["m"]
        if isinstance(self.m, bool) or not isinstance(self.m, int) or self.m < 0:
            raise ValueError("m must be a nonnegative integer")

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        coefficient = b.div(b.factorial(n + self.m, d), b.factorial(n, d), d)
        return b.mul(coefficient, b.pow(self.argument(ctx), ctx.number(n), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        return b.div(
            b.factorial(self.m, d),
            b.pow(b.sub(ctx.number(1), self.argument(ctx), d), ctx.number(self.m + 1), d),
            d,
        )


@register("series", "four_arctan")
class FourArctan(ArctanSeries):
    """Члены arctan x умножены на 4. S=4 arctan x. Требуется |x|<1.

    NIST DLMF, формула 4.24.3.
    https://dlmf.nist.gov/4.24.E3
    """

    name = display_name = "four_arctan"

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        e, c, q = super().coefficient(n)
        return e, 4 * c, q

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.mul(ctx.number(4), super().analytic_sum(ctx), ctx.dps)


@register("series", "arcsin_x_minus_x")
class ArcsinRemainder(ArcsinSeries):
    """Ряд для arcsin x начинается со второго члена. S=arcsin x−x. Требуется |x|<1.

    NIST DLMF, формула 4.24.1.
    https://dlmf.nist.gov/4.24.E1
    """

    name = display_name = "arcsin_x_minus_x"

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return super().coefficient(n + 1)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.sub(super().analytic_sum(ctx), self.argument(ctx), ctx.dps)


@register("series", "half_asin_two_x")
class HalfArcsinDoubleX(_Taylor):
    """aₙ=C(2n,n)x^(2n+1)/(2n+1), S=arcsin(2x)/2. Требуется |x|<1/2.

    NIST DLMF, формула 4.24.1.
    https://dlmf.nist.gov/4.24.E1
    """

    name = display_name = "half_asin_two_x"
    PARAM_SPEC = {"x": {"type": "str", "required": True, "default": "0.2", "short": "x"}}

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        x = super().argument(ctx)
        b, d = ctx.backend, ctx.dps
        if b.sign(b.sub(ctx.number("0.5"), b.abs_val(x, d), d), d) <= 0:
            raise ValueError("half_asin_two_x requires |x| < 1/2")
        return x

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return 2 * n + 1, comb(2 * n, n), 2 * n + 1

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        return b.div(b.asin(b.mul(ctx.number(2), self.argument(ctx), d), d), ctx.number(2), d)


@register("series", "two_arcsin_square_x_halfed")
class ArcsinSquared(_Taylor):
    """aₙ=x^(2k)/(k² C(2k,k)), S=2 arcsin²(x/2). Требуется |x|<2.

    NIST DLMF, §4.24.
    https://dlmf.nist.gov/4.24
    """

    name = display_name = "two_arcsin_square_x_halfed"

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        x = super().argument(ctx)
        b, d = ctx.backend, ctx.dps
        if b.sign(b.sub(ctx.number(2), b.abs_val(x, d), d), d) <= 0:
            raise ValueError("two_arcsin_square_x_halfed requires |x| < 2")
        return x

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        m = n + 1
        return 2 * m, 1, m * m * comb(2 * m, m)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        a = b.asin(b.div(self.argument(ctx), ctx.number(2), d), d)
        return b.mul(ctx.number(2), b.mul(a, a, d), d)


@register("series", "cos_sqrt_x")
class CosSqrtX(_Taylor):
    """aₙ=(−x)ⁿ/(2n)!, S=cos(√x). Вещественный x≥0.

    NIST DLMF, формула 4.19.2.
    https://dlmf.nist.gov/4.19.E2
    """

    name = display_name = "cos_sqrt_x"

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        x = super().argument(ctx)
        if ctx.backend.sign(x, ctx.dps) < 0:
            raise ValueError("Real cos_sqrt_x requires x >= 0")
        return x

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        return b.div(
            b.mul(ctx.number((-1) ** n), b.pow(self.argument(ctx), ctx.number(n), d), d),
            b.factorial(2 * n, d),
            d,
        )

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        return b.cos(b.pow(self.argument(ctx), ctx.number("0.5"), d), d)


@register("series", "one_div_sqrt2_sin_xdivsqrt2")
class ScaledSine(_Taylor):
    """S=sin(x/√2)/√2, подстановка в ряд синуса.

    NIST DLMF, формула 4.19.1.
    https://dlmf.nist.gov/4.19.E1
    """

    name = "one_div_sqrt2_sin_xdivsqrt2"
    display_name = "scaled_sin"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        power = b.pow(self.argument(ctx), ctx.number(2 * n + 1), d)
        denominator = b.mul(ctx.number(2 ** (n + 1)), b.factorial(2 * n + 1, d), d)
        return b.div(b.mul(ctx.number((-1) ** n), power, d), denominator, d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        root = b.pow(ctx.number(2), ctx.number("0.5"), d)
        return b.div(b.sin(b.div(self.argument(ctx), root, d), d), root, d)


@register("series", "mean_sinh_sin")
class MeanSinhSin(ExpSeries):
    """aₙ=x^(4n+1)/(4n+1)!, S=(sinh x+sin x)/2.

    NIST DLMF, §4.33.
    https://dlmf.nist.gov/4.33
    """

    name = display_name = "mean_sinh_sin"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        return super().generate(4 * n + 1, ctx)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d, x = ctx.backend, ctx.dps, self.argument(ctx)
        sinh = b.div(b.sub(b.exp(x, d), b.exp(b.neg(x, d), d), d), ctx.number(2), d)
        return b.div(b.add(sinh, b.sin(x, d), d), ctx.number(2), d)


@register("series", "two_degree_x")
class TwoPowerX(ExpSeries):
    """aₙ=(x ln 2)ⁿ/n!, S=2ˣ.

    NIST DLMF, §4.2.
    https://dlmf.nist.gov/4.2
    """

    name = display_name = "two_degree_x"

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        return ctx.backend.mul(
            super().argument(ctx), ctx.backend.log(ctx.number(2), ctx.dps), ctx.dps
        )


@register("series", "ln_1plussqrt1plusxsquare_minus_ln_2")
class LogSqrtRemainder(_Taylor):
    """Интегрирование биномиального ряда даёт S=ln((1+√(1+x²))/2). Требуется |x|<1.

    NIST DLMF, §4.6.
    https://dlmf.nist.gov/4.6
    """

    name = "ln_1plussqrt1plusxsquare_minus_ln_2"
    display_name = "log_sqrt"
    unit_domain = True

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        m = n + 1
        return 2 * m, (-1) ** (m + 1) * comb(2 * m, m), 2 * m * 4**m

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d, x = ctx.backend, ctx.dps, self.argument(ctx)
        root = b.pow(b.add(ctx.number(1), b.mul(x, x, d), d), ctx.number("0.5"), d)
        return b.log(b.div(b.add(ctx.number(1), root, d), ctx.number(2), d), d)


@register("series", "sqrt_oneminussqrtoneminusx_div_x")
class NestedSqrt(_Taylor):
    """Вложенные радикалы. S=1/√(1+√(1−x)), включая x=0. Требуется |x|<1.

    NIST DLMF, §4.6.
    https://dlmf.nist.gov/4.6
    """

    name = "sqrt_oneminussqrtoneminusx_div_x"
    display_name = "nested_sqrt"
    unit_domain = True

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return n, comb(4 * n, 2 * n), 16**n * (2 * n + 1)

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        return ctx.backend.div(
            super().generate(n, ctx),
            ctx.backend.pow(ctx.number(2), ctx.number("0.5"), ctx.dps),
            ctx.dps,
        )

    def analytic_sum(self, ctx):
        # Rationalization includes the removable singularity x=0.
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        inner = b.pow(b.sub(ctx.number(1), self.argument(ctx), d), ctx.number("0.5"), d)
        return b.pow(b.add(ctx.number(1), inner, d), ctx.number("-0.5"), d)


@register("series", "erf")
class GaussianIntegral(_Taylor):
    """aₙ=(−1)ⁿx^(2n+1)/(n!(2n+1)). Здесь S=√π·erf(x)/2, учтите нормировку.

    NIST DLMF, формула 7.6.1.
    https://dlmf.nist.gov/7.6.E1
    """

    name = "erf"
    display_name = "gaussian_integral"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        numerator = b.mul(
            ctx.number((-1) ** n), b.pow(self.argument(ctx), ctx.number(2 * n + 1), d), d
        )
        return b.div(numerator, b.mul(b.factorial(n, d), ctx.number(2 * n + 1), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d = ctx.backend, ctx.dps
        root_pi = b.pow(b.pi(d), ctx.number("0.5"), d)
        return b.div(b.mul(root_pi, b.erf(self.argument(ctx), d), d), ctx.number(2), d)


@register("series", "exp_squared_erf")
class ExpSquaredErf(_Taylor):
    """aₙ=2·4ⁿn!x^(2n+1)/((2n+1)!√π), S=exp(x²)erf(x).

    NIST DLMF, формула 7.6.2.
    https://dlmf.nist.gov/7.6.E2
    """

    name = display_name = "exp_squared_erf"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        coefficient = b.div(
            b.mul(ctx.number(2 * 4**n), b.factorial(n, d), d), b.factorial(2 * n + 1, d), d
        )
        numerator = b.mul(coefficient, b.pow(self.argument(ctx), ctx.number(2 * n + 1), d), d)
        return b.div(numerator, b.pow(b.pi(d), ctx.number("0.5"), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        b, d, x = ctx.backend, ctx.dps, self.argument(ctx)
        return b.mul(b.exp(b.mul(x, x, d), d), b.erf(x, d), d)


@register("series", "si_x")
class SineIntegral(_Taylor):
    """Интегрируем sin(t)/t от 0 до x почленно. S=Si(x).

    NIST DLMF, формула 6.6.5.
    https://dlmf.nist.gov/6.6.E5
    """

    name = display_name = "si_x"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        numerator = b.mul(
            ctx.number((-1) ** n), b.pow(self.argument(ctx), ctx.number(2 * n + 1), d), d
        )
        return b.div(numerator, b.mul(b.factorial(2 * n + 1, d), ctx.number(2 * n + 1), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.si(self.argument(ctx), ctx.dps)


@register("series", "ci_x")
class CosineIntegral(_Taylor):
    """S=γ+ln x+Σⱼ≥₁(−1)ʲx^(2j)/((2j)!(2j)). Требуется x>0.

    NIST DLMF, формула 6.6.6.
    https://dlmf.nist.gov/6.6.E6
    """

    name = display_name = "ci_x"

    def argument(self, ctx):
        """Прочитать аргумент из параметров в числовом контексте ctx и проверить область
        определения.
        """
        x = super().argument(ctx)
        if ctx.backend.sign(x, ctx.dps) <= 0:
            raise ValueError("Real ci_x requires x > 0")
        return x

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d, x = ctx.backend, ctx.dps, self.argument(ctx)
        if n == 0:
            return b.euler_constant(d)
        if n == 1:
            return b.log(x, d)
        m = n - 1
        numerator = b.mul(ctx.number((-1) ** m), b.pow(x, ctx.number(2 * m), d), d)
        return b.div(numerator, b.mul(b.factorial(2 * m, d), ctx.number(2 * m), d), d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.ci(self.argument(ctx), ctx.dps)


@register("series", "ln2")
class ScaledLogTwo(_Taylor):
    """aₙ=x(−1)ⁿ/k, S=x ln 2.

    NIST DLMF, формула 4.6.1.
    https://dlmf.nist.gov/4.6.E1
    """

    name = display_name = "ln2"

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        return 1, (-1) ** n, n + 1

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.mul(self.argument(ctx), ctx.backend.log(ctx.number(2), ctx.dps), ctx.dps)


@register("series", "two_ln2")
class TwiceScaledLogTwo(ScaledLogTwo):
    """aₙ=x(12k²−1)/(k(4k²−1)²), S=2x ln 2. Сведение к логарифму через простые дроби.

    NIST DLMF, §4.6.
    https://dlmf.nist.gov/4.6
    """

    name = display_name = "two_ln2"

    def coefficient(self, n):
        """Для целого n ≥ 0 вернуть (степень x, числитель, знаменатель) коэффициента."""
        k = n + 1
        return 1, 12 * k * k - 1, k * (4 * k * k - 1) ** 2

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.mul(ctx.number(2), super().analytic_sum(ctx), ctx.dps)


@register("series", "euler_mascheroni")
class ScaledEulerConstant(_Taylor):
    """aₙ=x(1/k−ln(1+1/k)), S=xγ по определению постоянной Эйлера.

    NIST DLMF, §5.2.
    https://dlmf.nist.gov/5.2
    """

    name = display_name = "euler_mascheroni"

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        if n < 0:
            raise IndexError("negative term index")
        b, d = ctx.backend, ctx.dps
        inv = b.div(ctx.number(1), ctx.number(n + 1), d)
        term = b.sub(inv, b.log(b.add(ctx.number(1), inv, d), d), d)
        return b.mul(self.argument(ctx), term, d)

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        return ctx.backend.mul(self.argument(ctx), ctx.backend.euler_constant(ctx.dps), ctx.dps)
