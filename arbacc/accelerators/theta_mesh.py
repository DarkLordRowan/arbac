"""Theta transform obtained by applying the theta construction to Wynn's rho.

Weniger, Computer Physics Reports 10 (1989), §10.1, (10.1-10a–c),
https://arxiv.org/pdf/math/0306302 . Return even columns only.
"""
from arbacc.core.registry import register
from ._literature import Window


@register("accelerators", "theta_mesh")
class ThetaMesh(Window):
    """Uppercase Theta on increasing interpolation nodes."""
    name = display_name = "theta_mesh"
    width = 3
    LITERATURE = {
        "citation": "Weniger (1989), Nonlinear sequence transformations",
        "url": "https://arxiv.org/pdf/math/0306302",
        "locator": "§10.1, (10.1-10a–c)",
        "relation": "literature_family",
        "implementation_note": "Even columns on explicit or unit-spaced nodes.",
    }
    PARAM_SPEC = {**Window.PARAM_SPEC, "nodes": {"type": "str", "default": "", "short": "x"}}

    def evaluate(self, even, n, ctx, a):
        raw = self.params.get("nodes", "")
        if raw:
            items = raw.split(",")[n:n + len(even)]
            if len(items) != len(even):
                raise ValueError("too few Theta nodes")
            nodes = [a.num(item.strip()) for item in items]
        else:
            nodes = [a.num(n + j + 1) for j in range(len(even))]
        if any(a.sign(a.sub(y, x)) != 1 for x, y in zip(nodes, nodes[1:])):
            raise ValueError("Theta nodes must be strictly increasing")
        previous_odd = [a.num(0)] * len(even)
        for k in range(self.order):
            odd = []
            for j in range(len(even) - 1):
                span = a.sub(nodes[j + 2*k + 1], nodes[j])
                delta = a.sub(even[j + 1], even[j])
                odd.append(a.add(previous_odd[j + 1], a.quotient(span, delta, "theta.odd")))
            following = []
            for j in range(len(even) - 3):
                end = nodes[j + 2*k + 2]
                dl = a.sub(odd[j + 1], odd[j])
                dr = a.sub(odd[j + 2], odd[j + 1])
                num = a.mul(a.sub(end, nodes[j]), a.mul(a.sub(even[j + 2], even[j + 1]), dr))
                den = a.sub(a.mul(a.sub(end, nodes[j + 1]), dl),
                            a.mul(a.sub(nodes[j + 2*k + 1], nodes[j]), dr))
                following.append(a.sub(even[j + 1], a.quotient(num, den, "theta.even")))
            previous_odd, even = odd, following
        return even[0]
