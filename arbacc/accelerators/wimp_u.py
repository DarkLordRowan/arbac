"""Normalized Wimp U transform on the first m samples.

https://doi.org/10.1090/S0025-5718-1972-0303674-X — p. 251, equations 1–2.
"""
from arbacc.core.registry import register
from ._literature import Window
from math import comb
from ._literature import Arithmetic, _partials


@register("accelerators","wimp_u")
class WimpU(Window):
    """Normalized Wimp U transform on the first m samples."""
    LITERATURE = {'citation': 'Normalized Wimp U transform on the first m samples.', 'url': 'https://doi.org/10.1090/S0025-5718-1972-0303674-X', 'locator': 'p. 251, equations 1–2', 'relation': 'literature_family', 'implementation_note': 'Normalized Wimp U transform on the first m samples.'}
    name = display_name = "wimp_u"
    PARAM_SPEC = {**Window.PARAM_SPEC,"lambda":{"type":"str","default":"0","short":"lam"}}

    def required_input(self,state):
        return state.iteration+1

    def step(self,source,state,ctx):
        m = self.required_input(state)
        s = _partials(source,state,ctx,m)
        a = Arithmetic(ctx)
        num,den = a.num(0),a.num(0)
        for r,y in enumerate(s,1):
            x = a.add(a.num(self.params.get("lambda","0")),a.num(r))
            w = a.mul(a.num((-1)**(r+1)*comb(m,r)),a.pow(x,a.num(self.order+m)))
            num,den = a.add(num,a.mul(w,y)),a.add(den,w)
        out = state.with_estimate(a.quotient(num,den,"wimp.normalization"))
        out.extra.update(partials=s,math_status="full_order")
        return out
