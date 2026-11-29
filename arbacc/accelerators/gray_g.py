"""G transformation with user-supplied auxiliary sequence.

https://doi.org/10.1137/0708037 — Gray, Atchison and McWilliams (1971).
"""
from arbacc.core.registry import register
from ._literature import Model


@register("accelerators","gray_g")
class GrayG(Model):
    """G transformation with user-supplied auxiliary sequence."""
    LITERATURE = {'citation': 'G transformation with user-supplied auxiliary sequence.', 'url': 'https://doi.org/10.1137/0708037', 'locator': 'Gray, Atchison and McWilliams (1971)', 'relation': 'literature_family', 'implementation_note': 'G transformation with user-supplied auxiliary sequence.'}
    name = display_name = "gray_g"
    PARAM_SPEC = {**Model.PARAM_SPEC,"auxiliary":{"type":"str","default":"","short":"x"}}

    def system(self,v,n,a):
        x = [a.num(item.strip()) for item in self.params.get("auxiliary","").split(",") if item.strip()]
        if len(x)<n+2*self.order:
            raise ValueError("supply at least n+2*order auxiliary values")
        return [[a.num(1)]+x[n+i:n+i+self.order] for i in range(len(v))],v
