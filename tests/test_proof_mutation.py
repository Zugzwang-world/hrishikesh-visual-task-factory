"""The mutation suite's own machinery (scripts/proof/mutation.py): the answer layer on the fixture
run, every hand-written fault still matches today's source exactly once, and a patched module is
loaded in place of the real one without touching the repository."""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PROOF = REPO / "scripts" / "proof"
FIXTURE = REPO / "spec" / "examples" / "run_example"


def _load(name: str):
    sys.path.insert(0, str(PROOF))
    spec = importlib.util.spec_from_file_location(f"proof_{name}", PROOF / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mutation = _load("mutation")
faults = _load("faults")


@pytest.fixture
def run(tmp_path: Path) -> Path:
    dst = tmp_path / "run"
    shutil.copytree(FIXTURE, dst)
    return dst


def test_answer_layer_on_the_fixture(run: Path, tmp_path: Path) -> None:
    out = tmp_path / "m.json"
    code = mutation.main(["--run", str(run), "--layers", "answers", "--work",
                          str(tmp_path / "work"), "--json", str(out)])  # fmt: skip
    report = json.loads(out.read_text())
    a = report["layers"]["answers"]
    assert code == 0 and report["pass"]
    assert a["tasks"] == 3 and a["made"] == a["caught"] > 30
    assert a["must_score_wrong"]["made"] > 0 and a["must_score_right"]["made"] > 0


def test_report_reads_right_on_a_small_run(run: Path, tmp_path: Path) -> None:
    """A run with no stored model replies (a fresh quickstart, Docker's check) gets a report that
    says so, not one full of zero counts."""
    md = tmp_path / "m.md"
    assert mutation.main(["--run", str(run), "--layers", "answers", "--work",
                          str(tmp_path / "work"), "--markdown", str(md)]) == 0  # fmt: skip
    text = md.read_text()
    assert "no unexpected survivor" in text
    assert "holds no stored model replies" in text and "0 result files" not in text


def test_refuses_to_write_inside_the_run(run: Path) -> None:
    with pytest.raises(SystemExit):
        mutation.main(["--run", str(run), "--layers", "answers", "--work", str(run / "m")])


@pytest.mark.parametrize("fault", faults.FAULTS + faults.AUDIT_FAULTS, ids=lambda f: f["id"])
def test_every_fault_matches_todays_source_once(fault: dict) -> None:
    origin = importlib.util.find_spec(fault["module"]).origin
    assert Path(origin).read_text(encoding="utf-8").count(fault["old"]) == 1


def test_every_family_has_at_least_three_faults() -> None:
    from vtf.core.program import FAMILIES

    counts = {f: sum(x["family"] == f for x in faults.FAULTS) for f in FAMILIES}
    assert min(counts.values()) >= 3, counts


def test_a_patched_module_loads_in_a_subprocess_only(tmp_path: Path) -> None:
    """The worker swaps one module for its patched copy; the repository's file is untouched and
    __file__ still points into the repository (so paths computed from it hold)."""
    from vtf.programs import PROGRAMS_VERSION

    origin = Path(importlib.util.find_spec("vtf.programs.library").origin)
    before = origin.read_bytes()
    patched = tmp_path / "library.py"
    old = f'PROGRAMS_VERSION = "{PROGRAMS_VERSION}"'
    patched.write_text(origin.read_text().replace(old, 'PROGRAMS_VERSION = "patched"'))
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"module": "vtf.programs.library", "patched_file": str(patched)}))
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "from vtf.programs import PROGRAMS_VERSION, library\n"
        "def test_patched():\n"
        f"    assert PROGRAMS_VERSION == 'patched'\n"
        f"    assert library.__file__ == {str(origin)!r}\n"
    )
    p = subprocess.run([sys.executable, str(PROOF / "mutation.py"), "--worker", "pytest",
                        str(spec), "-q", "-p", "no:cacheprovider", str(probe)],
                       cwd=REPO, capture_output=True, text=True, timeout=300)  # fmt: skip
    assert p.returncode == 0, p.stdout + p.stderr
    assert origin.read_bytes() == before
    assert PROGRAMS_VERSION != "patched"
