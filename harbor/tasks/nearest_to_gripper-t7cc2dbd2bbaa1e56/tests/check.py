"""Score the agent's /app/answer.json with VTF's scorer and write /logs/verifier/reward.txt.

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
    (VERIFIER_DIR / "reward.txt").write_text(f"{reward}\n")
    detail = {
        "task_id": truth["task_id"],
        "answer_file_found": ANSWER.is_file(),
        "raw": raw[:2000],
        "parse_ok": score.parse_ok,
        "parsed": score.parsed,
        "correct": score.correct,
        "reward": reward,
    }
    (VERIFIER_DIR / "score.json").write_text(json.dumps(detail, indent=1) + "\n")
    print(json.dumps(detail))


if __name__ == "__main__":
    main()
