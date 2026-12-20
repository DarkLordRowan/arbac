"""Literal epsilon table (Chang et al. 2019, 2.6) and Osada 1990, section 6.
Legacy guarded implementations remain available for reproducibility.
"""

from arbacc.core.accelerator import AcceleratorBase
from arbacc.core.registry import register
from .direct import _FixedOrder, _partials
from .osada_extended import exponent_T


def rho_table(values, factor, last, ctx):
    """Return columns 0..last, with explicit refusal of singular cells."""
    b, d = ctx.backend, ctx.dps
    previous = [ctx.number(0)] * (len(values) + 1)
    row = list(values)
    columns = [row]
    for j in range(1, last + 1):
        next_row = []
        for i in range(len(row) - 1):
            den = b.sub(row[i + 1], row[i], d)
            if not b.is_finite(den, d) or b.sign(den, d) == 0:
                raise ArithmeticError(f"singular/unresolved cell j={j}, n={i}")
            value = b.add(previous[i + 1], b.div(factor(j), den, d), d)
            if not b.is_finite(value, d):
                raise ArithmeticError("nonfinite table cell")
            next_row.append(value)
        previous, row = row, next_row
        columns.append(row)
    return columns


@register("accelerators", "wynn_epsilon_strict")
class WynnEpsilonStrict(_FixedOrder):
    """ε Винна. ε[−1,n]=0, ε[0,n]=sₙ, ε[j+1,n]=ε[j−1,n+1]+1/Δε[j,n]. Оценки берут из чётных
    столбцов.
    """

    name = display_name = "wynn_epsilon_strict"
    LITERATURE = {
        "citation": "NIST Digital Library of Mathematical Functions",
        "url": "https://dlmf.nist.gov/3.9.E11",
        "locator": "(3.9.11)",
        "relation": "literature_family",
        "implementation_note": "Fixed order, literal epsilon recursion, no substitution for undefined cells.",
    }

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 2 * self.order + 1

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        n = state.iteration
        k = self.order
        s = _partials(source, state, ctx, self.required_input(state))
        value = rho_table(s[n : n + 2 * k + 1], lambda j: ctx.number(1), 2 * k, ctx)[-1][0]
        out = state.with_estimate(value)
        out.extra.update(
            partials=s,
            requested_order=k,
            achieved_order=k,
            math_status="full_order" if k else "identity_order_zero",
        )
        return out


@register("accelerators", "osada_rho_automatic")
class OsadaRhoAutomatic(AcceleratorBase):
    """Автоматический ρ Осады. В таблице с S₀=0 показатель θ уточняется по префиксу, числитель
    рекурсии равен j−1−θ для столбца j. Выбор ответа зависит от чётности N.

    Osada (1990) pp.187-188, (6.1), (6.2); prefix of S_1..S_N, S_0=0.

    N even: output rho[N,N,0]; N odd: output rho[N,N-1,1].
    Both stopping comparisons are reported, not used to truncate the table.
    Starts at N=3, the first nontrivial exponent estimate (N=2 has theta=0).
    No clipping, regularisation, shifting or lower-order rescue.
    """

    name = display_name = "osada_rho_automatic"
    PARAM_SPEC = {"tolerance": {"type": "str", "default": "1e-8", "short": "tol"}}
    LITERATURE = {
        "citation": "Osada, SIAM J. Numer. Anal. 27 (1990) 178-189",
        "url": "https://doi.org/10.1137/0727012",
        "locator": "(6.1),(6.2), pp. 187–188, Table 6",
        "relation": "literature_family",
        "implementation_note": "Original prefix automatic rho, includes S_0=0 and parity-dependent exponent and output.",
    }

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 3

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d = ctx.backend, ctx.dps
        N = self.required_input(state)
        partials = _partials(source, state, ctx, N)
        s = [ctx.number(0)] + partials[:N]
        auxiliary = [ctx.number(0)] + [exponent_T(s, m, ctx) for m in range(1, N - 1)]
        odd = N % 2
        column = N - 2 - odd
        theta = rho_table(auxiliary, lambda j: ctx.number(j + 1), column, ctx)[-1][odd]
        tab = rho_table(s, lambda j: b.sub(ctx.number(j - 1), theta, d), N - odd, ctx)
        result = tab[N - odd][odd]
        # p.188: even compares rho_(N,N)^(0) with rho_(N,N-2)^(1);
        # odd compares the two neighbouring entries of column N-1.
        other = tab[N - 2][1] if not odd else tab[N - 1][0]
        gap = b.abs_val(b.sub(result, other, d), d)
        tol = ctx.number(self.params.get("tolerance", "1e-8"))
        if not b.is_finite(tol, d) or b.sign(tol, d) <= 0:
            raise ValueError("tolerance must be positive")
        out = state.with_estimate(result)
        out.extra.update(
            partials=partials,
            math_status="full_order",
            achieved_order=(N - odd) // 2,
            theta_estimate=b.to_str(theta, d),
            literature_stop=b.sign(b.sub(tol, gap, d), d) > 0,
            literature_gap=b.to_str(gap, d),
            prefix_length=N,
        )
        return out


@register("accelerators", "aitken_delta2_strict")
class AitkenStrict(AcceleratorBase):
    """Δ² Эйткена. Tₙ = sₙ − (Δsₙ)²/Δ²sₙ. Один шаг использует три соседние точки."""

    name = display_name = "aitken_delta2_strict"
    LITERATURE = {
        "citation": "Chang et al. (2019), Eq. (1.8); Aitken delta squared",
        "url": "https://doi.org/10.1007/s11075-019-00695-w",
        "locator": "(1.8)",
        "relation": "literature_family",
        "implementation_note": "Current triple only; undefined denominator raises.",
    }
    PARAM_SPEC = {}

    def required_input(self, state):
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + 3

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        b, d, n = ctx.backend, ctx.dps, state.iteration
        s = _partials(source, state, ctx, n + 3)
        x = b.sub(s[n + 1], s[n], d)
        y = b.sub(s[n + 2], s[n + 1], d)
        den = b.sub(y, x, d)
        if b.sign(den, d) == 0:
            raise ArithmeticError("Aitken delta squared undefined")
        v = b.sub(s[n], b.div(b.mul(x, x, d), den, d), d)
        if not b.is_finite(v, d):
            raise ArithmeticError("Aitken nonfinite")
        out = state.with_estimate(v)
        out.extra.update(partials=s, math_status="full_order", used_start_index=n)
        return out
