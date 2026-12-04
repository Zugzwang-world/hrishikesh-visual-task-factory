"""The validation matrix (scripts/proof/matrix.py): nop scores 0, oracle scores 1, the run folder
is never written, and a broken answer key makes the oracle row fail."""

import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "spec" / "examples" / "run_example"


def _load_matrix():
    spec = importlib.util.spec_from_file_location("proof_matrix", REPO / "scripts/proof/matrix.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


matrix = _load_matrix()


def _tree_digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(p.relative_to(root).as_posix().encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


@pytest.fixture
def run_dir(tmp_path: Path) -> Path:
    dst = tmp_path / "run"
    shutil.copytree(FIXTURE, dst)
    return dst


def test_nop_zero_oracle_one_and_read_only(run_dir: Path, tmp_path: Path) -> None:
    before = _tree_digest(run_dir)
    out = tmp_path / "report"
    code = matrix.main([f"example={run_dir}", "--json", str(out / "m.json"),
                        "--markdown", str(out / "m.md")])  # fmt: skip
    assert code == 0
    assert _tree_digest(run_dir) == before
    m = json.loads((out / "m.json").read_text())
    s = m["sets"]["example"]
    assert s["nop"]["correct"] == 0 and s["nop"]["score"] == 0
    assert s["oracle"]["correct"] == s["tasks"] == 3 and s["oracle"]["score"] == 1
    assert s["blind"] == {"recorded": False, "note": "not recorded"}
    assert all(f["nop"]["score"] == 0 and f["oracle"]["score"] == 1
               for f in s["families"].values())  # fmt: skip
    assert "| example |" in (out / "m.md").read_text()


def test_refuses_to_write_inside_a_run(run_dir: Path) -> None:
    with pytest.raises(SystemExit):
        matrix.main([str(run_dir), "--json", str(run_dir / "matrix.json")])
    assert not (run_dir / "matrix.json").exists()


def test_broken_answer_key_fails_the_oracle_row(run_dir: Path) -> None:
    """The oracle reads task.json's answer; a key the scorer cannot read must not score."""
    row = json.loads((run_dir / "manifest.jsonl").read_text().splitlines()[0])
    path = run_dir / row["path"]
    task = json.loads(path.read_text())
    task["answer"] = "not a number" if task["answer_type"] in ("int", "number") else 12345
    path.write_text(json.dumps(task))
    assert matrix.main([f"example={run_dir}"]) == 1
    s = matrix.build_matrix([f"example={run_dir}"])["sets"]["example"]
    assert not s["pass"] and s["oracle"]["correct"] == s["tasks"] - 1
