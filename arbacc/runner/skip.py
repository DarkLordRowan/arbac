"""
Пропуск уже посчитанных задач.

Зачем нужен:
    При перезапуске раннера после падения (или просто при повторном
    запуске с тем же конфигом) нужно пропустить те задачи, которые
    уже посчитаны и актуальны. Актуальность проверяется по
    input_hash + code_version в manifest.json.

    ВАЖНО: payload для input_hash должен строиться ОДНОЙ функцией —
    build_input_payload. Если строить его в двух местах (при сохранении
    и при проверке), они рано или поздно разойдутся и skip перестанет
    работать. Поэтому execute.py импортирует build_input_payload отсюда.

Как расширять:
    Если понадобится более мягкая проверка (только input_hash без
    code_version) — параметры should_skip.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Any

from arbacc.storage import active_file
from arbacc.storage.manifest import build_manifest, file_digest


def build_input_payload(task: dict[str, Any]) -> dict[str, Any]:
    """
    Строит payload для манифеста из задачи.

    Единственный источник правды для input_hash. Используется и при
    сохранении (execute.py), и при проверке (should_skip).

    Принимает:
        task — задача из плана

    Возвращает:
        словарь payload.
    """
    from arbacc.settings import STORAGE_FORMAT, STORAGE_ITER_STRIDE

    return {
        "storage": {"format": STORAGE_FORMAT, "stride": STORAGE_ITER_STRIDE},
        "precision": task["precision"],
        "series": task["series"],
        "noise": task["noise"],
        "accelerator": task["accelerator"],
        "postprocess": task.get("postprocess"),
        "envelope": task.get("envelope"),
    }


def expected_manifest(task: dict[str, Any]) -> dict[str, Any]:
    """
    Строит ожидаемый манифест для задачи.

    Принимает:
        task — задача из плана

    Возвращает:
        словарь манифеста.
    """
    return build_manifest(build_input_payload(task))


def _complete(folder, task, summary, stem, check_code_version):
    """Проверить конфигурацию, версию кода и целостность всех выходных файлов."""
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            return False
        expected = expected_manifest(task)
        if manifest.get("input_hash") != expected["input_hash"]:
            return False
        if check_code_version and manifest.get("code_version") != expected["code_version"]:
            return False
        if task["precision"].get("backend") == "mpfr" and manifest.get("deps") != expected["deps"]:
            return False
        result = json.loads((folder / summary).read_text(encoding="utf-8"))
        if not isinstance(result, dict) or (summary == "result.json" and result.get("status") != "ok"):
            return False
        files = {summary: file_digest(folder / summary)}
        if stem:
            trace = active_file(folder / stem)
            if trace is None:
                return False
            files[trace.name] = file_digest(trace)
        return manifest.get("artifacts") == files
    except (ValueError, OSError):
        return False


def should_skip(task: dict[str, Any], output_root: Path, check_code_version: bool = True) -> bool:
    """Пропустить только завершённый расчёт с неизменённой траекторией."""
    ids = task["ids"]
    folder = output_root / "accel" / ids["series_id"] / ids["noise_id"] / ids["accel_id"]
    return _complete(folder, task, "result.json", "iterations", check_code_version)


def parent_current(task, output_root, check_code_version=True):
    """Проверить родительский расчёт отдельно от параметров фильтра."""
    parent = dict(task, postprocess=None, envelope=None)
    return should_skip(parent, output_root, check_code_version)


def should_skip_post(task: dict[str, Any], output_root: Path, check_code_version: bool = True) -> bool:
    """Проверить родительскую траекторию и конкретный вариант постобработки."""
    ids = task["ids"]
    folder = output_root / "postprocess" / ids["series_id"] / ids["noise_id"] / ids["accel_id"]
    if not parent_current(task, output_root, check_code_version):
        return False
    if ids.get("post_id"):
        sub, stem = folder / "filters" / ids["post_id"], "values"
    elif ids.get("env_id"):
        sub, stem = folder / "envelopes" / ids["env_id"], None
    else:
        return False
    return _complete(sub, task, "summary.json", stem, check_code_version)
