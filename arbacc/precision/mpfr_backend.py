"""Вещественная арифметика GNU MPFR 4 через gmpy2.

Руководство MPFR, разделы Rounding, Basic Arithmetic Functions и
Special Functions: https://www.mpfr.org/mpfr-current/mpfr.html
Во всех методах dps — целое число десятичных цифр (>0). Для p цифр
используем ceil(p log2(10)) бит. Аргументы арифметики — числа контекста.
Внешние десятичные данные следует передавать строками, не через float.
"""
import operator
from functools import lru_cache
from fractions import Fraction

import gmpy2 as g

from .base import PrecisionBackend, register_backend


@lru_cache(maxsize=64)
def bits(dps):
    """Точная верхняя целая граница без округления логарифма."""
    p = operator.index(dps)
    if p < 1:
        raise ValueError("MPFR requires positive dps")
    return (10**p).bit_length()


def _operation(func):
    """Обернуть унарную операцию в локальный контекст, включая прямой вызов."""
    def evaluate(self, x, dps):
        with self.context(dps):
            return func(x)
    evaluate.__doc__ = f"{func.__name__}(x) в вещественной области определения."
    return evaluate


def _binary(func):
    """Оба операнда a и b должны быть числами, полученными через number."""
    def evaluate(self, a, b, dps):
        with self.context(dps):
            return func(a, b)
    evaluate.__doc__ = f"{func.__name__}(a, b) с округлением в заданной точности."
    return evaluate


@register_backend("mpfr")
class MPFRBackend(PrecisionBackend):
    """Точечная арифметика. Каждая задача получает свой экземпляр."""
    name = "mpfr"
    _rounds = dict(nearest=g.RoundToNearest, floor=g.RoundDown,
                   ceiling=g.RoundUp, toward_zero=g.RoundToZero,
                   away_from_zero=g.RoundAwayZero)
    SUPPORTED_ROUNDING = tuple(_rounds)
    _mode = "nearest"
    _active = None

    def context(self, dps):
        """Изолировать операции от чужой точности и границ экспоненты."""
        return g.context(precision=bits(dps), round=self._rounds[self._mode],
                         trap_divzero=True, trap_invalid=True, trap_overflow=True)

    def activate(self, dps):
        """Установить точность для операторов +, -, *, / внутри алгоритмов."""
        g.set_context(self.context(dps))
        self._active = dps

    def set_rounding(self, mode):
        """mode — одно из значений SUPPORTED_ROUNDING."""
        if mode not in self._rounds:
            raise ValueError(f"unsupported MPFR rounding: {mode}")
        self._mode = mode
        if self._active is not None:
            self.activate(self._active)

    def number(self, value, dps):
        """Преобразовать строку, целое, Fraction, mpfr или двоичный float."""
        with self.context(dps):
            if isinstance(value, Fraction):
                value = g.mpq(value.numerator, value.denominator)
            # Не подавляем проверку NaN в валидаторах параметров.
            if isinstance(value, str) and value.strip().lower() in ("nan", "+nan", "-nan"):
                return g.nan()
            if not isinstance(value, g.mpfr) and hasattr(value, "_mpf_"):
                # mpmath хранит знак, целую мантиссу и двоичный показатель.
                # Десятичная строка с фиксированным запасом теряет младшие
                # биты у границы округления (например, 1 + 2**-400).
                sign, mantissa, exponent, length = value._mpf_
                if length < 0:
                    from mpmath import mp

                    return g.nan() if mp.isnan(value) else g.inf(-1 if sign else 1)
                signed = -int(mantissa) if sign else int(mantissa)
                return g.mul_2exp(g.mpfr(signed), int(exponent))
            return g.mpfr(value)

    def to_str(self, value, dps):
        """Сохранить достаточно значащих цифр для обратного преобразования."""
        with self.context(dps):
            return format(value, f".{dps+3}g")

    def from_str(self, s, dps):
        """Восстановить сохранённое число. Для ввода с округлением служит number."""
        with self.context(dps) as ctx:
            ctx.round = g.RoundToNearest
            return g.mpfr(s)

    add = _binary(g.add)
    sub = _binary(g.sub)
    mul = _binary(g.mul)
    div = _binary(g.div)
    neg = _operation(operator.neg)
    abs_val = _operation(abs)
    sin = _operation(g.sin)
    cos = _operation(g.cos)
    atan = _operation(g.atan)
    asin = _operation(g.asin)
    exp = _operation(g.exp)
    log = _operation(g.log)
    erf = _operation(g.erf)
    gamma = _operation(g.gamma)

    def pow(self, base, exponent, dps):
        """Вещественная степень, включая целый показатель exponent."""
        with self.context(dps):
            return g.mpfr(base) ** exponent

    def zeta(self, s, dps):
        """Дзета-функция Римана для вещественного s, отличного от 1."""
        with self.context(dps):
            return g.zeta(s)

    def factorial(self, n, dps):
        """Факториал целого n >= 0, одно округление после целого произведения."""
        if n < 0 or int(n) != n:
            raise ValueError("expected nonnegative integer")
        return self.number(g.fac(int(n)), dps)

    def pi(self, dps):
        """Число π с текущим направлением округления."""
        with self.context(dps):
            return g.const_pi()

    def euler_constant(self, dps):
        """Постоянная Эйлера — Маскерони."""
        with self.context(dps):
            return g.const_euler()

    def abs_diff(self, a, b, dps):
        """Модуль разности двух приближений."""
        with self.context(dps):
            return abs(a-b)

    def digits_of(self, value, reference, dps):
        """Целая часть −lg абсолютной ошибки, dps при совпадении."""
        with self.context(dps):
            error = abs(self.number(value, dps) - self.number(reference, dps))
            return int(g.floor(-g.log10(error))) if error else dps

    def sign(self, a, dps):
        """Знак вещественного a, результат −1, 0 или 1."""
        return g.sign(a)

    def is_finite(self, x, dps):
        """Исключить NaN и обе бесконечности."""
        return g.is_finite(x)

    def with_error(self, value, error, dps):
        """Точечная оценка value. Для переноса радиуса error используется Arb."""
        return self.number(value, dps)

    def _special(self, name, dps, *args):
        """Функции вне gmpy2: mpmath с запасом, без перехода через double.

        Запас не доказывает правильное округление составной функции.
        """
        from mpmath import mp
        work = mp.clone()
        work.prec = bits(dps) + 64
        xs = []
        for x in args:
            num, den = x.as_integer_ratio()
            xs.append(work.mpf(int(num)) / int(den))
        result = getattr(work, name)(*xs)
        if not work.isfinite(result) or result.imag:
            raise ValueError(f"{name}: expected a finite real value")
        return self.number(result.real, dps)

    def si(self, x, dps):
        """Интегральный синус вещественного x."""
        return self._special("si", dps, x)

    def ci(self, x, dps):
        """Интегральный косинус при x > 0."""
        return self._special("ci", dps, x)

    def bessel_j(self, alpha, x, dps):
        """Функция Бесселя J порядка alpha в точке x."""
        return self._special("besselj", dps, alpha, x)

    def gamma_lower(self, alpha, x, dps):
        """Нижняя неполная гамма-функция при alpha > 0, x >= 0."""
        return self._special("gammainc", dps, alpha, 0, x)

    def lambertw(self, x, dps):
        """Главная вещественная ветвь W, x >= −1/e."""
        return self._special("lambertw", dps, x)

    def ellipk(self, m, dps):
        """Полный интеграл первого рода с параметром m < 1."""
        return self._special("ellipk", dps, m)

    def ellipe(self, m, dps):
        """Полный интеграл второго рода с параметром m <= 1."""
        return self._special("ellipe", dps, m)

    def legendre(self, n, x, dps):
        """Многочлен Лежандра степени n >= 0 в точке x."""
        return self._special("legendre", dps, n, x)
