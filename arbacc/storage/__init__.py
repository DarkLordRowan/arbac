"""
Публичный экспорт модулей storage.

Зачем:
    Единая точка для сохранения/загрузки в любом формате.

    save_iterations / load_iterations работают с:
        - iterations.parquet
        - iterations.jsonl.gz
        - iterations.jsonl
    Формат выбирается по settings.STORAGE_FORMAT.

Как расширять:
    Новые форматы — добавь функцию по образцу save_iterations.
"""

from __future__ import annotations
from pathlib import Path
from typing import Any

from arbacc.storage.jsonl import (
    write_jsonl,
    read_jsonl,
    stream_to_jsonl,
)
from arbacc.storage.manifest import build_manifest
from arbacc.storage.save import save_series, save_noise


# --- Сохранение -----------------------------------------------------


def save_iterations(
    path_stem: Path,
    rows: list[dict[str, Any]],
    fmt: str | None = None,
) -> Path:
    """
    Сохраняет iterations в выбранном формате.

    Принимает:
        path_stem — путь без расширения (например, dir/iterations).
        rows      — список словарей.
        fmt       — "jsonl" / "jsonl.gz" / "parquet".
                    None → из settings.STORAGE_FORMAT.

    Возвращает:
        путь к записанному файлу.
    """
    from arbacc.settings import STORAGE_FORMAT, STORAGE_PARQUET_COMPRESSION

    fmt = fmt or STORAGE_FORMAT

    if fmt == "parquet":
        from arbacc.storage.parquet import write_iterations_parquet

        p = path_stem.with_suffix(".parquet")
        write_iterations_parquet(
            p,
            rows,
            compression=STORAGE_PARQUET_COMPRESSION,
        )
        return _activate(path_stem, p)

    if fmt == "jsonl.gz":
        p = Path(str(path_stem) + ".jsonl.gz")
        write_jsonl(p, rows, compress=True)
        return _activate(path_stem, p)

    p = path_stem.with_suffix(".jsonl")
    write_jsonl(p, rows, compress=False)
    return _activate(path_stem, p)


def save_values(
    path_stem: Path,
    rows: list[dict[str, Any]],
    fmt: str | None = None,
) -> Path:
    """
    Сохраняет values (после фильтра) в выбранном формате.
    """
    from arbacc.settings import STORAGE_FORMAT, STORAGE_PARQUET_COMPRESSION

    fmt = fmt or STORAGE_FORMAT

    if fmt == "parquet":
        from arbacc.storage.parquet import write_values_parquet

        p = path_stem.with_suffix(".parquet")
        write_values_parquet(
            p,
            rows,
            compression=STORAGE_PARQUET_COMPRESSION,
        )
        return _activate(path_stem, p)

    if fmt == "jsonl.gz":
        p = Path(str(path_stem) + ".jsonl.gz")
        write_jsonl(p, rows, compress=True)
        return _activate(path_stem, p)

    p = path_stem.with_suffix(".jsonl")
    write_jsonl(p, rows, compress=False)
    return _activate(path_stem, p)


# --- Загрузка -------------------------------------------------------


_FORMATS = ("parquet", "jsonl.gz", "jsonl")


def _activate(stem: Path, path: Path) -> Path:
    """При смене формата отметить текущий файл, сохранив предыдущие данные."""
    marker = stem.with_suffix(".current")
    if marker.exists() or any(
        other != path and other.exists()
        for other in (stem.with_suffix("." + fmt) for fmt in _FORMATS)
    ):
        tmp = marker.with_suffix(".current.tmp")
        tmp.write_text(path.name, encoding="utf-8")
        tmp.replace(marker)
    return path


def active_file(stem: Path) -> Path | None:
    """Для старых каталогов без указателя сохранить исходный приоритет."""
    marker = stem.with_suffix(".current")
    selected = marker.read_text(encoding="utf-8") if marker.exists() else None
    for fmt in _FORMATS:
        path = stem.with_suffix("." + fmt)
        if (selected is None or selected == path.name) and path.is_file():
            return path
    return None


def load_iterations(path_stem: Path) -> list[dict[str, Any]]:
    """Прочитать активную траекторию по пути без расширения."""
    path = active_file(path_stem)
    if path is None:
        return []
    if path.suffix == ".parquet":
        from arbacc.storage.parquet import read_iterations_parquet

        return read_iterations_parquet(path)
    return read_jsonl(path)


def load_values(path_stem: Path) -> list[dict[str, Any]]:
    """Прочитать активный результат фильтра по пути без расширения."""
    path = active_file(path_stem)
    if path is None:
        return []
    if path.suffix == ".parquet":
        from arbacc.storage.parquet import read_values_parquet

        return read_values_parquet(path)
    return read_jsonl(path)


__all__ = [
    "write_jsonl",
    "read_jsonl",
    "stream_to_jsonl",
    "build_manifest",
    "save_series",
    "save_noise",
    "save_iterations",
    "save_values",
    "load_iterations",
    "load_values",
]
