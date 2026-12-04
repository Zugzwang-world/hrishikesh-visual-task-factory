"""Markdown for the mutation report (scripts/proof/mutation.py writes the JSON beside it)."""

from typing import Any


def _pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "n/a"


def _n(x: int) -> str:
    return f"{x:,}"


def _real_faults(r: dict[str, Any]) -> list[str]:
    """The faults found in shipped code, each with what it touches, measured from stored files.
    Nothing frozen was changed; each is pinned by a strict-xfail test."""
    L = r["layers"]
    out: list[str] = []
    m = (L.get("answers") or {}).get("findings_measured")
    pf = (r.get("program_findings") or {}).get("support_refusal_crashes")
    if not (m or pf):
        return out
    out += ["## Real faults found in shipped code", "",
            "Mutation testing found three faults in shipped code. None changes a shipped answer. "
            "Nothing frozen was changed; each is pinned by a test in "
            "`tests/test_proof_findings.py` marked `xfail(strict=True)`: it states the right "
            "behaviour, fails today, and fails loudly the day the fault is fixed.", ""]
    if m:
        c = m["colourless_object"]
        a = L["answers"]
        here = any(x.get("explained_by") == "scorer.colourless_object"
                   for k in a["survivor_kinds"].values() for x in k["examples"])
        text = ("1. **The scorer accepts a colour it cannot check.** An object with no colour "
                "word in the scene file cannot be ruled out by a colour, and nouns the "
                "vocabulary does not know are dropped. So a reply like 'blue cup' resolves to "
                "the only visible object without a colour word."
                + (" Layer 1 found it in this run on a flat-picture answer." if here else ""))
        if c["result_files"]:
            marks = sum(c["right_object_or_set_marks"].values())
            eg = "; ".join(f"{e['source'].split('/')[-1]} said '{e['reply']}' for the "
                           f"{e['truth']}" for e in c["unchecked_examples"][:2])
            text += (
                f" In this run's stored model replies ({len(c['result_files'])} result files, "
                f"{_n(marks)} right marks on object and set questions), "
                f"{c['colour_matches_replies'] + c['colour_unchecked_replies']} were marked "
                "right on a colour word with no noun the vocabulary knows. In "
                f"{c['colour_matches_replies']} of them ({c['colour_matches_tasks']} tasks) the "
                "colour matched the object, such as 'white ring' for a white tape. The other "
                f"{c['colour_unchecked_replies']}, on {c['colour_unchecked_tasks']} tasks, "
                "rested on a colour the scorer could not check"
                + (f" (e.g. {eg})" if eg else "")
                + f". At most {c['colour_unchecked_replies']} marks across the stored runs.")
        else:
            text += (" This run holds no stored model replies to measure it on; the report on "
                     "frozen v1 (docs/reports/mutation.md) does.")
        out.append(text)
        e = m["no_visible_objects"]
        text = ("2. **With no object in view, a set answer of 'none' cannot be read.** A task "
                "whose picture shows no object has an empty `scene_objects`, and the scorer "
                "then falls back to the v0.1 rule for sets. Under that rule 'none' and "
                "'nothing' score wrong and an empty string scores right. Only the list [] is "
                "read as intended.")
        if e["object_or_set_tasks"]:
            text += (f" In this run it touches {e['object_or_set_tasks']} task(s) "
                     f"(`{', '.join(e['task_ids'])}`, {', '.join(e['families'])}). Of the "
                     f"{e['stored_replies']} stored replies on them, {e['stored_marked_right']} "
                     "were marked right"
                     + ("; no stored mark is wrong because of it." if e["stored_replies"]
                        else "."))
        else:
            text += " No task in this run shows an empty view, so it touches none here."
        out.append(text)
    if pf:
        found = pf["found_by"]
        out.append(
            "3. **The support program's refusal crashes.** When an object rests on nothing "
            "clear, `support` should refuse with `ProgramReject('unclear_support')`. It passes "
            f"`reason=` twice and raises `{pf['probe'].get('error', pf['probe'])}` instead"
            + (f". Layer 2 hit it {len(found)} time(s): moving an object in a copy's scene file "
               "left another one floating" if found else " (shown by a probe on a small scene)")
            + ". In a real run it would stop `vtf validate` with a crash instead of logging a "
            f"rejection. It touches no shipped answer: {pf['why_none']}")
    out.append("")
    return out


def _g3_note(g: dict) -> str:
    ex = [e for e in g["baseline"]["excluded_tasks"] if "G3" in e["failed"]]
    if not ex:
        return ""
    old = sum(bool(e.get("g3_passes_without_frame_share")) for e in ex)
    return (f" Today's G3 rejects what it let through: in layer 2's sample, {len(ex)} unmutated "
            f"tasks of this run fail today's G3, and {old} of them pass G3 when it is run the "
            "old way "
            "(visibility inside the frame only).")


def _audit_measured() -> dict[str, int]:
    """v1 tasks each audit fault touched, from docs/reports/v1/audit_robustness.json."""
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "docs/reports/v1/audit_robustness.json"
    if not path.is_file():
        return {}
    pats = json.loads(path.read_text()).get("patterns", {})
    keys = {"audit.free_space_between": "blocker_leaves_room", "audit.g3_frame_cut": "frame_cut"}
    return {k: pats[v]["v1_tasks"] for k, v in keys.items() if v in pats}


def _same(f: dict) -> int:
    return f["recompute_tasks"] - f["recompute_disagree"] - f["recompute_rejects"]


def format_markdown(r: dict[str, Any]) -> str:
    L = r["layers"]
    t = r["total"]
    out = [
        "# Mutation testing",
        "",
        "Mutation testing proves that the checks notice deliberately broken work. We broke "
        "three things on purpose, one at a time, on copies (never the frozen data): the "
        "answers a model gives, the tasks themselves, and the programs that compute the "
        "answers. A broken copy that no check notices is a survivor; every survivor is named "
        "below with what it means. Regenerate with:",
        "",
        "```",
        r["command"],
        "```",
        "",
        f"**Result: {_n(t['caught'])} of {_n(t['made'])} mutants caught "
        f"({_pct(t['caught'], t['made'])}); {len(r['findings'])} finding(s), stated below; "
        f"{'no unexpected survivor' if r['pass'] else 'UNEXPECTED: ' + ', '.join(r['failures'])}"
        ".** Run on `" + r["run"] + "`, seed " + str(r["seed"]) + ", no Blender, no model, "
        "no network.",
        "",
        "| Layer | What was broken | Made | Caught | Survived | Caught by |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    if "answers" in L:
        a = L["answers"]
        out.append(f"| 1. Answers | wrong, malformed and rephrased replies, every task | "
                   f"{_n(a['made'])} | {_n(a['caught'])} | {_n(a['survivors'])} | the scorer |")
    if "gates" in L:
        g = L["gates"]
        out.append(f"| 2. Tasks | one thing broken per copy, {g['baseline']['passed']} sampled "
                   f"tasks | {_n(g['made'])} | {_n(g['caught'])} | {_n(g['survivors'])} | "
                   f"the gates ({_n(g['caught_by_gates'])}); outside them "
                   f"({_n(g['caught_only_outside_gates'])}) |")
    if "programs" in L:
        p = L["programs"]
        out.append(f"| 3. Programs | {p['made']} hand-written faults, 12 families | {p['made']} "
                   f"| {p['caught']} | {p['survivors']} | tests ({p['caught_by_tests']}); "
                   f"second computation ({p['caught_by_second_computation']}) |")
    out += [""]
    out += _real_faults(r)
    if r["findings"]:
        out += ["## Survivors and findings", ""]
        for f in r["findings"]:
            extra = f" ({f['n']} of {f['of']})" if "of" in f else (f" ({f['n']})" if f["n"] > 1
                                                                  else "")
            out.append(f"- **{f['layer']}: `{f['name']}`**{extra}. {f['meaning']}")
        out.append("")

    if "answers" in L:
        a = L["answers"]
        out += [
            "## Layer 1: broken answers, against the scorer",
            "",
            f"For each of the {_n(a['tasks'])} tasks, replies made by rule for its answer type "
            "are scored by the real scorer, exactly as `vtf eval` scores a model. Wrong and "
            "malformed replies must score wrong "
            f"({_n(a['must_score_wrong']['caught'])} of {_n(a['must_score_wrong']['made'])} "
            "did); the right answer said differently, within what the scorer documents, must "
            f"score right ({_n(a['must_score_right']['caught'])} of "
            f"{_n(a['must_score_right']['made'])} did).",
            "",
            "| Mutant | Must score | Made | As it must |",
            "| --- | --- | ---: | ---: |",
        ]
        for k, v in a["by_kind"].items():
            must = "right" if k.startswith("right.") else "wrong"
            out.append(f"| `{k}` | {must} | {_n(v['made'])} | {_n(v.get('caught', 0))} |")
        out.append("")

    if "gates" in L:
        g = L["gates"]
        b = g["baseline"]
        out += [
            "## Layer 2: broken tasks, against the gates",
            "",
            f"A seeded sample of {g['sample']['tasks']} tasks ({g['sample']['per_family']} per "
            f"family, stratified by camera) from {g['sample']['scenes']} validated scenes. Each "
            "scene is copied under `out/mutation/gates/`; each mutant changes one file of the "
            "copy, and the checks of `vtf validate` are re-run on it with no new render: the "
            "settle and camera checks, the program, then G1, G2, G3, G4 and G7. Beside them, "
            "three checks outside the gates: the hashes G7 recorded (as `vtf verify` compares "
            "them, here against the files instead of a re-render), the task ID recomputed as a "
            "content hash with the scene hash and seed checked against the scene file, and "
            "FROZEN.json's manifest hash when the run has one.",
            "",
            f"Unmutated copies first: {b['passed']} of {g['sample']['tasks']} pass every check "
            "on today's code and only those are mutated.",
        ]
        if b["excluded"]:
            reasons = b["excluded_reasons"]
            why = []
            if any(k.startswith("G3") for k in reasons):
                why.append("today's G3 counts the part of an object outside the frame (the "
                           "audit's G3 fault, fixed in validate 0.3.0)")
            if any(not k.startswith("G3") for k in reasons):
                why.append("today's programs differ from the ones that made these tasks (for "
                           "free space: room beside a blocker, programs 0.4.0)")
            out.append(f" The other {b['excluded']} do not: "
                       + ", ".join(f"`{k}` x{v}" for k, v in reasons.items())
                       + ". These are not mutants: the tasks were made by older code, and "
                       + "; ".join(why) + ".")
        out += [
            "",
            "| Mutant | Must fail | Made | Caught | By the gates | By the expected gate | "
            "Caught by |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
        for k, v in g["by_kind"].items():
            by = ", ".join(f"{c} {n}" for c, n in v["caught_by"].items())
            out.append(f"| `{k}` | {' or '.join(v['expected'])} | {v['made']} | {v['caught']} | "
                       f"{v['caught_by_gates']} | {v['caught_as_expected']} | {by} |")
        bk = g["by_kind"]
        notes = ["", "Reading the table:"]
        if "near_tie_scene" in bk:
            s = bk["near_tie_scene"]
            notes.append(
                f"- A near tie made in the scene file ({s['made']} mutants: the runner-up moved "
                "inside the margin, or two objects moved closer than 8 cm) is refused by the "
                f"program itself in {s['caught_by'].get('program', 0)} cases, before G4 sees it: "
                "every program carries its own near-tie rule. G4 is the backstop, and the margin "
                "mutants test it on its own: a program that reports a margin inside the "
                "threshold is stopped by G4 in "
                + ", ".join(f"{bk[k]['caught_as_expected']} of {bk[k]['made']}"
                            for k in ("near_tie_metric_margin", "near_tie_pixel_margin")
                            if k in bk) + " cases.")
        if "image_swap_beauty" in bk:
            s = bk["image_swap_beauty"]
            notes.append(
                f"- A swapped colour picture passes every gate ({s['survived_gates']} of "
                f"{s['made']}): the gates read the scene file and the data passes, never the "
                "picture. `vtf verify` is the check for the picture. It re-renders and needs an "
                f"SSIM of at least {s['verify_ssim_min_required']}; the swapped pictures score "
                f"at most {s['verify_ssim_max']} against the stored ones. Swap the whole render "
                "(picture, object index and depth) and G2 catches every case.")
        if any(k.startswith("task_") for k in bk):
            notes.append(
                "- The seed, versions and task ID inside task.json are read by no gate: "
                "`vtf validate` builds tasks from the scene file, and editing the scene file's "
                "seed or version, the run's seed or the recipe is caught by G7 every time. The "
                "edits to task.json are caught by recomputing the task ID as a content hash "
                "and checking the scene hash and seed against the scene file (this suite's "
                "identity check, pinned by `tests/test_proof_identity.py`).")
        if g.get("program_crashes"):
            notes.append(f"- {len(g['program_crashes'])} mutant(s) made a program crash rather "
                         "than refuse (see 'Real faults found' above).")
        out += notes
        ic = g.get("identity_census")
        if ic:
            out += ["", f"Identity on the whole run: {_n(ic['tasks'])} tasks; "
                    f"{_n(ic['id_recomputes'])} task IDs recompute as content hashes, "
                    f"{_n(ic.get('scene_hash_matches', 0))} scene hashes and "
                    f"{_n(ic.get('seed_matches', 0))} seeds match their settled scene files."]
        g8 = g.get("g8")
        if g8:
            have = any(k in g8 for k in ("digital", "real_photo_planned", "real_photo_as_placed"))
            out += ["", "**G8 (physical twin)** needs photos, so it is not re-run here; "
                    + ("its negative controls are on file:" if have else
                       "its records are not in this run's out/ folder (they live in the main "
                       "checkout: docs/twins/g8_digital_check.md, docs/twins/real_h1.md).")]
            if "digital" in g8:
                d = g8["digital"]
                out.append(f"- Digital twins: {d['misplaced_rejected']} of "
                           f"{d['misplaced_views']} views of a misplaced layout rejected "
                           f"(object off by {', '.join(str(x) for x in d['misplaced_error_mm'])}"
                           f" mm), {d['correct_pass']} of {d['correct_views']} correct views "
                           f"passed. Source: {d['source']}.")
            if "real_photo_planned" in g8:
                p = g8["real_photo_planned"]
                out.append(f"- The real photo of H1 against its planned layout: "
                           f"{p['photos'] - p['accepted']} of {p['photos']} rejected: "
                           f"{'; '.join(p['rejected'])}. Source: {p['source']}.")
            if "real_photo_as_placed" in g8:
                p = g8["real_photo_as_placed"]
                out.append(f"- The same photo against its twin rebuilt as placed: "
                           f"{p['accepted']} of {p['photos']} accepted, {p['real_tasks']} "
                           f"tasks. Source: {p['source']}.")
        out.append("")

    if "programs" in L:
        p = L["programs"]
        bt = p["baseline"]
        out += [
            "## Layer 3: broken programs, against the tests and the second computation",
            "",
            f"{p['made']} faults a tired engineer could make, at least three per family "
            "(`scripts/proof/faults.py`). Each is written into a patched copy of one module "
            "under `out/mutation/programs/` and loaded in a subprocess in place of the real "
            "one; the repository is never changed. Then two questions. Do the program and gate "
            f"tests fail ({', '.join(f'`{x}`' for x in p.get('tests_run', []))})? And on a "
            f"seeded sample of {p['sample']['tasks']} shipped tasks ({p['sample']['per_family']} "
            "per family), do the recomputed answers disagree with the shipped ones, or with "
            "G2's answer from the pixels? Only tasks where today's unpatched code agrees with "
            f"both count ({bt['answers_agree']} answers and {bt['g2_agree']} G2 checks agree "
            f"of {bt['tasks']}).",
            "",
        ]
        if not p.get("tests_usable", True):
            out += ["**In this run the unpatched program tests did not pass (first failure: "
                    f"{bt['tests'].get('failed')}), so a failing test is not counted as a catch; "
                    "only the second computation is.**", ""]
        out += [
            "| Fault | Family | Kind | What it does | Caught by | First failing test | "
            "Answers changed | G2 disagrees |",
            "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
        ]
        for f in p["faults"]:
            tests = (f.get("tests") or {}).get("failed") or []
            first = f"`{tests[0].split('::')[-1]}`" if tests else ""
            changed = f"{f.get('recompute_disagree', 0) + f.get('recompute_rejects', 0)}/" \
                      f"{f.get('recompute_tasks', 0)}"
            out.append(f"| `{f['id']}` | {f['family']} | {f['kind']} | {f['what']} | "
                       f"{', '.join(f['caught_by']) or '**survived**'} | {first} | {changed} | "
                       f"{f.get('g2_disagree', 0)} |")
        added = p.get("killed_only_by_added_tests") or []
        if added:
            out += ["", f"{len(added)} of these faults ({', '.join(f'`{x}`' for x in added)}) "
                    "pass every earlier test and change no sampled answer: without the cheap "
                    "tests this suite added in `tests/test_proof_program_rules.py` (tests only, "
                    "no change to shipped code) they would survive. Each of those tests names "
                    "the fault it kills."]
        added_too = [f["id"] for f in p["faults"]
                     if set(f["caught_by"]) - {"tests"} and (f.get("tests") or {}).get("failed")
                     and all(t.startswith("tests/test_proof_program_rules.py")
                             for t in f["tests"]["failed"])]  # fmt: skip
        if added_too:
            out += ["", f"{len(added_too)} more ({', '.join(f'`{x}`' for x in added_too)}) are "
                    "caught here by the second computation, but on a run too small to hold a "
                    "task that exposes them (Docker's one-scene check) only a test can catch "
                    "them, so tests for them were added too."]
        out += ["", "## The two faults the founder's blind audit found", ""]
        measured = _audit_measured()
        for f in p["audit"]:
            tests = (f.get("tests") or {}).get("failed") or []
            out.append(
                f"- **`{f['id']}`**: {f['what']}. Frozen v1 shipped it, and the gates of the "
                "time let it through. Put back into today's code, it is caught by "
                f"{', '.join(f['caught_by']) or 'nothing'}"
                + (f" (first failing test: `{tests[0]}`)" if tests else "")
                + (f"; today's G2 disagrees with its answer on {f['g2_disagree']} of "
                   f"{f['recompute_tasks']} shipped 'no, blocked' free-space tasks, and the "
                   f"recomputed answers match v1's on {_same(f)}"
                   if f.get("recompute_tasks") else "")
                + f". Named tests: {', '.join('`' + x + '`' for x in f.get('named_tests', []))}."
                + (f" In v1 it touched {measured[f['id']]} of the 3,181 tasks "
                   f"(`{f.get('measured')}`)." if f["id"] in measured else
                   f" What it touched in v1 is measured in `{f.get('measured')}`.")
                + (_g3_note(L["gates"]) if f["id"] == "audit.g3_frame_cut" and "gates" in L
                   else "")
            )
        out.append("")
    secs = r.get("seconds", {})
    if secs:
        out += ["Run time: " + ", ".join(f"{k} {v:.0f} s" for k, v in secs.items()) + "."]
    return "\n".join(out)
