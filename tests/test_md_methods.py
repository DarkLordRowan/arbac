import pytest
from arbacc.precision.mpmath_backend import MpmathBackend
from arbacc.core.context import Context
from arbacc.core.accelerator import AlgoState
from arbacc.core.registry import get
import arbacc.accelerators


@pytest.mark.parametrize(
    "name",
    [
        "weniger_b",
        "weniger_c",
        "weniger_lambda",
        "weniger_sigma",
        "weniger_mu",
        "bdg",
        "levin_l_ell",
        "weniger_s_ell",
        "weniger_m_ell",
        "weniger_linear_f",
        "weniger_linear_p",
        "germain_bonne",
        "gray_g",
        "rational_extrapolation",
        "wimp_u",
        "cnct_prefix",
        "theta_mesh",
    ],
)
def test_prefix_and_backend_agreement(name):
    pytest.importorskip("flint")
    from arbacc.precision.arb_backend import ArbBackend

    vals = []
    for backend in (MpmathBackend(), ArbBackend()):
        ctx = Context(backend, 50)
        params = {"order": 2}
        if name == "gray_g":
            params["auxiliary"] = "1,4,11,19,24"
        method = get("accelerators", name)(params)
        state = AlgoState()

        class Source:
            kind = "terms" if name == "cnct_prefix" else "sequence"

            def get(self, i):
                assert 0 <= i < method.required_input(state)
                return ctx.number(
                    str(
                        1 / (i + 1) ** 2
                        if name == "cnct_prefix"
                        else (1 + 1 / (i + 2) + 0.23 ** (i + 1))
                    )
                )

        if name == "wimp_u":
            state.iteration = 3
        vals.append(float(method.step(Source(), state, ctx).estimate))
    assert abs(vals[0] - vals[1]) < 1e-12, (name, vals)


def test_uppercase_theta_nonuniform_mesh():
    ctx = Context(MpmathBackend(), 50)
    method = get("accelerators", "theta_mesh")({"order": 1, "nodes": "1,2,4,8"})

    class Squares:
        kind = "sequence"

        def get(self, i):
            return ctx.number((i + 1) ** 2)

    value = method.step(Squares(), AlgoState(), ctx).estimate
    assert abs(value - ctx.number("71.5")) < ctx.number("1e-45")
