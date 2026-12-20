"""Local real fractional-linear fit on four or three consecutive values. Experimental ARBAC variant.

Reference for the three-point theorem and fixed point equation (not this selection rule):
A. Einav, Complex Analysis II, Michaelmas, section on Möbius transformations,
https://www.maths.dur.ac.uk/users/amit.einav/CA2/Lectures/CA2_michaelmas.pdf
Application: S. M. Rump, ETNA 52 (2020) 358–369, https://doi.org/10.1553/etna_vol52s358.
Normalize y=(x-x0)/(x1-x0); observations become 0,1,u,v. Interpolate
F(z)=(a*z+1)/(c*z+1) with F(1)=u,F(u)=v. Fixed points solve
c*z²+(1-a)*z-1=0. Select a finite real point by |F'|. Neither beta nor
the recurrence is supplied. 'repelling' is a structural prior; do not
interpret it as an automatic choice for arbitrary convergent sequences.

Model reciprocal is an ARBAC specialization, not a formula attributed to Einav.
If t_n=y_(n+1)/y_n and y has just two modes, t_(n+1)=S-P/t_n.
Fit x -> y -> z by w=x*(z-y)/(y-x), S=z+w, P=w*y. For distinct
real fixed points the smaller absolute root repels since |F'(r)|=|P/r²|.
This assumes a pole at zero. Translation of a sequence generally breaks it.
"""

from ..core.registry import register
from ._r9 import Local


@register("accelerators", "mobius_window")
class MobiusWindow(Local):
    """Модель Мёбиуса. Если sₙ₊₁=(a sₙ+b)/(c sₙ+d), то предел удовлетворяет cL²+(d−a)L−b=0."""

    LITERATURE = {
        "citation": "A. Einav, Complex Analysis II, Michaelmas Term",
        "url": "https://www.maths.dur.ac.uk/users/amit.einav/CA2/Lectures/CA2_michaelmas.pdf",
        "locator": "Möbius transformations, Three points theorem and fixed points",
        "relation": "experimental_variant",
        "implementation_note": "The four-point fit, constrained three-point fit and branch choice are ARBAC extensions.",
    }
    name = display_name = "mobius_window"
    width = 4
    PARAM_SPEC = {
        "branch": dict(
            type="enum", values=["attracting", "repelling"], default="attracting", short="br"
        ),
        "model": dict(type="enum", values=["free", "reciprocal"], default="free", short="mod"),
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.branch = self.params.get("branch", "attracting")
        if self.branch not in ("attracting", "repelling"):
            raise ValueError("bad branch")

        self.model = self.params.get("model", "free")
        if self.model not in ("free", "reciprocal"):
            raise ValueError("bad model")
        self.width = 3 if self.model == "reciprocal" else 4

    def reciprocal(self, w, b):
        """Выбрать корень обратной модели по окну w, используя операции b."""
        x, y, z = w
        if not b.sign(x) or not b.sign(y):
            raise ArithmeticError("reciprocal.pole")
        ratio = b.div(b.sub(z, y), b.sub(y, x), "reciprocal.increment")
        v = b.mul(x, ratio)
        total = b.add(z, v)
        prod = b.mul(y, v)
        if not b.sign(prod) or not b.sign(total):
            raise ArithmeticError("reciprocal.degenerate_or_tied")
        disc = b.sub(b.mul(total, total), b.mul(b.n(4), prod))
        if not b.is_finite(disc) or b.sign(disc) <= 0:
            raise ArithmeticError("reciprocal.nonreal_or_repeated")
        d = b.pow(disc, b.n("0.5"))
        denom = b.add(total, d) if b.sign(total) > 0 else b.sub(total, d)
        large = b.div(denom, b.two, "reciprocal.large")
        small = b.div(prod, large, "reciprocal.small")
        if (
            not b.is_finite(small)
            or not b.sign(small)
            or b.sign(b.sub(b.abs_val(large), b.abs_val(small))) <= 0
        ):
            raise ArithmeticError("reciprocal.unresolved")
        return (small if self.branch == "repelling" else large), dict(
            branch=self.branch, model=self.model
        )

    def evaluate(self, w, b):
        """Вычислить оценку по полному окну w в арифметике b, сохранив привязку к правому
        концу.
        """
        if self.model == "reciprocal":
            return self.reciprocal(w, b)
        x, y, z, t = w
        a, m, s, div = b.add, b.mul, b.sub, b.div
        one = b.one
        dx = s(y, x)
        u = div(s(z, x), dx, "mobius.normalization")
        v = div(s(t, x), dx, "mobius.normalization")
        if not b.sign(s(u, one)) or not b.sign(s(v, one)):
            raise ArithmeticError("mobius.repeated_node")
        c = div(s(s(v, one), m(u, s(u, one))), m(u, s(u, v)), "mobius.interpolation")
        A = a(m(u, c), s(u, one))
        det = s(A, c)
        if not b.sign(det) or not b.is_finite(det):
            raise ArithmeticError("mobius.singular_map")
        B = s(one, A)
        if c == 0:
            candidates = [div(one, B, "mobius.affine")]
        else:
            disc = a(m(B, B), m(b.n(4), c))
            if b.sign(disc) <= 0 or not b.is_finite(disc):
                raise ArithmeticError("mobius.nonreal_or_repeated_roots")
            d = b.pow(disc, b.n("0.5"))
            q = div(b.neg(a(B, d) if b.sign(B) >= 0 else s(B, d)), b.two, "mobius.quadratic")
            candidates = [div(b.neg(one), q, "mobius.small_root"), div(q, c, "mobius.large_root")]
        for root in candidates:
            den = a(m(c, root), one)
            if not b.sign(den):
                continue
            direction = b.sign(s(b.abs_val(det), m(den, den)))
            if direction == (-1 if self.branch == "attracting" else 1):
                return a(x, m(dx, root)), {"branch": self.branch}
        raise ArithmeticError("mobius.unresolved_branch")
