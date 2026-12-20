"""Optional externally supplied omega_n, without altering legacy remainder modes."""

from arbacc.core.numeric_expression import numeric_expression
from .direct import Levin
from arbacc.core.user_numeric import NumericInput, input_specs


class HomeierInputs(Levin):
    PARAM_SPEC = {**Levin.PARAM_SPEC, **input_specs("omega")}

    def __init__(self, params=None):
        super().__init__(params)
        self.omega_input = NumericInput(self.params, "omega")

    def external_omega(self):
        """Указан ли явный источник остатка ω вместо стандартной модели."""
        return bool(self.omega_input)

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        if self.external_omega():
            return state.iteration + self.order + 1
        return super().required_input(state)

    def inverse_remainder(self, source, index, ctx):
        """Вычислить 1/ω для узла index ≥ 0 из потока source в контексте ctx."""
        if not self.external_omega():
            return super().inverse_remainder(source, index, ctx)
        b, d = ctx.backend, ctx.dps
        omega = self.omega_input.at(index, ctx, beta=self.beta(ctx))
        if b.sign(omega, d) == 0:
            raise ArithmeticError("external omega is zero or unresolved")
        return b.div(ctx.number(1), omega, d)
