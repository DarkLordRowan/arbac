import json
import pytest
from arbacc.core import get
from arbacc.runner.plan import build_plan
from arbacc.runner.execute import execute_accel
from pathlib import Path


@pytest.mark.parametrize("name", ["range_band", "quantile_band", "hilbert", "emd"])
def test_drift_gap_and_budget(name):
    band = get("envelopes", name)({"window": 5, "min_history": 1, "confirm": 3})
    for m in range(1, 31):
        band.observe(float(m), m)
    assert band.stop is None
    band.observe(float("nan"), 31)
    for m in range(32, 40):
        band.observe(1.0, m)
    band.observe(1.0, 39)
    for m in range(40, 51):
        band.observe(1.0, m)
    assert band.stop is None
    band.observe(1.0, 51)
    assert band.stop_m == 51 and band.invalid == 2


@pytest.mark.parametrize("fixture", ["ctx", "ctx_arb"])
def test_subdouble_variation(fixture, request):
    ctx = request.getfixturevalue(fixture)
    band = get("envelopes", "range_band")({"window": 3, "atol": "1e-35", "rtol": "0"})
    for m in range(100):
        band.observe(ctx.number(1) + ctx.number("1e-24") * (m % 2), m + 1)
    assert band.stop is None


def test_hilbert_alignment():
    cls = get("envelopes", "hilbert")
    with pytest.raises(ValueError):
        cls({"window": 4})
    band = cls({"window": 5})
    for i in range(5):
        band.push(float(i))
    assert band.indices == [2]


def test_online_json(config_minimal, tmp_path, monkeypatch):
    import arbacc.settings as settings

    monkeypatch.setattr(settings, "STORAGE_FORMAT", "jsonl")
    config_minimal["envelopes"] = [
        dict(
            type="range_band",
            params=dict(
                window=3,
                min_history=6,
                confirm=1,
                atol="10",
                run_mode="during",
                used_as="stopping_criterion",
            ),
        )
    ]
    plan = build_plan(config_minimal)
    assert not plan["errors"] and not plan["post"]
    row = execute_accel(plan["accel"][0], tmp_path)
    assert row["stopped_by"] == "envelope:range_band", row
    stored = json.loads((Path(row["accel_dir"]) / "result.json").read_text())
    meta = stored["meta"]["envelope:range_band"]
    assert meta["suggested_stop_m"] == stored["n_used"] == 8


@pytest.mark.parametrize("fixture", ["ctx", "ctx_arb"])
def test_trailing_alignment(fixture, request):
    ctx = request.getfixturevalue(fixture)
    vals = [ctx.number(x) for x in [0, 9, 0, 3]]
    for name, expected in [("trailing_mean", [3, 4]), ("trailing_median", [0, 3])]:
        result = get("postprocess", name)({"window": 3}).apply(vals, ctx)
        assert result.values == expected and result.meta["first_input_index"] == 2
