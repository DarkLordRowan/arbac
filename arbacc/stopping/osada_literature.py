"""Original absolute-gap criterion from Osada (1990), p.188."""
from arbacc.core.stopping import StoppingBase
from arbacc.core.registry import register

@register('stopping','osada_literature_stop')
class OsadaLiteratureStop(StoppingBase):
    name=display_name='osada_literature_stop'
    PARAM_SPEC={}
    def should_stop(self,state,ctx):
        if state.extra.get('literature_stop') is True and state.extra.get('math_status')=='full_order':
            self._reason='Osada 1990 p.188 absolute difference criterion'
            return True
        return False
