"""Original absolute-gap criterion from Osada (1990), p.188."""

from arbacc.core.stopping import StoppingBase
from arbacc.core.registry import register


@register("stopping", "osada_literature_stop")
class OsadaLiteratureStop(StoppingBase):
    """При полном порядке сравниваем абсолютный разрыв с tolerance. Для чётного N сравниваются
    ρ[N,0] и ρ[N−2,1], для нечётного — ρ[N−1,1] и ρ[N−1,0]. Сам разрыв рассчитывается в
    osada_rho_automatic.

    N. Osada. SIAM J. Numer. Anal. 27 (1990), 178–189, с. 188.
    https://doi.org/10.1137/0727012
    """

    name = display_name = "osada_literature_stop"
    PARAM_SPEC = {}

    def should_stop(self, state, ctx):
        """Проверить состояние state после шага в вычислительном контексте ctx."""
        if (
            state.extra.get("literature_stop") is True
            and state.extra.get("math_status") == "full_order"
        ):
            self._reason = "Osada 1990 p.188 absolute difference criterion"
            return True
        return False
