# VTF-13 report: locked for submission

5 Dec 2026, one unattended run from 00:30 to about 05:45 IST. The brief: [VTF-13](../../briefs/VTF-13-submission-lock.md). The run's log: [RUN.md](RUN.md). Every gate result with its evidence: [gate.json](gate.json).

## Five lines

1. Locked: tag `v1.1-submission`, signed, with a GitHub release that carries the deck. `v1.0-submission` has not moved, and main is green.
2. A judge with Docker and nothing else can now run `docker build -t vtf .` and `docker run --rm vtf`: a short check of 9 to 12 minutes on a 4-core machine that ends in PASS or FAIL, proven green on GitHub with networking off. The full run takes 36 to 49 minutes.
3. The deck is `docs/slides/vtf_deck.pdf`: 19 pages on the organizers' template, 0.94 MB, every section in order. The same file is live at https://vtf-task-explorer.vercel.app/deck.pdf and attached to the release.
4. Nothing was cut. Harbor, the optional last item, went green on the first attempt. Only yours to decide: whether to add a licence file (a judge noticed there is none; CLAUDE.md says no licensing work), and whether to upload the film to YouTube (until then the form's video link is the film's own page).
5. Next for you: open the form, paste each field from [docs/submission.md](../../submission.md), upload the deck, and submit before 6 Dec, 23:55 IST.

## The guide, row by row

All are done, each with its proof. The same list, with a way to check each row, is the judges' page: https://vtf-task-explorer.vercel.app/judges/.

- **Track 2, our own image family and a visual problem with impact:** done. [TECHNICAL_EXPLANATION.md](../../TECHNICAL_EXPLANATION.md), first paragraph; [robot_cost.md](../improvements/robot_cost.md).
- **Track 2, the pipeline, the task outputs, strengths and weaknesses:** done. Strengths are now named beside weaknesses on the deck (slide 16) and the judges' page: for Opus, which is in front 89% and counting 80%, against nearest to the gripper 46%.
- **Runnable source code:** done. The README's first screen gives the two Docker commands and the guide's five deliverables; the uv quickstart is unchanged below it.
- **Sample outputs:** done. Hugging Face, the dataset report, the Explorer, the findings.
- **Validation evidence:** done. [VALIDATION_EVIDENCE.md](../../VALIDATION_EVIDENCE.md), under the guide's own headings.
- **Mutation testing:** done. [mutation.md](../mutation.md).
- **Technical explanation:** done. [TECHNICAL_EXPLANATION.md](../../TECHNICAL_EXPLANATION.md), under the guide's five headings, with every tool and model declared on its last line.
- **Walkthrough demo:** done. The film, untouched, plays at /film/. The judges' page also has a 40-second replay of a real Docker run, labelled as a replay, with the public run log beside it.
- **Criterion 1, Docker and an automated pipeline:** done. [docker.md](../docker.md).
- **Criterion 2, the validation matrix and test-suite integrity:** done. [validation_matrix.md](../validation_matrix.md) and the mutation report.
- **Criterion 3, realism, clear requirements, variation:** done. It was already there; it is now said in the guide's words.
- **Tools and models declared:** done, once, in the technical explanation.
- **The form's limits:** done. The brief is 991 characters and the stack 623, both under our cap of 1,000 (the form allows 1,024). The deck is 0.94 MB against the 5 MB limit.

## Docker

- **The final run, on the tagged code (55ced01):** [run 47437096077](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077).
  - The check passed in 8.9 minutes with networking off.
  - The full run passed in 35.9 minutes.
  - In the same run the tests passed (385, plus 3 expected failures), the mutation suite caught 459 of 459, and the truth mode recomputed all 3,181 of v1's answers from the Hugging Face files.
  - Two earlier green runs took 12.0 and 49.2, and 9.7 and 37.0 minutes. GitHub's machines vary by about a quarter, so the documents quote the span.
- **Against our Mac:** scene files, settled scenes, task IDs and answers match in both modes. Masks and depth differ, as on the rerun, but only by rounding: 4 pixels of the object index in 16.5 million, and depth by at most 0.003 mm at the 99th percentile.
- **One failure on the way:** download.blender.org refused one of GitHub's machines with a 403. Setup now retries and falls back to Blender's official mirrors, each checked against the same SHA-256.
- **The image:** 1.0 GB, built in about three minutes. Docker never ran on the Mac.

## The matrix and mutation testing

- **The matrix:** passes on five sets, 4,370 tasks: v1, the hunted split, the real photo, its render and the quickstart. An agent that answers nothing scores 0 on every family; the true answer scores 1. Without the image, a model scores 15%, below the 25% of always guessing the commonest answer.
- **Mutation testing on frozen v1:** 67,787 of 67,822 broken versions were caught. All 41 hand-written program faults are caught by tests.
- **What the 35 survivors are:**
  - 30 are swapped colour pictures: our gates never look at the colour picture; `vtf verify` does, by re-rendering.
  - 5 are broken answers the scorer let through, from the first two of the faults below.
  - Edits to the seed, versions or task ID copied into a task file pass the gates too, but recomputing the task ID as a content hash catches them, so they count as caught outside the gates.
- **Three real faults found in shipped code.** None changes a shipped answer, and nothing frozen was changed.
  - The scorer can accept a colour it cannot check: 7 stored right marks, on 6 tasks, could not be checked.
  - A set answer of "none" on a task with no object in view: 1 task, no mark wrong.
  - The support program crashes instead of refusing a question: no shipped answer touched.
  - Each is pinned by a test that will fail loudly the day it is fixed.

## The deck

Nineteen slides on the template, one idea each:

1. Title: team, leader, problem statement.
2. The trap: the box looks nearest, the jug is.
3. Four big numbers.
4. One dimension beyond 2D entries.
5. Three things only a 3D factory can do.
6. Every answer proven twice, with the matrix and mutation testing.
7. Variation in what is tested.
8. Hunt mode, with the prediction committed first.
9. The real table, and the refused question.
10. One task's life in eight steps.
11. Live screens.
12. The architecture.
13. Technologies.
14. Cost: free to generate, cheap to evaluate.
15. The 25-point loss.
16. Strengths and weaknesses.
17. One command, three places.
18. The guide, ticked, with a QR code.
19. Thank you.

Two readers reviewed it. A stranger with only the PDF understood what it is, why it matters, the evidence, how to rerun it and its limits. They found twelve things confusing: a funnel that seemed to grow, "blind" read as "without the image", three settings against four, a per-task cost that didn't multiply out. A layout judge found twelve small faults, the main one being blue and orange used for things other than truth and the flat-picture answer. All 24 were fixed. Speaker notes, two sentences a slide, are in [notes.md](../../slides/notes.md).

## The site

Production changed twice. Each time, the six-part gate passed on the local build first, then the same checks passed live, and the Explorer check was clean at laptop and phone sizes. The second deploy only corrected wording a fresh judge flagged (below). No rollback was needed.

- **The judges' page** is now the organizers' guide, ticked, in seven sections. Every row has four parts: done or partly, our answer, its proof, and "check it yourself" with a copy button. A judge's own ticks are kept in their browser, with a count.
- **/film/** plays a web-sized copy of the film.
- **/deck.pdf** is the deck, byte for byte.
- **Chapter 8** shows the Docker commands and the Docker column beside the rerun.
- **Chapter 4** has one plain line on mutation testing.
- **Chapter 9's hub** follows the judges' page.
- No tour stop and no spoken line changed, so the site still matches the film.

## What a judge saw

A fresh agent that had seen neither the repo nor this brief started from the judges' page and checked the guide's twelve rows. It found every one, every link answered, the film and the replay played, and no page logged an error. In its own words, "an unusually well-evidenced submission", strongest on repeatability and validation.

It also caught overstatements, and these were fixed:
- "Seven checks on every task": five run on every task, the twin on a sample, the balance over the set. Fixed on the judges' page, in the README, the technical explanation and the deck.
- "385 tests pass, and CI runs them": CI runs the 334 that need neither Blender nor the assets and skips 51; Docker runs all 385. Fixed everywhere.
- The deck said the Explorer holds every task: it holds 201 from 18 scenes; all 3,181 are on Hugging Face. Fixed.
- The wrong-grasp figure read as if the rest were right picks: the right picks (26 to 50 in a hundred) and the answers naming no object are now said beside it.
- The mutation total read as 67,822 broken programs: it is now split by layer (67,348 answers, 433 tasks, 41 programs).
- The Explorer still said the real photos were "to come" and that masks and depth rebuild "exactly": fixed (exactly on one machine).

To ship those fixes, production changed a second time, through the same gate locally and live. One overstatement stays: chapter 4's card in the tour says "Seven checks on every task". The film shows that card, and the site must keep matching the film.

Left as they are, and worth knowing: only Claude models; one person's audit, which found about one sampled task in five buggy or ambiguous (disclosed); no licence file; the film tours the site rather than recording the pipeline (the judges' page has the replay of a real run).

## What was cut, and what it costs

Nothing from the brief's cut list. The automated mutation tool (cut 2) was not attempted; the hand-written faults stand in for it, so the suite checks faults we thought of, not every operator a tool would try.

## For your morning, in order

1. Optional: upload the film, out/film/vtf_tour.mp4 (2:57, unchanged tonight), to YouTube. Its page https://vtf-task-explorer.vercel.app/film/ already works as the Demo Video Link. If you upload it, send me the link and I'll add it to docs/submission_inputs.json and the film page.
2. Open the submission form on the dashboard.
3. Paste each field from docs/submission.md, under "The form, field by field":
   - Challenges: Visual Task Factory.
   - The Prototype Brief.
   - The Technology Stack.
   - The GitHub link.
   - The Demo Video Link.
4. Upload docs/slides/vtf_deck.pdf, or download it from https://vtf-task-explorer.vercel.app/deck.pdf.
5. Submit before 6 December, 23:55 IST.
