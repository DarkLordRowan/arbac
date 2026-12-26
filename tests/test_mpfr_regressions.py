"""Проверки округления, групповых запусков и повторного чтения результатов."""
import json
from pathlib import Path

import gmpy2 as g
import pytest
from mpmath import mp

from arbacc import settings
from arbacc.core import Context, get
from arbacc.precision import get_backend
from arbacc.runner import build_plan, execute_accel, execute_post, should_skip, should_skip_post
from arbacc.storage import load_iterations, load_values, save_iterations, save_values


@pytest.fixture
def config():
    path = Path(__file__).parents[1] / "examples/mpfr.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def local_arithmetic():
    with g.context(g.get_context()):
        yield


@pytest.mark.parametrize("mode", get_backend("mpfr").SUPPORTED_ROUNDING)
@pytest.mark.parametrize("sign", [-1, 1])
def test_boundary(mode, sign):
    """Перенос чисел с обеих сторон границы, включая точную середину."""
    ctx = Context(get_backend("mpfr"), 30, mode)
    high = mp.clone()
    high.prec = 512
    for delta in (-1, 0, 1):
        for mid in (0, 1):
            num = sign * ((1 << 400) + (mid << 300) + delta)
            expected = g.mpfr(g.mpq(num, 1 << 400))
            assert ctx.number(high.ldexp(high.mpf(num), -400)) == expected


@pytest.mark.parametrize("p", [30, 60, 100])
def test_envelope_preserves_mpfr_bits(p):
    ctx = Context(get_backend("mpfr"), p)
    with mp.workprec(53):
        band = get("envelopes", "range_band")({"window": 3})
        band.observe(ctx.number(0), 1)
        band.observe(ctx.number(1), 2)
        band.observe(g.next_above(ctx.number(1)), 3)
        assert band.raw[0] == 0
        assert band.raw[-1] > band.raw[-2]
        assert band.prec.prec == g.get_context().precision


@pytest.mark.parametrize("key", ["postprocess", "envelopes"])
def test_empty_local_list(config, key):
    config["accelerators"][0][key] = []
    assert len(build_plan(config)["accel"]) == 1


@pytest.mark.parametrize("spec", [{"backend": "missing"}, {"dps": 0}, {"dps": []},
                                   {"dps": True}, {"rounding": "rad"}])
def test_invalid_precision_produces_no_work(config, spec):
    config["precision"].update(spec)
    plan = build_plan(config)
    assert plan["errors"] and not plan["accel"] and not plan["post"]


def test_budget_and_stopping_identity(config):
    method = config["accelerators"][0]
    method["n_max"] = [40, 80]
    config["accelerators"].append(dict(method, stopping=[{"type": "max_iter", "params": {"n": 7}}]))
    tasks = build_plan(config)["accel"]
    assert len(tasks) == len({t["ids"]["accel_id"] for t in tasks}) == 4


def test_insufficient_budget(config, tmp_path):
    config["accelerators"] = [{"type": "wynn_epsilon_fixed", "params": {"order": 16}, "n_max": 32}]
    task = build_plan(config)["accel"][0]
    result = execute_accel(task, tmp_path)
    assert result["status"] == "failed"
    assert "need 33" in result["error"]
    assert not should_skip(task, tmp_path)


@pytest.mark.parametrize("kind,name,id_key", [("postprocess", "median", "post_id"),
                                              ("envelopes", "range_band", "env_id")])
def test_distinct_windows_and_restart(config, tmp_path, kind, name, id_key):
    config["accelerators"][0][kind] = [{"type": name, "params": {"window": [3, 7]}}]
    plan = build_plan(config)
    assert not plan["errors"] and len(plan["accel"]) == 1
    assert len(plan["post"]) == 2
    parent = plan["accel"][0]
    assert execute_accel(parent, tmp_path)["status"] == "ok"
    for t in plan["post"]:
        assert not should_skip_post(t, tmp_path)
        result = execute_post(t, tmp_path)
        assert result["status"] == "ok", result
        assert should_skip_post(t, tmp_path)
    assert {p.parent.name for p in tmp_path.rglob("summary.json")} == {
        t["ids"][id_key] for t in plan["post"]
    }
    assert all(should_skip_post(t, tmp_path) for t in plan["post"])
    next(tmp_path.rglob("summary.json")).write_text("{}")
    assert sum(should_skip_post(t, tmp_path) for t in plan["post"]) == 1


@pytest.mark.parametrize("fmt", ["parquet", "jsonl.gz", "jsonl"])
@pytest.mark.parametrize("damage", ["deleted", "corrupt", "stride", "version"])
def test_skip_requires_valid_data(config, tmp_path, monkeypatch, fmt, damage):
    monkeypatch.setattr(settings, "STORAGE_FORMAT", fmt)
    task = build_plan(config)["accel"][0]
    result = execute_accel(task, tmp_path)
    assert result["status"] == "ok", result
    assert should_skip(task, tmp_path)
    folder = Path(result["accel_dir"])
    trace = folder / ("iterations." + fmt)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["deps"]["mpfr"] == g.mpfr_version()
    if damage == "deleted":
        trace.unlink()
    elif damage == "corrupt":
        content = trace.read_bytes()
        trace.write_bytes(content[:-1] + bytes([content[-1] ^ 1]))
    elif damage == "stride":
        monkeypatch.setattr(settings, "STORAGE_ITER_STRIDE", 2)
    else:
        manifest["code_version"] = "previous"
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        assert should_skip(task, tmp_path, check_code_version=False)
    assert not should_skip(task, tmp_path)


@pytest.mark.parametrize("save,load,stem", [(save_values, load_values, "values"),
                                             (save_iterations, load_iterations, "iterations")])
def test_change_format(tmp_path, save, load, stem):
    path = tmp_path / stem
    for i, fmt in enumerate(["parquet", "jsonl.gz", "jsonl", "parquet"]):
        save(path, [dict(k=i, estimate=str(i), value=str(i), n_used=1)], fmt)
        assert load(path)[0]["k"] == i


@pytest.mark.parametrize("case", ["I_plateau_02", "I_plateau_03"])
@pytest.mark.parametrize("code", ["S8", "S16"])
def test_sidi_singular_diagnostic(config, tmp_path, case, code, monkeypatch):
    """Повторение строк матрицы должно приводить к диагностике с местом сбоя."""
    path = Path(__file__).parents[1] / "tools/muller_mpfr.json"
    algos = json.loads(path.read_text(encoding="utf-8"))["algorithms"]
    spec = next(a for a in algos if a["code"] == code)
    config["accelerators"] = [dict(type=spec["method"], params=spec["params"], n_max=100)]
    config["series"] = [dict(type="benchmark70", params=dict(case_id=case))]
    # Перехватить фактическую матрицу перед вызовом штатного решателя.
    from importlib import import_module

    module = import_module("arbacc.accelerators." + spec["method"])
    name = "model_estimate" if code == "S8" else "_solve"
    original = getattr(module, name)
    rows = []

    def observe(matrix, *args):
        rows.extend(row[:] for row in matrix)
        return original(matrix, *args)

    monkeypatch.setattr(module, name, observe)
    task = build_plan(config)["accel"][0]
    result = execute_accel(task, tmp_path)
    assert result["status"] == "failed" and result["n_used"] == spec["first"]
    # R=5 и 13 для шага 4, R=2 и 3 для шага 1.
    assert rows[1] == rows[3 if code == "S8" else 2] == [1] + [0] * spec["params"]["order"]
    assert "pivot" in result["error"] and "iteration=0" in result["error"]
    assert "arbacc.accelerators." in result["error"]
    assert not should_skip(task, tmp_path)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "invalid"])
def test_bad_budget(config, value):
    config["accelerators"][0]["n_max"] = value
    plan = build_plan(config)
    assert plan["errors"] and not plan["accel"]


def test_cli_rejects_empty_plan(config, tmp_path, monkeypatch):
    from arbacc.cli import main

    config["precision"]["dps"] = 0
    file = tmp_path / "bad.json"
    file.write_text(json.dumps(config), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["arbacc", "run", str(file), "--output", str(tmp_path)])
    assert main() != 0


def test_parallel_filters(config, tmp_path):
    from arbacc.runner.execute_batch import execute_batch

    config["postprocess"] = [{"type": "median", "params": {"window": [3, 5, 7]}}]
    config["precision"]["rounding"] = ["ceiling", "floor"]
    plan = build_plan(config)
    first = execute_batch(plan, tmp_path, workers=2)
    assert first["accel_ok"] == 2 and first["post_ok"] == 6
    again = execute_batch(plan, tmp_path, workers=2, skip_existing=True)
    assert again["skipped"] == 8
    next(tmp_path.rglob("values.parquet")).unlink()
    retry = execute_batch(plan, tmp_path, workers=2, skip_existing=True)
    assert retry["skipped"] == 7 and retry["post_ok"] == 1
