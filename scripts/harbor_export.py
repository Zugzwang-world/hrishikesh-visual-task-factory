# ruff: noqa: E501
"""Package a dozen frozen v1 tasks, one per question family, as Harbor task folders.

    uv run python scripts/harbor_export.py                    # reads out/v1, writes harbor/tasks/
    uv run python scripts/harbor_export.py --src <run> --out <dir> --seed 1
    uv run python scripts/harbor_export.py --check            # re-export to a temp dir, compare

Harbor (https://pypi.org/project/harbor/, pinned 0.25.*) is the harness Track 1 runs. Its task
format (task.toml schema 1.4, checked against harbor 0.25.0's own `harbor task init` and the docs
at https://docs.harborframework.com/tasks/overview) is one folder per task:

    <task>/task.toml            schema_version, artifacts, [task] name, [metadata], [verifier] ...
    <task>/instruction.md       what the agent reads: the question, where the image is, the format
    <task>/environment/         Dockerfile + image.png (the agent's container; WORKDIR /app)
    <task>/solution/solve.sh    the oracle: writes the true answer (task.json "answer")
    <task>/tests/               the verifier's own container (environment_mode "separate"):
                                Dockerfile, test.sh, check.py, expected.json, the vendored scorer

The agent writes /app/answer.json; task.toml lists it under `artifacts`, so Harbor copies it into
the verifier's container, where test.sh scores it and writes /logs/verifier/reward.txt. The answer
key never enters the agent's container.

The verifier is VTF's own scorer. tests/vtf/eval/scorer.py and tests/vtf/core/vocab.py are
byte-for-byte copies of packages/vtf/src/vtf/eval/scorer.py and packages/vtf/src/vtf/core/vocab.py
(both standard-library only). Two of their imports pull in heavy modules, so they get small
stand-ins and the test image needs nothing but Python: tests/vtf/core/program.py holds the two
type aliases the scorer imports, copied line for line, and tests/vtf/core/assets.py serves vocab's
noun table (category, plural) from asset_nouns.json, a snapshot of the repo's own table. Before it
finishes, the packer runs every packaged checker outside Docker: the oracle's answer must score 1,
no answer 0, and a battery of right, wrong and malformed replies must score exactly as the repo's
scorer scores them.

Selection, seeded: from out/v1/manifest.jsonl, drop every task the founder's blind audit
questioned (docs/reports/v1/audit/labels.json) and every task a rule in
docs/reports/v1/audit_robustness.json flags; then, per family, keep the task with the smallest
sha256("vtf-harbor|seed=<seed>|<task_id>"). Never writes into the source run.
"""

from __future__ import annotations

import argparse
import filecmp
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/vtf/src"))

from vtf.core.task import ObjectRef  # noqa: E402
from vtf.core.vocab import _manifest_nouns  # noqa: E402
from vtf.eval.prompt import system_prompt  # noqa: E402
from vtf.eval.scorer import score_response  # noqa: E402

HARBOR_PIN = "harbor==0.25.*"
SCHEMA_VERSION = "1.4"
EXPORT_VERSION = "1.0.0"
ORG = "vtf"
IMAGE_LIMIT_BYTES = 20 * 1024 * 1024
ANSWER_PATH = "/app/answer.json"  # the agent writes it; Harbor carries it to the verifier
# python:3.12-slim, pinned to its multi-arch digest (Docker Hub, pushed 28 Nov 2026).
BASE_IMAGE = (
    "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
)

VENDORED = {  # path inside tests/ -> source in the repo (copied byte for byte)
    "vtf/eval/scorer.py": "packages/vtf/src/vtf/eval/scorer.py",
    "vtf/core/vocab.py": "packages/vtf/src/vtf/core/vocab.py",
}
PROGRAM_SOURCE = "packages/vtf/src/vtf/core/program.py"
PROGRAM_ALIASES = (
    'AnswerType = Literal["int", "object", "set", "bool", "number"]',
    "Answer = int | bool | float | str | list[str]",
)

CAMERA_WORDS = {
    "overhead": "overhead camera, looking straight down at the table",
    "front": "front camera, looking across the table",
    "gripper": "gripper camera, mounted on the robot's gripper",
}


# --------------------------------------------------------------------------- selection


def flagged_task_ids(root: Path) -> set[str]:
    """Tasks the blind audit questioned, and every v1 task an audit-derived rule flags."""
    labels = json.loads((root / "docs/reports/v1/audit/labels.json").read_text())
    robust = json.loads((root / "docs/reports/v1/audit_robustness.json").read_text())
    out = set(labels["tasks"])
    for pattern in robust["patterns"].values():
        out.update(pattern["task_ids"])
        out.update(pattern["audit_tasks"])
    return out


def rank(task_id: str, seed: int) -> str:
    return hashlib.sha256(f"vtf-harbor|seed={seed}|{task_id}".encode()).hexdigest()


def select(src: Path, root: Path, seed: int) -> list[dict]:
    rows = [json.loads(line) for line in (src / "manifest.jsonl").read_text().splitlines() if line]
    flagged = flagged_task_ids(root)
    by_family: dict[str, list[dict]] = {}
    for row in rows:
        if row["task_id"] not in flagged:
            by_family.setdefault(row["family"], []).append(row)
    families = sorted({row["family"] for row in rows})
    missing = [f for f in families if f not in by_family]
    if missing:
        raise SystemExit(f"no unflagged task left for {missing}")
    return [min(by_family[f], key=lambda r: rank(r["task_id"], seed)) for f in families]


# --------------------------------------------------------------------------- task files


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path} is not a PNG")
    return struct.unpack(">II", head[16:24])


def toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def task_toml(task: dict, folder: str, png: Path) -> str:
    meta = {
        "vtf_task_id": task["task_id"],
        "vtf_family": task["family"],
        "vtf_answer_type": task["answer_type"],
        "vtf_camera": task["camera_id"],
        "vtf_scene_id": task["scene_id"],
        "vtf_task_version": task["task_version"],
        "vtf_programs_version": task["versions"]["programs"],
        "vtf_source": f"out/v1/tasks/{task['task_id']}/task.json",
        "vtf_image_sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
    }
    lines = [
        f'schema_version = "{SCHEMA_VERSION}"',
        f"artifacts = {json.dumps([ANSWER_PATH])}",
        "",
        "[task]",
        f"name = {toml_str(f'{ORG}/{folder}')}",
        f'version = "{EXPORT_VERSION}"',
        f"description = {toml_str(task['question'])}",
        f"keywords = {json.dumps(['vision', 'spatial-reasoning', 'robotics', task['family']])}",
        "",
        "[metadata]",
        *(f"{k} = {toml_str(v)}" for k, v in meta.items()),
        "",
        "[verifier]",
        "timeout_sec = 120.0",
        'environment_mode = "separate"',
        "",
        "[agent]",
        "timeout_sec = 600.0",
        "",
        "[environment]",
        "build_timeout_sec = 600.0",
        'os = "linux"',
        "",
    ]
    return "\n".join(lines)


def instruction_md(task: dict, png: Path) -> str:
    width, height = png_size(png)
    answer_line = system_prompt(task["answer_type"]).splitlines()[1]  # VTF's own format rule
    camera = CAMERA_WORDS.get(task["camera_id"], f"{task['camera_id']} camera")
    return (
        "# One spatial question about a robot workcell picture\n\n"
        f"The picture is the file `/app/image.png` in this environment ({width} x {height} "
        f"pixels, PNG). It shows a table of everyday objects seen through the robot's {camera}. "
        "Look carefully at the picture.\n\n"
        f"**Question:** {task['question']}\n\n"
        f"{answer_line}\n\n"
        'Write your answer to the file `/app/answer.json` as a JSON object of the form '
        '`{"answer": ...}` and nothing else. Only that file is read. A missing file, or one '
        "without an answer the checker can read, scores 0.\n"
    )


def dockerfile() -> str:
    return (
        "# The agent's environment: the task's picture at /app/image.png. The answer key and the\n"
        "# checker are never in this container (tests/ runs in its own, see tests/Dockerfile).\n"
        f"FROM {BASE_IMAGE}\n\n"
        "WORKDIR /app\n\n"
        "COPY image.png /app/image.png\n"
    )


def verifier_dockerfile() -> str:
    return (
        "# The verifier's own container (verifier.environment_mode = \"separate\"): Python and the\n"
        "# checker, which uses only the standard library. Harbor copies the agent's\n"
        f"# {ANSWER_PATH} (task.toml artifacts) here before it runs /tests/test.sh.\n"
        f"FROM {BASE_IMAGE}\n\n"
        "WORKDIR /app\n\n"
        "COPY . /tests/\n"
    )


def solve_sh(task: dict) -> str:
    answer = json.dumps({"answer": task["answer"]}, ensure_ascii=False)
    return (
        "#!/bin/bash\n"
        "# Reference solution: the answer VTF's question program computed from the scene file\n"
        f"# (out/v1/tasks/{task['task_id']}/task.json, \"answer\"). Nothing here looks at the image.\n"
        "set -euo pipefail\n"
        "cat > /app/answer.json <<'VTF_ANSWER'\n"
        f"{answer}\n"
        "VTF_ANSWER\n"
    )


TEST_SH = """#!/bin/bash
# Verifier: score /app/answer.json with VTF's own scorer (vendored under /tests/vtf) and write
# the reward. A 0 is written first, so a crash can never leave the trial without a reward.
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python3 /tests/check.py
"""

CHECK_PY = '''"""Score the agent's /app/answer.json with VTF's scorer and write /logs/verifier/reward.txt.

The scorer is vendored next to this file: vtf/eval/scorer.py and vtf/core/vocab.py are byte copies
of the repo's packages/vtf/src/vtf/eval/scorer.py and vtf/core/vocab.py (sha256 in expected.json).
expected.json holds the task's truth: answer, answer_type, tolerance and scene_objects, exactly as
in out/v1/tasks/<task_id>/task.json. Reward 1.0 when the scorer marks the answer correct, else 0.0.
"""

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from vtf.eval.scorer import score_response  # noqa: E402

ANSWER = Path(os.environ.get("VTF_ANSWER_PATH", "/app/answer.json"))
VERIFIER_DIR = Path(os.environ.get("VTF_VERIFIER_DIR", "/logs/verifier"))


@dataclass(frozen=True)
class ObjectRef:
    """One scene object as the scorer sees it (vtf.core.task.ObjectRef, without pydantic)."""

    id: str
    name: str
    category: str
    color_name: str | None = None
    size_word: str | None = None


def main() -> None:
    truth = json.loads((HERE / "expected.json").read_text())
    objects = [ObjectRef(**o) for o in truth["scene_objects"]] or None
    raw = ANSWER.read_text(errors="replace") if ANSWER.is_file() else ""
    score = score_response(
        truth["answer_type"], truth["answer"], raw, truth["tolerance"], objects
    )
    reward = 1.0 if score.correct else 0.0
    VERIFIER_DIR.mkdir(parents=True, exist_ok=True)
    (VERIFIER_DIR / "reward.txt").write_text(f"{reward}\\n")
    detail = {
        "task_id": truth["task_id"],
        "answer_file_found": ANSWER.is_file(),
        "raw": raw[:2000],
        "parse_ok": score.parse_ok,
        "parsed": score.parsed,
        "correct": score.correct,
        "reward": reward,
    }
    (VERIFIER_DIR / "score.json").write_text(json.dumps(detail, indent=1) + "\\n")
    print(json.dumps(detail))


if __name__ == "__main__":
    main()
'''

PROGRAM_STUB_HEAD = '''"""The two type aliases vtf.eval.scorer imports, copied from vtf/core/program.py.

The rest of that module defines pydantic models the scorer never uses, so it is left out and the
checker needs only the standard library.
"""

from typing import Literal

'''

ASSETS_STUB = '''"""Stand-in for vtf.core.assets: only load_asset_manifest(), the one name vtf.core.vocab imports.

vocab reads the asset manifest for its noun table (each category and its plural). asset_nouns.json
is that table, written by scripts/harbor_export.py from the repo's own vocab._manifest_nouns(), so
the vendored vocab sees exactly the nouns the repo's does. The real module needs numpy, trimesh,
yaml and pydantic.
"""

import json
from pathlib import Path
from types import SimpleNamespace


def load_asset_manifest(path=None):
    rows = json.loads(Path(__file__).with_name("asset_nouns.json").read_text())
    return SimpleNamespace(assets=[SimpleNamespace(category=c, plural=p) for c, p in rows])
'''


def write(path: Path, text: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if executable:
        path.chmod(0o755)


def vendored_files(root: Path) -> dict[str, str]:
    """tests/ path -> exact text. Refuses if the program aliases moved in the repo."""
    program = (root / PROGRAM_SOURCE).read_text().splitlines()
    for alias in PROGRAM_ALIASES:
        if alias not in program:
            raise SystemExit(f"{PROGRAM_SOURCE} no longer has: {alias}")
    files = {dst: (root / src).read_text() for dst, src in VENDORED.items()}
    files["vtf/core/program.py"] = PROGRAM_STUB_HEAD + "\n".join(PROGRAM_ALIASES) + "\n"
    files["vtf/core/assets.py"] = ASSETS_STUB
    files["vtf/core/asset_nouns.json"] = json.dumps([list(p) for p in _manifest_nouns()]) + "\n"
    files["vtf/__init__.py"] = '"""Vendored subset of the vtf package: the scorer only."""\n'
    files["vtf/core/__init__.py"] = ""
    files["vtf/eval/__init__.py"] = ""
    return files


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def export_task(task: dict, src_task_dir: Path, dst: Path, vendored: dict[str, str]) -> dict:
    png = src_task_dir / task["image"]
    folder = dst.name
    write(dst / "task.toml", task_toml(task, folder, png))
    write(dst / "instruction.md", instruction_md(task, png))
    write(dst / "environment/Dockerfile", dockerfile())
    shutil.copyfile(png, dst / "environment/image.png")
    write(dst / "solution/solve.sh", solve_sh(task), executable=True)
    write(dst / "tests/Dockerfile", verifier_dockerfile())
    write(dst / "tests/test.sh", TEST_SH, executable=True)
    write(dst / "tests/check.py", CHECK_PY)
    for rel, text in vendored.items():
        write(dst / "tests" / rel, text)
    expected = {
        "task_id": task["task_id"],
        "family": task["family"],
        "answer": task["answer"],
        "answer_type": task["answer_type"],
        "tolerance": task["tolerance"],
        "scene_objects": [
            {k: o.get(k) for k in ("id", "name", "category", "color_name", "size_word")}
            for o in task["scene_objects"]
        ],
        "vendored_sha256": {
            rel: sha256_text(vendored[rel]) for rel in sorted(VENDORED)
        },
    }
    write(dst / "tests/expected.json", json.dumps(expected, indent=1, ensure_ascii=False) + "\n")
    return {
        "folder": folder,
        "harbor_name": f"{ORG}/{folder}",
        "task_id": task["task_id"],
        "family": task["family"],
        "answer_type": task["answer_type"],
        "camera": task["camera_id"],
        "question": task["question"],
        "answer": task["answer"],
        "tolerance": task["tolerance"],
        "image_bytes": png.stat().st_size,
    }


# --------------------------------------------------------------------------- self-checks


def repo_score(task: dict, raw: str) -> tuple[bool, bool]:
    """(parse_ok, correct) from the repo's own scorer, called as the eval runner calls it."""
    objects = [ObjectRef(**o) for o in task["scene_objects"]] or None
    s = score_response(task["answer_type"], task["answer"], raw, task["tolerance"], objects)
    return s.parse_ok, s.correct


def battery(task: dict) -> list[str]:
    """Replies to score with both scorers: the truth said differently, wrong answers, junk."""
    truth, kind = task["answer"], task["answer_type"]
    names = [o["name"] for o in task["scene_objects"]]
    values: list[object] = [truth]
    if kind == "int":
        values += [truth + 1, max(truth - 1, 0), str(truth)]
    elif kind == "bool":
        values += [not truth, "yes" if truth else "no", "no" if truth else "yes"]
    elif kind == "number":
        tol = task["tolerance"] or 0.0
        values += [truth + 0.5 * tol, truth + 1.5 * tol, truth * 3 + 10, f"{truth} cm"]
    elif kind == "object":
        values += [str(truth).upper(), "table", *[n for n in names if n != truth]]
    elif kind == "set":
        others = [n for n in names if n not in truth]
        values += [list(reversed(truth)), truth[:-1], truth + others[:1], [], "none"]
    replies = [json.dumps({"answer": v}) for v in values]
    return [*replies, "", "not json", '{"answer": null}', '{"other": 1}', "{answer: 1}"]


def run_checker(task_dir: Path, answer: str | None) -> dict:
    """Run a packaged tests/check.py outside Docker, on a temp answer file; return score.json."""
    with tempfile.TemporaryDirectory() as tmp:
        ans, logs = Path(tmp) / "answer.json", Path(tmp) / "verifier"
        if answer is not None:
            ans.write_text(answer)
        env = {**os.environ, "VTF_ANSWER_PATH": str(ans), "VTF_VERIFIER_DIR": str(logs)}
        subprocess.run(
            [sys.executable, "-I", str(task_dir / "tests/check.py")],
            env=env, check=True, capture_output=True, cwd=tmp,
        )
        detail = json.loads((logs / "score.json").read_text())
        detail["reward_txt"] = float((logs / "reward.txt").read_text())
        return detail


def solve_answer(task_dir: Path) -> str:
    """The JSON line solve.sh writes (the text between its heredoc markers)."""
    lines = (task_dir / "solution/solve.sh").read_text().splitlines()
    start = lines.index("cat > /app/answer.json <<'VTF_ANSWER'") + 1
    return "\n".join(lines[start : lines.index("VTF_ANSWER")]) + "\n"


def self_check(out: Path, tasks: list[dict], vendored: dict[str, str], root: Path) -> int:
    """Outside Docker: the packaged checker gives the oracle 1 and no answer 0, and agrees with
    the repo's scorer on every reply of the battery. Returns how many replies were compared."""
    for rel, src in VENDORED.items():
        if vendored[rel] != (root / src).read_text():
            raise SystemExit(f"vendored {rel} differs from {src}")
    compared = 0
    for task in tasks:
        task_dir = out / f"{task['family']}-{task['task_id']}"
        oracle, missing = run_checker(task_dir, solve_answer(task_dir)), run_checker(task_dir, None)
        if (oracle["reward_txt"], missing["reward_txt"]) != (1.0, 0.0):
            raise SystemExit(f"{task_dir.name}: oracle {oracle} / no answer {missing}")
        for raw in battery(task):
            got = run_checker(task_dir, raw)
            if (got["parse_ok"], got["correct"]) != repo_score(task, raw):
                raise SystemExit(f"{task_dir.name}: checker and repo scorer disagree on {raw!r}")
            compared += 1
    return compared


# --------------------------------------------------------------------------- main


def export(src: Path, out: Path, seed: int, root: Path = ROOT) -> dict:
    src, out = src.resolve(), out.resolve()
    if out == src or src in out.parents:
        raise SystemExit("refusing to write inside the source run")
    rows = select(src, root, seed)
    tasks = [json.loads((src / row["path"]).read_text()) for row in rows]
    vendored = vendored_files(root)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    entries = [
        export_task(t, src / "tasks" / t["task_id"], out / f"{t['family']}-{t['task_id']}", vendored)
        for t in tasks
    ]
    total = sum(e["image_bytes"] for e in entries)
    if total > IMAGE_LIMIT_BYTES:
        raise SystemExit(f"images total {total} bytes, over {IMAGE_LIMIT_BYTES}")
    compared = self_check(out, tasks, vendored, root)
    return {
        "what": "Frozen v1 tasks packaged as Harbor task folders (scripts/harbor_export.py)",
        "harbor": HARBOR_PIN,
        "task_schema_version": SCHEMA_VERSION,
        "selection": (
            "one task per family from out/v1/manifest.jsonl, leaving out every task in "
            "docs/reports/v1/audit/labels.json and every task_id/audit_task in "
            "docs/reports/v1/audit_robustness.json patterns; per family the smallest "
            f"sha256('vtf-harbor|seed={seed}|<task_id>')"
        ),
        "seed": seed,
        "flagged_left_out": len(flagged_task_ids(root)),
        "vendored_sha256": {src: sha256_text(vendored[dst]) for dst, src in VENDORED.items()},
        "local_parity": {
            "replies_compared": compared,
            "what": (
                "outside Docker, each packaged tests/check.py scored the oracle 1 and a missing "
                "answer 0, and matched the repo's scorer (parse_ok, correct) on every reply of a "
                "battery: the truth said differently, wrong answers, malformed replies"
            ),
        },
        "images_total_bytes": total,
        "tasks": entries,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, default=ROOT / "out/v1", help="frozen run (read only)")
    ap.add_argument("--out", type=Path, default=ROOT / "harbor/tasks")
    ap.add_argument("--index", type=Path, default=ROOT / "harbor/index.json")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--check", action="store_true", help="re-export to a temp dir and compare")
    args = ap.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            index = export(args.src, Path(tmp) / "tasks", args.seed)
            diff = filecmp.dircmp(Path(tmp) / "tasks", args.out)
            bad = _diff_files(diff)
            stored = json.loads(args.index.read_text())
            if bad or stored != index:
                raise SystemExit(f"harbor/tasks is stale: {bad or 'index.json differs'}")
        print(f"harbor/tasks matches a fresh export ({len(index['tasks'])} tasks)")
        return
    index = export(args.src, args.out, args.seed)
    args.index.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    for e in index["tasks"]:
        print(f"{e['family']:<20} {e['task_id']}  {e['answer_type']:<7} {e['image_bytes']:>8} B")
    print(f"{len(index['tasks'])} tasks, images {index['images_total_bytes']} B -> {args.out}")


def _diff_files(d: filecmp.dircmp) -> list[str]:
    bad = [*d.left_only, *d.right_only, *d.diff_files, *d.funny_files]
    # dircmp compares shallowly (size and mtime); compare the common files' bytes too.
    for name in d.same_files:
        if Path(d.left, name).read_bytes() != Path(d.right, name).read_bytes():
            bad.append(name)
    for sub in d.subdirs.values():
        bad.extend(_diff_files(sub))
    return bad


if __name__ == "__main__":
    main()
