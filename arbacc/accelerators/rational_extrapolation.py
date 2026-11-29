"""Normalized rational interpolation evaluated at zero (direct system).

https://doi.org/10.1093/jrsssb/qkae098 — rational extrapolation.
"""
from arbacc.core.registry import register
from ._literature import Model


@register("accelerators","rational_extrapolation")
class RationalExtrapolation(Model):
    """Normalized rational interpolation evaluated at zero (direct system)."""
    LITERATURE = {'citation': 'Normalized rational interpolation evaluated at zero (direct system).', 'url': 'https://doi.org/10.1093/jrsssb/qkae098', 'locator': 'rational extrapolation', 'relation': 'literature_family', 'implementation_note': 'Normalized rational interpolation evaluated at zero (direct system).'}
    name = display_name = "rational_extrapolation"
    PARAM_SPEC = {**Model.PARAM_SPEC,"q":{"type":"int","default":1,"min":0,"short":"q"},
                  "nodes":{"type":"str","default":"","short":"x"}}

    def system(self,v,n,a):
        q = self.params.get("q",1)
        if type(q)!=int or not 0<=q<=self.order:
            raise ValueError("q outside [0,order]")
        raw = self.params.get("nodes","")
        xs = [a.num(x.strip()) for x in raw.split(",")][n:n+len(v)] if raw else [
            a.quotient(a.num(1),a.num(n+j+1),"node") for j in range(len(v))]
        if len(xs)!=len(v):
            raise ValueError("not enough interpolation nodes")
        rows = []
        for x,y in zip(xs,v):
            powers = [a.num(1)]
            for _ in range(max(q,self.order-q)):
                powers.append(a.mul(powers[-1],x))
            rows.append(powers[:self.order-q+1]+[a.sub(a.num(0),a.mul(y,powers[j])) for j in range(1,q+1)])
        return rows,v
