"""Markdown for the mutation report (scripts/proof/mutation.py writes the JSON beside it)."""

from typing import Any


def _pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "n/a"


def _n(x: int) -> str:
    return f"{x:,}"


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
            out.append(f" The other {b['excluded']} do not, for these reasons: "
                       + ", ".join(f"`{k}` x{v}" for k, v in b["excluded_reasons"].items())
                       + " (v1 was validated by validate 0.2.1 and programs 0.2.2; today's "
                       "G3 counts the part of an object outside the frame, and today's "
                       "free-space program finds room beside a blocker).")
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
        ic = g.get("identity_census")
        if ic:
            out += ["", f"Identity on the whole run: {_n(ic['tasks'])} tasks; "
                    f"{_n(ic['id_recomputes'])} task IDs recompute as content hashes, "
                    f"{_n(ic.get('scene_hash_matches', 0))} scene hashes and "
                    f"{_n(ic.get('seed_matches', 0))} seeds match their settled scene files."]
        g8 = g.get("g8")
        if g8:
            out += ["", "**G8 (physical twin)** needs photos, so it is not re-run here; its "
                    "negative controls are on file."]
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
        out += ["", "## The two faults the founder's blind audit found", ""]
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
                + f" What it touched in v1 is measured in `{f.get('measured')}`."
            )
        out.append("")
    secs = r.get("seconds", {})
    if secs:
        out += ["Run time: " + ", ".join(f"{k} {v:.0f} s" for k, v in secs.items()) + "."]
    return "\n".join(out)
