"""Collocation in powers of the first forward difference.

https://doi.org/10.1093/jrsssb/qkae098 — Germain–Bonne basis.
"""
from arbacc.core.registry import register
from ._literature import Model


@register("accelerators","germain_bonne")
class GermainBonne(Model):
    """Collocation in powers of the first forward difference."""
    LITERATURE = {'citation': 'Collocation in powers of the first forward difference.', 'url': 'https://doi.org/10.1093/jrsssb/qkae098', 'locator': 'Germain–Bonne basis', 'relation': 'literature_family', 'implementation_note': 'Collocation in powers of the first forward difference.'}
    name = display_name = "germain_bonne"
    def required_input(self,state):
        return super().required_input(state) + int(self.order>0)

    def system(self,v,n,a):
        rows = [[a.num(1)]+[a.pow(a.sub(y,x),a.num(j)) for j in range(1,self.order+1)]
                for x,y in zip(v,v[1:])]
        return rows,v[:-1]
