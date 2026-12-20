"""
Единая логика id для всех узлов фреймворка.

Зачем:
    id используется в трёх местах:
      - в путях output (out/accel/<series_id>/<noise_id>/<accel_id>/),
      - в task_id (для сортировки и отображения),
      - в applies_to (пользователь пишет "zeta_s3" — матчится по id).

    Один id для всего — проще и последовательнее. Если логика
    поменяется, правится ТОЛЬКО эта функция.

Формат id:
    <type>_<short1><val1><short2><val2>...

    Порядок параметров — как в PARAM_SPEC плагина.
    Числа: short+value без '='.     Пример: dw11, th0p5
    Строки/enum: short+short_value. Пример: rmaf, uaobs
    Спецсимволы убираются: . -> p, - -> m, , = пробел -> удаляются.

    Пример: emd_w11dw11th0p5mh20rmafuaobs

Имя функции:
    'id' использовать нельзя — перекрывает builtin. Но по смыслу
    node_id — это ТОТ САМЫЙ единственный id.
"""

from __future__ import annotations
import json
import hashlib
import re
from typing import Any


#: Значения-дефолты для extra. Если значение равно дефолту — не
#: добавляется в id (чтобы не удлинять без нужды).
_EXTRA_DEFAULTS = {
    "seed": 0,
    "backend": "mpmath",
}


def canonical_json(obj: Any) -> str:
    """
    Канонизирует объект в JSON: сортировка ключей, без пробелов.

    Принимает:
        obj — любой JSON-сериализуемый объект.

    Возвращает:
        строку.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _clean(s: str) -> str:
    """
    Убирает символы, неудобные в путях и id.

    - запятые, знаки равенства, пробелы — удаляются;
    - точка → 'p', минус → 'm';
    - все не-ASCII символы → '_' (защита от случайной кириллицы
      или других юникод-символов в параметрах).
    """
    for ch in (",", "=", " "):
        s = s.replace(ch, "")
    s = s.replace(".", "p")
    s = s.replace("-", "m")
    # Защита от не-ASCII.
    s = "".join(c if ord(c) < 128 else "_" for c in s)
    return s


def node_id(
    kind: str,
    type_name: str,
    params: dict[str, Any],
    extra: dict[str, Any] | None = None,
) -> str:
    """
    Читаемый id узла: '<type>_<short_params>[_<extra>]'.

    Принимает:
        kind      — категория ("series" | "noise" | "accelerators" |
                    "stopping" | "postprocess" | "envelopes").
        type_name — имя типа ("zeta", "gaussian", "aitken_delta2", ...).
        params    — параметры узла.
        extra     — доп. поля (dps, backend, seed). Значения,
                    совпадающие с дефолтом, опускаются.

    Возвращает:
        строку.

    Пример:
        node_id("series", "zeta", {"s": 3})
            = "zeta_s3"
        node_id("series", "cos", {"x": 0.6})
            = "cos_x0p6"
        node_id("noise", "gaussian", {"sigma": "1e-6"},
                {"seed": 42})
            = "gaussian_sig1em6_seed42"
        node_id("accelerators", "aitken_delta2", {},
                {"dps": 50, "backend": "mpmath"})
            = "aitken_delta2_dps50"
    """
    # Короткое представление params — через плагин.
    params_str = ""
    try:
        from arbacc.core.registry import get as _get

        Cls = _get(kind, type_name)
        params_str = Cls.format_short_params(params or {})
    except Exception:
        params_str = ""

    parts = [type_name]
    if params_str:
        parts.append(_clean(params_str))

    # Custom numerical inputs can be long, contain path separators, or share
    # a truncated display label. Hash the full input, not its display form.
    custom_keys = {
        prefix + "_" + suffix
        for prefix in ("omega", "grid", "delta", "p", "q", "zeta0", "zeta1", "zeta2")
        for suffix in ("expression", "values", "csv", "column", "callable")
    }
    if any(callable(v) for v in (params or {}).values()):
        raise ValueError(
            "Python callables are in-process only; use expressions or CSV in serialized jobs"
        )
    custom = {k: v for k, v in (params or {}).items() if k in custom_keys and v not in (None, "")}
    if kind == "series" and type_name in (
        "sequence_formula",
        "sequence_values",
        "sequence_csv",
        "benchmark_synthetic",
    ):
        custom = dict(params or {})
    if custom:
        if type_name == "benchmark_synthetic":
            parts = [type_name, _clean(str(params.get("model", "power")))]
        from pathlib import Path

        for k, v in list(custom.items()):
            if (k.endswith("_csv") or (type_name == "sequence_csv" and k == "path")) and v:
                custom[k + "_sha256"] = hashlib.sha256(Path(v).read_bytes()).hexdigest()
        parts.append(
            "input" + hashlib.sha256(canonical_json(custom).encode("utf8")).hexdigest()[:24]
        )

    if extra:
        for k in sorted(extra.keys()):
            v = extra[k]
            if v is None:
                continue
            if k in _EXTRA_DEFAULTS and v == _EXTRA_DEFAULTS[k]:
                continue
            parts.append(f"{k}{_clean(str(v))}")

    raw = "_".join(parts)
    # Preserve safe legacy IDs. Unsafe Windows components and long components
    # need a readable prefix plus a hash of the *complete* configuration.
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", raw).rstrip(". ")
    reserved = re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", safe, re.I)
    if safe != raw or len(raw) > 120 or reserved or safe in ("", ".", ".."):
        fingerprint = canonical_json(
            {
                "kind": kind,
                "type": type_name,
                "params": params or {},
                "extra": extra or {},
                "custom": custom,
            }
        )
        safe = (
            (safe[:88].rstrip(". ") or "node")
            + "_"
            + hashlib.sha256(fingerprint.encode("utf8")).hexdigest()[:24]
        )
    return safe
