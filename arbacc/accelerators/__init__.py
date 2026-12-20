"""
Autodiscovery модулей-плагинов для акселераторов.

Принцип тот же, что у series/ и noise/.
"""

from __future__ import annotations
import importlib
import pkgutil
from pathlib import Path

_PKG_DIR = Path(__file__).parent


def _autodiscover() -> None:
    for info in pkgutil.iter_modules([str(_PKG_DIR)]):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        from arbacc.core.accelerator import AcceleratorBase
        from ._audit import instrument

        for cls in vars(module).values():
            if (
                isinstance(cls, type)
                and cls.__module__ == module.__name__
                and issubclass(cls, AcceleratorBase)
                and "step" in vars(cls)
            ):
                cls.step = instrument(cls.step)


_autodiscover()
