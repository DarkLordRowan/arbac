"""Power substitutions in verified series; see https://dlmf.nist.gov/4.6.

Names match the C++ registry. Delegation passes backend numbers directly so
neither precision nor Arb radii are lost through a float/string round trip.
"""

from arbacc.core.registry import register, get
from arbacc.core.series import SeriesBase


class _PowerSubstitution(SeriesBase):
    PARAM_SPEC = {"x": {"type": "str", "required": True, "default": "0.5", "short": "x"}}
    base = ""
    power = 2
    negate = False

    def wrapped(self, ctx):
        """Построить исходный ряд после степенной подстановки в контексте ctx."""
        x = ctx.number(self.params["x"])
        if not ctx.backend.is_finite(x, ctx.dps):
            raise ValueError("x must be finite")
        argument = ctx.backend.pow(x, ctx.number(self.power), ctx.dps)
        return get("series", self.base)({"x": argument})

    def generate(self, n, ctx):
        """Вычислить член ряда aₙ по индексу n ≥ 0 в числовом контексте ctx."""
        result = self.wrapped(ctx).generate(n, ctx)
        return ctx.backend.neg(result, ctx.dps) if self.negate else result

    def analytic_sum(self, ctx):
        """Вычислить опорное значение в контексте ctx с его точностью и типом чисел."""
        result = self.wrapped(ctx).analytic_sum(ctx)
        return ctx.backend.neg(result, ctx.dps) if self.negate else result


@register("series", "sin_x2")
class SinSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в sin. Допустим любой конечный x.

    NIST DLMF, формула 4.19.1.
    https://dlmf.nist.gov/4.19.E1
    """

    name = display_name = "sin_x2"
    base = "sin"


@register("series", "cos_x2")
class CosSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в cos. Допустим любой конечный x.

    NIST DLMF, формула 4.19.2.
    https://dlmf.nist.gov/4.19.E2
    """

    name = display_name = "cos_x2"
    base = "cos"


@register("series", "sinh_x2")
class SinhSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в sinh. Допустим любой конечный x.

    NIST DLMF, формула 4.33.1.
    https://dlmf.nist.gov/4.33.E1
    """

    name = display_name = "sinh_x2"
    base = "sinh"


@register("series", "arcsin_x2")
class ArcsinSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в arcsin_x. Требуется |x|<1.

    NIST DLMF, формула 4.24.1.
    https://dlmf.nist.gov/4.24.E1
    """

    name = display_name = "arcsin_x2"
    base = "arcsin_x"


@register("series", "arctanh_x2")
class ArctanhSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в arctanh_x. Требуется |x|<1.

    NIST DLMF, формула 4.38.5.
    https://dlmf.nist.gov/4.38.E5
    """

    name = display_name = "arctanh_x2"
    base = "arctanh_x"


@register("series", "arctan_x2")
class ArctanSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в arctan_x. Требуется |x|<1.

    NIST DLMF, формула 4.24.3.
    https://dlmf.nist.gov/4.24.E3
    """

    name = display_name = "arctan_x2"
    base = "arctan_x"


@register("series", "arctan_x3")
class ArctanCubedArgument(_PowerSubstitution):
    """Подстановка z=x^3 в arctan_x. Требуется |x|<1.

    NIST DLMF, формула 4.24.3.
    https://dlmf.nist.gov/4.24.E3
    """

    name = display_name = "arctan_x3"
    base = "arctan_x"
    power = 3


@register("series", "ln1px4")
class LogQuarticArgument(_PowerSubstitution):
    """Подстановка z=x^4 в log1p. Требуется |x|<1.

    NIST DLMF, формула 4.6.1.
    https://dlmf.nist.gov/4.6.E1
    """

    name = display_name = "ln1px4"
    base = "log1p"
    power = 4


@register("series", "ln_1_plus_x3")
class LogCubicArgument(_PowerSubstitution):
    """Подстановка z=x^3 в log1p. Требуется |x|<1.

    NIST DLMF, формула 4.6.1.
    https://dlmf.nist.gov/4.6.E1
    """

    name = display_name = "ln_1_plus_x3"
    base = "log1p"
    power = 3


@register("series", "ln1_m_x2")
class LogOneMinusSquaredArgument(_PowerSubstitution):
    """Подстановка z=x^2 в ln1mx. Сменить знак каждого члена. Требуется |x|<1.

    NIST DLMF, формула 4.6.1.
    https://dlmf.nist.gov/4.6.E1
    """

    name = display_name = "ln1_m_x2"
    base = "ln1mx"
    negate = True
