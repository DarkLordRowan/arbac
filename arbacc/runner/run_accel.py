"""
Главный цикл акселератора.

Зачем нужен:
    Связывает вместе Stream, Accelerator, StoppingCriterion и Envelope.
    Управляет дотягиванием источника, вызывает step, проверяет критерии,
    обрабатывает онлайн-огибающие, останавливается.

    Это единственное место, где акселератор "крутится". Всё остальное —
    подготовка входа и сохранение выхода.

Как расширять:
    Для новых режимов (например, чекпоинтов) — добавлять хуки сюда.
    Интерфейсы Accelerator/Stopping/Envelope не меняются.
"""

from __future__ import annotations
from typing import Any

from arbacc.core.accelerator import AcceleratorBase, AlgoState
from arbacc.core.context import Context
from arbacc.core.envelope import EnvelopeBase
from arbacc.core.result import AcceleratedResult, IterationRecord
from arbacc.core.stopping import StoppingBase
from arbacc.core.stream import Stream


def failure_location(method, phase, iteration, exc):
    """Identify the mathematical call site even when a shared backend raises."""
    frames = []
    tb = exc.__traceback__
    while tb is not None:
        frame = tb.tb_frame
        module = frame.f_globals.get("__name__", "")
        frames.append(f"{module}.{frame.f_code.co_name}:{tb.tb_lineno}")
        tb = tb.tb_next
    sites = [f for f in frames if f.startswith("arbacc.accelerators.")]
    return {"method": method, "phase": phase, "iteration": iteration,
            "site": sites[-1] if sites else frames[-1],
            "type": type(exc).__name__, "detail": str(exc), "stack": frames}


def run_accelerator(
    source: Stream,
    accelerator: AcceleratorBase,
    stopping_criteria: list[StoppingBase],
    stopping_mode: str,
    online_envelopes: list[EnvelopeBase],
    ctx: Context,
    n_max: int,
    shadow_stop: bool = False,
    online_smoothing: dict | None = None,
    jump_detection: dict | None = None,
) -> AcceleratedResult:
    """
    Прогоняет акселератор по источнику до срабатывания критериев.

    Принимает:
        source             — источник (series + noise)
        accelerator        — акселератор
        stopping_criteria  — список критериев
        stopping_mode      — "any" | "all"
        online_envelopes   — огибающие с run_mode="during"
        ctx                — контекст
        n_max              — максимальное число членов источника

    Возвращает:
        AcceleratedResult с траекторией и финальной оценкой.
    """
    state = AlgoState(iteration=0, estimate=None, history=[], extra={})
    records: list[IterationRecord] = []
    stopped_by = ""
    status = "ok"

    from arbacc.core.online_diagnostics import OnlineDiagnostics
    diagnostics = OnlineDiagnostics(ctx,online_smoothing,jump_detection) if online_smoothing or jump_detection else None
    shadow_signals = {}
    invalid_k = []
    fresh = 0
    def metadata():
        out = {"invalid_envelope_iterations": invalid_k}
        if shadow_stop:out['shadow_stop_signals']=list(shadow_signals.values())
        if diagnostics:out['online_diagnostics']={'smoothing':online_smoothing,'jumps':diagnostics.events}
        for j, env in enumerate(online_envelopes):
            key = f"envelope:{env.name}"
            out[key if key not in out else f"{key}:{j}"] = env.result()
        return out

    while True:
        phase = "required_input"
        try:
            need = accelerator.required_input(state)
            if need > n_max:
                stopped_by = f"n_max({n_max})"
                break
            phase = "source"
            source.extend_to(need - 1)
            phase = "step"
            previous = state.iteration
            candidate = accelerator.step(source, state, ctx)
            if candidate.iteration <= previous or not ctx.backend.is_finite(candidate.estimate,ctx.dps):
                raise ArithmeticError("accelerator did not advance or returned a nonfinite estimate")
            state = candidate
        except Exception as e:
            status = "failed"
            stopped_by = f"exception: {type(e).__name__}"
            result = AcceleratedResult(
                accelerator=accelerator.name,
                params=dict(accelerator.params),
                iterations=records,
                estimate=records[-1].estimate if records else None,
                n_used=len(source),
                n_max=n_max,
                stopped_by=stopped_by,
                status=status,
                error=str(e),
                meta={**metadata(), "failure": failure_location(accelerator.name, phase, state.iteration, e)},
            )
            return result

        records.append(IterationRecord(
            k=state.iteration - 1,
            estimate=state.estimate,
            # ARBAC_GUI_M_AXIS_V4: actual observed source usage, including
            # any additional get() done inside accelerator.step.
            n_used=len(source),
        ))

        valid = valid_estimate(state) and (len(records)<2 or records[-1].n_used>records[-2].n_used)
        fresh = fresh+1 if valid else 0
        state.extra["fresh_history_length"] = fresh
        if not valid:
            invalid_k.append(records[-1].k)
        observed, observed_valid = diagnostics.observe(state.estimate, records[-1].n_used, valid) if diagnostics else (state.estimate,valid)
        for env in online_envelopes:
            env.observe(observed, records[-1].n_used, observed_valid)
        if diagnostics and not observed_valid:state.extra['fresh_history_length']=0;fresh=0
        criterion_stop = _should_stop(stopping_criteria, stopping_mode, state, ctx)
        if criterion_stop:
            reason = next(c._reason for c in stopping_criteria if c._reason)
            if not shadow_stop:stopped_by=reason;break
            shadow_signals.setdefault('criteria',{'reason':reason,'n_used':records[-1].n_used,'k':records[-1].k,'value':ctx.backend.to_str(state.estimate,ctx.dps)})
        triggered = [(i,env) for i,env in enumerate(online_envelopes) if env.says_stop()]
        if triggered:
            if not shadow_stop:stopped_by=f'envelope:{triggered[0][1].name}';break
            for i,env in triggered:
                key=f'envelope:{env.name}:{i}'
                shadow_signals.setdefault(key,{'reason':key,'n_used':records[-1].n_used,'k':records[-1].k,'value':ctx.backend.to_str(state.estimate,ctx.dps)})

    estimate = records[-1].estimate if records else None
    result = AcceleratedResult(
        accelerator=accelerator.name,
        params=dict(accelerator.params),
        iterations=records,
        estimate=estimate,
        n_used=len(source),
        n_max=n_max,
        stopped_by=stopped_by,
        status=status,
    )

    result.meta.update(metadata())
    return result


def valid_estimate(state):
    status = state.extra.get("math_status", "unreported")
    return status == "unreported" or status == "identity_order_zero" or status.startswith("full_order")


def _should_stop(
    criteria: list[StoppingBase],
    mode: str,
    state: AlgoState,
    ctx: Context,
) -> bool:
    """
    Проверяет, сработали ли критерии остановки.

    Принимает:
        criteria — список критериев
        mode     — "any" | "all"
        state    — состояние
        ctx      — контекст

    Возвращает:
        True, если нужно остановиться.

    Примечание:
        Каждый критерий сохраняет _reason при возврате True.
        Перед вызовом сбрасываем reason, чтобы не было stale.
    """
    if not criteria:
        return False
    results = []
    for c in criteria:
        c._reason = ""
        results.append(c.should_stop(state, ctx))
    if mode == "all":
        return all(results)
    return any(results)
