"""Проверка соответствия справочника реестру плагинов."""

import pytest
from tools.catalogue import ROOT, SECTIONS, render
from arbacc.core.registry import get, list_registered


@pytest.mark.parametrize("kind", SECTIONS)
def test_reference_matches_registry(kind):
    text = (ROOT / "docs" / f"{kind}.md").read_text(encoding="utf-8")
    assert text == render(kind), "Обновите справочник командой python -m tools.catalogue"
    for name in list_registered(kind)[kind]:
        cls = get(kind, name)
        assert cls.__dict__.get("__doc__"), name
        assert f"## `{name}`\n" in text, name


def test_source_directories_have_readmes():
    roots = [
        ROOT / folder
        for folder in ("arbacc", "gui", "arbac_research", "tests", "research_tests", "tools")
    ]
    directories = {p.parent for base in roots for p in base.rglob("*.py")}
    for folder in [ROOT, ROOT / "docs", ROOT / "examples", *directories]:
        assert (folder / "README.md").is_file(), folder


def test_rump_poles_are_not_reported_as_limits():
    for index in (1, 2, 4):
        cls = get("series", f"rump_seq{index}")
        instance = cls({"x": "0"})
        assert "предела нет" in cls.__doc__
        assert not instance.true_limit_exists
