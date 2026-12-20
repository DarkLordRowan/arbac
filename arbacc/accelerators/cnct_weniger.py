"""Van Wijngaarden condensation + Weniger delta: CNCT, Jentschura et al. 1999.

Original: https://arxiv.org/pdf/math/9809111, Eqs. (2.2)-(2.4), (3.14).

IMPORTANT: a(k) at exponentially large k must be computable by random
access. The ordinary Arbac Stream.get(k) may materialise all intermediate
terms, so this class REFUSES to use it. Supply a source with
source.term_at(k), returning the k-th non-negative term of a positive,
monotonically decreasing and summable series. No support for partial sums.

A_j = sum_{q>=0} 2**q a(2**q*(j+1)-1).
Then the alternating partial sums are accelerated by the original Arbac
Weniger transform using the next condensed term as omega estimate.

Each A_j is truncated numerically. The threshold is a HEURISTIC, not a
rigorous bound on the tail. An inconclusive condensation raises; no
silent claim of accurately computed infinite condensed sums.
"""

from __future__ import annotations
from arbacc.core.accelerator import AcceleratorBase, AlgoState
from arbacc.core.registry import get


class _PrecomputedTerms:
    kind = "terms"

    def __init__(self, terms):
        self.terms = terms

    def extend_to(self, n):
        """Обеспечить наличие элемента с индексом n ≥ 0 включительно."""
        if n < 0 or n >= len(self.terms):
            raise IndexError(n)

    def get(self, n):
        """Вернуть элемент с индексом n ≥ 0 в пределах доступного потока."""
        self.extend_to(n)
        return self.terms[n]

    def __len__(self):
        return len(self.terms)


# Intentionally NOT in the generic accelerator registry: normal streams
# materialise all 2^q-th terms and destroy memory. Use a sparse adapter.
class CNCTWeniger(AcceleratorBase):
    """CNCT для разреженного доступа к неотрицательным убывающим членам.

    order — целое 1…32, beta — конечный положительный сдвиг, condensation_tol>0
    задаёт порог усечения. max_condensation_steps — целое 8…8192. Режим
    condensation_rule задаёт четыре малых члена, относительный критерий, оценку
    хвоста с 0≤tail_ratio_bound<1 или внешний источник condensed_at(j).
    В последнем режиме численное усечение заменяется готовым коэффициентом.
    Jentschura et al., (2.2)–(2.4), (3.14), PDF с. 4, 6.
    https://arxiv.org/pdf/math/9809111#page=4
    """

    name = display_name = "cnct_weniger"
    PARAM_SPEC = {
        "order": {"type": "int", "min": 1, "default": 3, "short": "k"},
        "beta": {"type": "str", "default": "1", "short": "b"},
        "condensation_tol": {"type": "str", "default": "1e-24", "short": "ctol"},
        "max_condensation_steps": {"type": "int", "min": 8, "default": 512, "short": "maxq"},
        "condensation_rule": {
            "type": "enum",
            "values": ["legacy_four_small", "relative_published", "ratio_bound", "exact_callback"],
            "default": "legacy_four_small",
            "short": "rule",
        },
        "tail_ratio_bound": {"type": "str", "default": "0.5", "short": "ratio"},
    }

    def __init__(self, params=None):
        super().__init__(params)
        self.order = self.params.get("order", 3)
        self.max_steps = self.params.get("max_condensation_steps", 512)
        if type(self.order) is not int or not (1 <= self.order <= 32):
            raise ValueError("CNCT order must be integer 1..32")
        if type(self.max_steps) is not int or not (8 <= self.max_steps <= 8192):
            raise ValueError("max_condensation_steps must be integer in 8..8192")

    def required_input(self, state):
        # Contract is count of condensed coefficients, NOT number of raw
        # source evaluations or highest exponentially sampled index.
        """Число исходных отсчётов, нужных для следующего шага. state — AlgoState с iteration ≥ 0."""
        return state.iteration + self.order + 2

    def step(self, source, state, ctx):
        """Вычислить следующий шаг. source — поток членов ряда или значений последовательности,
        state — AlgoState до шага, ctx — арифметика и точность прогона.
        """
        if getattr(source, "kind", None) not in {"terms", None} or not callable(
            getattr(source, "term_at", None)
        ):
            raise TypeError(
                "CNCT requires random-access nonnegative series terms: source.term_at(k)"
            )
        b, d = ctx.backend, ctx.dps
        tol = ctx.number(self.params.get("condensation_tol", "1e-24"))
        if not b.is_finite(tol, d) or b.sign(tol, d) <= 0:
            raise ValueError("condensation_tol must be finite and positive")
        beta = ctx.number(self.params.get("beta", "1"))
        if not b.is_finite(beta, d) or b.sign(beta, d) <= 0:
            raise ValueError("CNCT beta must be positive and finite")
        zero, one = ctx.number(0), ctx.number(1)
        rule = self.params.get("condensation_rule", "legacy_four_small")
        if rule not in ("legacy_four_small", "relative_published", "ratio_bound", "exact_callback"):
            raise ValueError("unknown condensation rule")
        ratio = ctx.number(self.params.get("tail_ratio_bound", "0.5"))
        if rule == "ratio_bound" and (
            not b.is_finite(ratio, d)
            or b.sign(ratio, d) < 0
            or b.sign(b.sub(one, ratio, d), d) <= 0
        ):
            raise ValueError("tail ratio bound must be in [0,1)")
        if rule == "exact_callback" and not callable(getattr(source, "condensed_at", None)):
            raise TypeError("exact_callback requires source.condensed_at(j)")
        ncols = self.required_input(state)
        condensed = []
        calls = 0
        max_idx = 0
        depths = []
        tail_bounds = []
        for j in range(ncols):
            if rule == "exact_callback":
                total = ctx.number(source.condensed_at(j))
                if not b.is_finite(total, d) or b.sign(total, d) <= 0:
                    raise ValueError("condensed_at must return a positive finite coefficient")
                depths.append(0)
                tail_bounds.append(None)
                condensed.append(total if j % 2 == 0 else b.neg(total, d))
                continue
            # Aksenov et al. (2003), Eq. (14), odd coefficients from even ones.
            # Only use the identity for relative_published (legacy calculations unchanged).
            if rule == "relative_published" and j % 2:
                parent = (j - 1) // 2
                a = ctx.number(source.term_at(parent))
                calls += 1
                max_idx = max(max_idx, parent)
                parent_value = condensed[parent] if parent % 2 == 0 else b.neg(condensed[parent], d)
                total = b.div(b.sub(parent_value, a, d), ctx.number(2), d)
                if not b.is_finite(total, d) or b.sign(total, d) <= 0:
                    raise ArithmeticError("CNCT odd coefficient unresolved")
                condensed.append(b.neg(total, d))
                depths.append(0)
                tail_bounds.append(None)
                continue
            total = zero
            small = 0
            prev = None
            previous_summand = None
            tail = None
            for q in range(self.max_steps):
                index = (1 << q) * (j + 1) - 1
                a = ctx.number(source.term_at(index))
                calls += 1
                max_idx = max(max_idx, index)
                if not b.is_finite(a, d) or b.sign(a, d) < 0:
                    raise ValueError("CNCT source requires nonnegative finite terms")
                if prev is not None and b.sign(b.sub(a, prev, d), d) > 0:
                    raise ValueError("CNCT needs a monotonically nonincreasing source")
                prev = a
                summand = b.mul(ctx.number(1 << q), a, d)
                total = b.add(total, summand, d)
                if rule == "relative_published":
                    # Appendix A, line 12 of Aksenov et al. (2003):
                    # b_(j,k)/A_(j,k) <= tol, with tol=10^(-2-acc) in their program.
                    if b.sign(total, d) > 0 and (
                        summand == 0 or b.sign(b.sub(b.mul(tol, total, d), summand, d), d) > 0
                    ):
                        depths.append(q + 1)
                        break
                    continue
                if rule == "ratio_bound":
                    # Conditional bound: source must guarantee this ratio for ALL future summands.
                    # Checking observed ratios can reject a false assumption, not prove it.
                    if (
                        previous_summand is not None
                        and b.sign(b.sub(summand, b.mul(ratio, previous_summand, d), d), d) > 0
                    ):
                        raise ValueError("observed condensed summand violates supplied ratio bound")
                    previous_summand = summand
                    tail = b.div(b.mul(summand, ratio, d), b.sub(one, ratio, d), d)
                    if b.sign(b.sub(tol, tail, d), d) > 0:
                        depths.append(q + 1)
                        break
                    continue
                # small contribution is not itself a rigorous truncation
                # estimate; require a succession of negligible terms.
                scale = b.abs_val(total, d)
                if b.sign(b.sub(scale, one, d), d) < 0:
                    scale = one
                if b.sign(b.sub(b.abs_val(summand, d), b.mul(tol, scale, d), d), d) < 0:
                    small += 1
                else:
                    small = 0
                if small >= 4:
                    depths.append(q + 1)
                    break
            else:
                raise ArithmeticError(
                    f"CNCT condensed sum A_{j} did not reach tolerance in {self.max_steps} terms"
                )
            tail_bounds.append(b.to_str(tail, d) if tail is not None else None)
            condensed.append(total if j % 2 == 0 else b.neg(total, d))
        transform = get("accelerators", "weniger")(
            {"order": self.order, "beta": self.params.get("beta", "1"), "remainder": "next"}
        )
        intermediate = transform.step(
            _PrecomputedTerms(condensed), AlgoState(iteration=state.iteration), ctx
        )
        status = intermediate.extra.get("math_status", "unreported")
        if status not in {"full_order", "unreported"}:
            raise ArithmeticError(f"CNCT Weniger did not deliver full order (status={status})")
        result = state.with_estimate(intermediate.estimate)
        result.extra.update(
            math_status="full_order"
            if rule == "exact_callback"
            else "full_order_condensation_truncated",
            condensation_rigorous=False,
            condensation_rule=rule,
            conditional_tail_bounds=tail_bounds,
            ratio_bound_assumption=str(self.params.get("tail_ratio_bound", "0.5"))
            if rule == "ratio_bound"
            else None,
            condensed_terms=ncols,
            raw_source_calls=calls,
            max_raw_source_index=max_idx,
            condensation_depths=depths,
            calculated_condensed_terms=condensed,
        )
        return result
