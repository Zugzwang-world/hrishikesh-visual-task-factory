"""vtf hunt: the same recipe, seed and code give the same folder (no Blender)."""

from pathlib import Path

import pytest

from vtf.core.io import read_model
from vtf.core.layout import RunLayout
from vtf.core.scene import RunInfo
from vtf.hunt import hunt
from vtf.scene.generate import regenerate_scene_json
from vtf.validate.pipeline import camera_pins

REPO = Path(__file__).resolve().parents[1]
RECIPE = Path("recipes/first_scene.yaml")  # primitives only: no asset cache needed


def _files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file()}  # fmt: skip


def test_hunt_is_deterministic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(REPO)
    args = {"recipe": RECIPE, "seed": 3, "candidates": 6, "keep": 3, "fetch": False,
            "echo": lambda _: None}  # fmt: skip
    a = hunt(**args, out=tmp_path / "a", workers=1)
    hunt(**args, out=tmp_path / "b", workers=2)  # parallel screen, same folder
    fa = _files(tmp_path / "a")
    assert fa == _files(tmp_path / "b")
    assert a["candidates"] == 6 and 0 < a["kept"] <= 3 and a["traps_pinned"] > 0
    assert {"run.json", "pinned_questions.json", "hunt_screen.jsonl",
            "hunt_summary.json"} <= set(fa)  # fmt: skip

    # G7: every kept scene re-samples byte for byte from run.json
    lay = RunLayout(tmp_path / "a")
    info = read_model(lay.run_file, RunInfo)
    assert info.hunt is not None and info.hunt["candidates"] == 6
    for sid in info.scenes:
        assert regenerate_scene_json(info, sid) == lay.scene_file(sid).read_bytes()

    # a deadline already past screens nothing, and nothing is written
    with pytest.raises(SystemExit):
        hunt(**args, out=tmp_path / "c", workers=1, stop_at="2000-01-01 00:00")
    assert not (tmp_path / "c").exists()


def test_camera_pins() -> None:
    pins = [{"program": "p", "params": {}}, {"camera": "front", "program": "q", "params": {}}]
    assert camera_pins(pins, "front") == [{"program": "p", "params": {}},
                                          {"program": "q", "params": {}}]  # fmt: skip
    assert camera_pins(pins, "overhead") == [{"program": "p", "params": {}}]
