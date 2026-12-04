"""A task's identity can be checked from its own files (the check the mutation suite applies
outside the gates, docs/reports/mutation.md): the task ID is a content hash of the scene hash,
camera, template, question, program, answer and versions; the scene hash is the settled scene
file's; the seed is the scene's. Editing any of them is detectable without a render.

The gates never read task.json (validate builds tasks from the scene file), so a seed, version or
ID edited in task.json survives them; these tests pin the invariant that catches it instead.
"""

from pathlib import Path

import pytest

from vtf.core.hashing import sha256_json
from vtf.core.io import read_manifest, read_scene
from vtf.core.program import CompiledQuestion, ProgramRef
from vtf.package.writer import build_task, make_task_id, task_versions
from vtf.programs import PROGRAMS_VERSION, run_program

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "spec" / "examples" / "run_example"


def identity_problems(task, settled) -> list[str]:
    q = CompiledQuestion(family=task.family, template_id=task.template_id, question=task.question,
                         camera_id=task.camera_id, program=task.program)  # fmt: skip
    out = []
    if make_task_id(task.scene_hash, q, task.answer, task.versions) != task.task_id:
        out.append("task_id")
    if sha256_json(settled) != task.scene_hash:
        out.append("scene_hash")
    if settled.meta.seed != task.seed:
        out.append("seed")
    return out


FAMILY, TEMPLATE, QUESTION = "count_attribute", "count_color.p1", "How many red objects?"


@pytest.fixture
def built():
    """A task built the way `vtf validate` builds one (vtf.package.writer.build_task), on the
    fixture's settled scene. (The hand-made fixture tasks predate the question in the ID.)"""
    render = FIXTURE / "scenes" / "scene_0000" / "render"
    settled = read_scene(render / "scene.settled.json")
    manifest = read_manifest(render / "render_manifest.json")
    program = ProgramRef(name="count_color", params={"color": "red"})
    result = run_program(program.name, program.params, settled, "front")
    q = CompiledQuestion(family=FAMILY, template_id=TEMPLATE, question=QUESTION,
                         camera_id="front", program=program, result=result)  # fmt: skip
    versions = task_versions(settled, manifest, PROGRAMS_VERSION)
    task = build_task(q, settled, sha256_json(settled), {}, versions, {}, "front")
    return task, settled


def test_a_built_task_id_recomputes(built) -> None:
    task, settled = built
    assert identity_problems(task, settled) == []


@pytest.mark.parametrize(
    "edit, caught",
    [
        (lambda t: {"task_id": t.task_id[:-1] + ("0" if t.task_id[-1] != "0" else "1")}, "task_id"),
        (lambda t: {"versions": t.versions.model_copy(update={"programs": "9.9.9"})}, "task_id"),
        (lambda t: {"answer": "something else"}, "task_id"),
        (lambda t: {"question": t.question + " Really?"}, "task_id"),
        (lambda t: {"seed": t.seed + 1}, "seed"),
        (lambda t: {"scene_hash": "0" * 64}, "scene_hash"),
    ],
)
def test_an_edited_task_is_detected(built, edit, caught: str) -> None:
    task, settled = built
    assert caught in identity_problems(task.model_copy(update=edit(task)), settled)
