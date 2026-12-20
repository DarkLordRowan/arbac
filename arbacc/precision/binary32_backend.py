"""IEEE single precision for real Rump recurrences and transforms."""

import numpy as np
from .base import register_backend
from .float64_backend import Float64Backend


@register_backend("binary32")
class Binary32Backend(Float64Backend):
    name = "binary32"

    def activate(self, dps):
        if dps != 7:
            raise ValueError("binary32 requires dps=7")

    def number(self, x, dps):
        return np.float32(x)

    from_str = number

    def to_str(self, x, dps):
        return str(np.float32(x))

    def sign(self, a, dps):
        return int(a > 0) - int(a < 0)

    def div(self, a, b, dps):
        if b == 0:
            raise ZeroDivisionError("binary32")
        return np.float32(a) / np.float32(b)

    def factorial(self, n, dps):
        x = np.float32(1)
        for i in range(2, int(n) + 1):
            x *= np.float32(i)
        return x

    def pi(self, dps):
        return np.float32(np.pi)

    def euler_constant(self, dps):
        return np.float32("0.5772156649")

    def digits_of(self, value, reference, dps):
        return min(7, super().digits_of(value, reference, dps))

    def _mpf(self, *args):
        raise NotImplementedError("unsupported binary32 special function")

    gamma_lower = _mpf


def binary(op):
    return lambda self, a, b, dps: op(np.float32(a), np.float32(b))


def unary(op):
    return lambda self, a, dps: op(np.float32(a))


for key, op in dict(
    add=np.add, sub=np.subtract, mul=np.multiply, pow=np.power, abs_diff=lambda a, b: abs(a - b)
).items():
    setattr(Binary32Backend, key, binary(op))
for key, op in dict(
    sin=np.sin,
    cos=np.cos,
    log=np.log,
    exp=np.exp,
    atan=np.arctan,
    asin=np.arcsin,
    neg=np.negative,
    abs_val=np.abs,
).items():
    setattr(Binary32Backend, key, unary(op))


def special(key):
    def call(self, x, dps):
        from scipy import special

        return getattr(special, key)(np.float32(x))

    return call


for key in ("gamma", "erf"):
    setattr(Binary32Backend, key, special(key))
