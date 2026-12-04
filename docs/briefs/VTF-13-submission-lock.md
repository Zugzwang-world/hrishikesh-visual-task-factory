# VTF-13: Lock for submission

**Size:** L, one unattended run with no clock. **For:** a fresh Coordinator session (Opus 5.5 at xhigh) in `~/code/hrishikesh-visual-task-factory`. **From:** the thinking partner, 5 Dec 2026, 00:30 IST.

Written against main `fc54007`: the guided site is live, the film is 2:57, and the tag `v1.0-submission` is on `94308fd`. Every path, number and form limit below was read on 4 Dec. Where the repo has moved on, the repo wins: log the difference in DECISIONS.md and carry on.

## 0. What this is, and how it runs

On 4 Dec the organizers published a written guide, and the submission form shows its real limits. Our track asks for nothing we haven't built. But the guide judges every entry in terms we have not yet answered in so many words: a Docker run, a validation matrix, mutation testing, a technical explanation under five named headings. And two form limits would have stopped the submission: the deck must be a PDF of at most 5 MB (ours is 9.7 MB), and the brief takes 1,024 characters (our long draft is 2,080).

This run closes every gap, turns the judges' page into the organizers' own checklist, finishes the deck, and locks the repository with a new tag. After it, the founder only uploads and submits.

1. **No clock.** Take the time it needs. Prefer steadiness to speed: at most three lanes at once.
2. **You are the technical lead.** This brief fixes outcomes, limits and facts. Methods are yours, and anything marked *suggested* is yours to change. Take the best decision wherever one is needed, and log it in DECISIONS.md.
3. **Never stop to ask.** The founder is asleep. If something only he can do is missing, note it in one line, carry on with everything else, and put it first in the report.
4. **Usage may run out overnight.** Commit small. Keep main green. Never leave production half changed. Keep `docs/reports/lock/RUN.md` current, so that one "continue" in the morning picks up exactly where it stopped. Wait for GitHub runs in the shell, not by spending turns.
5. **Roster:** CLAUDE.md's. Opus 5.5 at xhigh for the Coordinator and builders, Haiku 5.5 for the scout. Never Fable or Mythos. Don't edit `.claude/agents/`, and never set `CLAUDE_CODE_EFFORT_LEVEL`.
6. **Nothing is paid for.** No model calls and no ElevenLabs calls. GitHub Actions on a public repository is free.
7. **The film is finished.** Nothing re-records it, re-narrates it or rebuilds it. Record the SHA-256 of `out/film/vtf_tour.mp4` at the start and confirm it at the end.

## 1. What the organizers ask, and where we stand

**Read on 4 Dec:**

- The written guide: https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit. It is public. Link to it; don't copy it into the repo.
- The dashboard, through the founder's browser: the challenge statement (unchanged since 23 Nov), the submission form, the Resources tab and the team page.
- The slide template: unchanged. The repo's copy matches it, section for section.

**We are Track 2.** The guide calls it "Visual Problem & Model Evaluation"; the form's option is "Visual Task Factory". Harbor 0.25.x, the three starter repositories and the five-part task package belong to Track 1. We don't clone those repositories.

**The guide, row by row**

| The guide asks (both tracks unless marked) | Today | This run |
| --- | --- | --- |
| Track 2: our own image family, and a visual problem with practical impact | Done | Said in the guide's words |
| Track 2: the pipeline, the task outputs, and findings on model strengths and weaknesses | Done, but we show weaknesses far more than strengths | Strengths named too (4.6) |
| Runnable source code: a clean repository with complete setup and execution instructions | Quickstart on a Mac; rerun on GitHub | Docker (4.1) and a judge's first screen in the README (4.4) |
| Sample outputs: generated tasks and model evaluation findings | Done | Linked from one place |
| Validation evidence: test logs, execution metrics, failure cases, documented manual fixes | All exist, scattered | One page under those names (4.4) |
| Mutation testing, strongly recommended | Not done | 4.3 |
| Technical explanation: design decisions, core assumptions, reused components, model choices, task variation strategies | Spread over five documents | One page under those headings (4.4) |
| Walkthrough demo: a video showing the pipeline working end to end | The film tours the site | The film stays. A replay of a real run, and the film itself, go on the judges' page (4.5) |
| Criterion 1, Implementation & Repeatability: judges run submissions in a standardized Docker environment, and a reliable automated pipeline counts for more than manual corrections | No Docker file | 4.1, **the biggest gap** |
| Criterion 2, Validity & Validation Evidence: adherence to the validation matrix, and test suite integrity | The oracle half only | 4.2 and 4.3 |
| Criterion 3, Task Quality & Novelty: realism, clear requirements, meaningful variation | Done | Said in the guide's words |
| Track 1's rule: every tool and model declared in the technical documentation | One line in submission.md | Declared once, in the technical explanation |

**The form**

| Field | Limit | Today |
| --- | --- | --- |
| Challenges | Two options: "Coding Task Factory" and "Visual Task Factory" | Ours is "Visual Task Factory" |
| Prototype Brief | 1,024 characters | Short draft 398; long draft 2,080, too long |
| Technology Stack being used | 1,024 characters | 363 |
| GitHub Public Repository Link | A URL | Ready |
| Demo Video Link | A URL | The founder uploads the film afterwards |
| Upload your solution deck | A PDF of at most 5 MB | 9.7 MB, too large |

- The form closes on **6 Dec 2026 at 23:55 IST**.
- The form shows an **"AI Evaluation Score"** for the latest submission. How it works is unknown. So each text that might be read alone (the brief, the stack line, the README's first screen, the deck) must say by itself what was built, how it is validated, how to rerun it and where everything is, in the guide's own terms.
- **Team name:** Zugzwang. **Team leader:** Hrishikesh Hundekari. Both as registered on the dashboard.

## 2. Decided (founder, 4 Dec, night)

| # | Decision |
| --- | --- |
| 1 | One unattended run tonight, taking the time it needs |
| 2 | **The video stays exactly as it is** |
| 3 | The deck is refined, made as strong as it can be, and finished in this run. It locks with the repository |
| 4 | The website gets surgical edits only. The judges' page becomes a checklist of everything the organizers ask, each item done, with a built-in guide to check it: one stop for a judge |
| 5 | Close the gaps against the guide: Docker, the validation matrix, mutation testing, and the documents in the guide's words |
| 6 | A Harbor export of a sample of our tasks: last, and the first thing cut |
| 7 | Tools and models are declared once, in the technical explanation. The existing line in submission.md stays |
| 8 | A new tag, `v1.1-submission`, at the end. `v1.0-submission` stays as the frozen data |
| 9 | Claude Code takes the best decision wherever one is needed |

## 3. Must be true, must not happen

**Must be true**

- A judge with Docker and nothing else can build and run the factory from a fresh clone with two commands, with no key and no network while it runs, and gets one plain PASS or FAIL.
- Everything the guide asks is on one page, each row with what we did, its proof, and how to check it oneself.
- Nothing that feeds a task's identity has changed. The quickstart still produces the reference's scene files, settled scenes, task IDs and answers, and frozen v1 still matches its recorded hashes.
- Every new number comes from a file, through the tokens.
- The deck holds every section of the organizers' template, in the template's order, as a PDF under the form's limit with selectable text.
- Production is never left broken.

**Must not happen**

- Any change to the film, to the tour's stops, or to a `say` line. The site must keep matching the film.
- Any change to frozen data, the existing recipes, the sampler, the question programs, the gates, the scorer, their versions, the Hugging Face files or the `v1.0-submission` tag. New files and new commands are fine.
- Docker built or run on the founder's Mac. Docker Desktop filled its disk before (DECISIONS.md), and Blender's Linux build would run emulated there. Every Docker build and run happens on GitHub's machines.
- A claim ahead of its proof: "runs in Docker" only after a green run, and "runs in Harbor" only if 4.7 succeeds.
- A hidden defect. If mutation testing finds a real fault in shipped v1 or in the scorer, report it plainly, measure what it touches from stored files, and change nothing frozen.
- A technical word on the story's surface. The judges' page is the technical index and stays exempt.
- A new line about which tools built this, beyond decision 7.

## 4. The work

### 4.1 Docker (M)

**Outcome.** From a fresh clone, on a machine with Docker and nothing else:

```
docker build -t vtf .
docker run --rm vtf
```

The second command runs a short judge's check and ends with one summary: what was generated, every gate's pass count, the validation matrix, the hash comparison, and PASS or FAIL with a matching exit code.

**The image**

- One Docker file at the repo's root, with the platform pinned so it builds the same everywhere.
- Its setup is the rerun workflow's own, already proven: the same system libraries, the official Blender 5.3.0 Linux build checked against the same SHA-256, and uv with the locked dependencies.
- The quick recipe's assets are fetched while the image builds, so a run needs no network and no key.
- *Suggested:* one setup script that both the Docker file and any plain Linux container can run, so a judge who starts from their own standard image has a single line to run. Leave `rerun.yml`'s steps as they are.

**Modes** (*suggested* names)

| Mode | What it runs | How long |
| --- | --- | --- |
| `check` (the default) | The quickstart on the CPU with fewer scenes (`vtf quickstart --n`, seed 1), every gate, the matrix of 4.2, `vtf verify` on one scene, and a comparison of scene files, settled scenes, task IDs and answers with the reference | About ten minutes on a 4-core machine with no GPU. Measure it, and pick the scene count to fit |
| `full` | The README quickstart and verify, as the rerun workflow runs them | About 50 minutes on 4 cores |
| `tests` | The test suite | A minute or two |
| `truth` | *Suggested:* fetch only v1's scene and task files from Hugging Face and recompute every shipped answer from them. It needs the network; say so | Minutes |
| `mutation` | The mutation suite of 4.3 | Minutes |

Show the form of the command that mounts `out/`, so a judge can keep and open the results.

**Proof.** A new workflow builds the image on a GitHub machine and runs `check` and `full` in it, `check` with networking off. Both must be green, and the summary gives counts and times. `scripts/rerun_compare.py` compares `full` with `docs/reports/improvements/rerun_reference.json`: scene files, settled scenes, task IDs and answers must match the Mac's. Report what the masks and depth do, whatever it is.

**Write down,** in `docs/reports/docker.md` and a JSON beside it: the run links, the measured times, the image's size and the comparison. The README's quickstart section opens with the two commands, the measured time, and one line for Apple Silicon (it runs emulated, and slower).

**If it will not go green,** ship only what is green. If `check` is green and `full` is not, say exactly that. If nothing is, leave Docker out of every claim, keep the branch, and lead the report with it.

### 4.2 The validation matrix (S)

The guide's matrix is Track 1's: an agent that does nothing must score 0, and the reference solution must score 1. Ours, on the same real scorer:

| Row | The agent | Must score |
| --- | --- | --- |
| Nop | Answers nothing (the existing `fake-unparseable`, or an empty answer) | 0 on every family |
| Oracle | Returns the true answer (`fake-oracle`) | 1 on every family |
| Blind | Sees the question and no image | Whatever the existing G5 files for v1 record. No new calls |

- Run it on frozen v1 (all 3,181 tasks), the hard split, the real photo's tasks and the quickstart's output, and inside Docker's `check` and `full`.
- Output: `docs/reports/validation_matrix.md` and a JSON, by family and overall.
- Say plainly what each row proves. Nop: nothing scores without an answer. Blind: the picture is needed. Oracle: the answer key and the checker agree.

### 4.3 Mutation testing (M)

The guide defines it as proving that tests detect deliberately broken implementations. We have three things to break. All of it runs on copies under `out/mutation/`, seeded, with no Blender and no model calls, in minutes.

1. **Broken answers, against the scorer.** For every shipped v1 task, make wrong answers by rule for its answer type:
   - another object from the same scene, the flat-picture answer among them;
   - a count off by one or two;
   - the opposite yes or no;
   - a set with one item dropped or added;
   - a distance just outside tolerance, and one far outside it;
   - malformed replies.

   Every one must score wrong. Also make right answers said differently, within what the scorer documents: case, order within a set, a distance inside tolerance. Every one must score right.
2. **Broken tasks, against the gates.** On a seeded, stratified sample of validated v1 scenes, break one thing at a time and re-run the gates on the copy, with no new render:
   - the answer key swapped for another plausible answer: G1 must fail;
   - an object moved in the scene file while the image stays: G2 or G7 must fail;
   - two objects' identities swapped: G2 must fail;
   - the image swapped for another scene's: G2 must fail;
   - the question pointed at an object that is hidden or out of frame: G3 must fail;
   - a near tie made by moving the runner-up inside the margin: G4 must fail;
   - the seed, a version or the task ID edited: G7 must fail.

   For G8, cite the records we already have: the misplaced photos it rejected, and the planned layout it refused.
3. **Broken programs, against the tests and the second computation.** For each of the 12 question families, write a few faults a tired engineer could make: the wrong reference point, a flipped comparison, the wrong frame, an off-by-one, a rule ignored. Apply each in a subprocess on a patched copy that is never committed. Then ask two questions. Does the test suite fail? Do the recomputed answers disagree with the shipped ones, or with G2's count from the pixels? *Suggested:* an automated mutation tool over the programs and the scorer as well, if it finishes in reasonable time. The scout checks the current tool and version.

**Report** in `docs/reports/mutation.md` and a JSON: for each layer, how many were made, how many were caught and by what, and **every survivor by name, with what it means**. A survivor is a finding to state, not a failure to hide.

- Where a cheap test kills a survivor, add the test. Tests only.
- Include the two faults the blind audit found in v1 as what they are: real mutants that the gates of the time let through, now covered by tests.

### 4.4 The documents and the form texts (S)

**Two new pages, under the guide's own headings.** Each is short and links to the detail we already have.

- `docs/TECHNICAL_EXPLANATION.md`:
  - Design decisions.
  - Core assumptions.
  - Reused components.
  - Model choices.
  - Task variation strategies.
  - A last line: the tools and models used to build it (decision 7).
- `docs/VALIDATION_EVIDENCE.md`:
  - Test logs: CI, the rerun and the Docker runs.
  - Execution metrics: times, counts and costs.
  - Failure cases: the rejected log, the audit's misses, the hard cases, the refused question on the real table, the renderer fault.
  - Documented manual fixes: the by-hand list.
  - Mutation testing.
  - The validation matrix.

**The README's first screen** becomes a judge's quick path: the one address, the two Docker commands, and a table of the guide's five deliverables, each with its link.

- Keep everything below it.
- Add a short repository map.
- Label any file that the film or the site has superseded (the old video plan under `docs/video/`, for one) in a line at its top.
- Move or delete nothing that a link, a test or a script uses.
- Set the repository's About line and website address if they are empty or stale.

**`docs/submission.md`** holds exactly what goes into each form field (section 1's table), with a check that fails when a field is over its limit.

- **Challenges:** Visual Task Factory.
- **Prototype Brief:** at most 1,000 characters, plain punctuation, numbers from tokens. This draft shows the content and the order. It is 971 characters with today's values:

  > A robot picks what to grasp by asking a vision model what it sees, so a spatial mistake becomes a wrong grasp. Visual Task Factory is an automated pipeline that builds photoreal 3D robot-workcell scenes, photographs them from three robot cameras, and writes 12 kinds of spatial question whose answers are computed from the scene itself. No AI writes or checks an answer: every task passes seven model-free checks, including a second computation from the image's own pixels and a counterfactual twin. Frozen dataset: 3,181 tasks. Finding: every Claude model we tested loses about 25 points when the flat picture misleads, more thinking does not help, and that is 25 to 27 wrong grasps per 100 picks. Hunt mode finds 3.4 times more such traps on demand, with our prediction committed first. One command or one Docker run rebuilds it; GitHub reruns it with identical tasks and answers. Guided tour, live Explorer and a judges' checklist: https://vtf-task-explorer.vercel.app

  Keep the Docker clause only if 4.1 is green.
- **Technology Stack:** today's line, plus Docker, GitHub Actions, pytest and Hypothesis, and the models evaluated, by name.
- **The deck:** the PDF's path and its size.
- **The deadline:** 6 Dec, 23:55 IST.

**Also**

- `docs/QA.md` gains three answers: can I run it in Docker; did you mutation-test it; do your tasks run in Harbor, and why isn't that required.
- `docs/WALKTHROUGH.md` gains the Docker commands at its rerun stop.
- CHECKLIST.md gains the guide's rows.
- `docs/submission_inputs.json` gets the team name and the team leader.

### 4.5 The judges' page, and the site's surgical edits (M)

**The judges' page becomes the organizers' guide, ticked.** A judge can work down it in any order.

1. **Ways to check us:** two minutes (the tour, or the film), ten minutes (Docker's short check), about an hour (the full run), or no machine at all (fork, then run the workflow on GitHub). Each has its command or link, the measured time, and the last lines a judge should expect, copied from a real log.
2. **The five things to submit,** under the guide's own names: runnable source code, sample outputs, validation evidence, technical explanation, walkthrough demo.
3. **Track 2:** the image family, the visual problem and its impact, the pipeline, the task outputs, and findings on strengths and weaknesses.
4. **How you judge:** the guide's three criteria, each split into the things it names:
   - the Docker run, and the pipeline over manual fixes;
   - the validation matrix, and test suite integrity;
   - realism, clear requirements, and meaningful variation.
5. **The challenge statement:** the five asks already on the page.
6. **The five criteria from the kickoff session,** with their weights, kept as they are now.
7. **What we did by hand, and what to know:** kept, with anything this run adds.

**How each row works**

- **Four parts:** done (or, honestly, partly, with what is missing); our answer in one line; the proof (a link, or "Show me" into the tour); and "check it yourself" (a command with a copy button, or two steps).
- **A judge's own tick.** *Suggested:* beside our mark, a box the judge ticks as they verify a row, remembered in their browser only, with a count of rows checked.
- Words on this page may be technical. Keep them few: a judge should see the whole checklist in about two screens.

**Three additions to the page**

- **Watch the pipeline run.** A short silent reel of a real run, replayed from tonight's real logs with the recorder and `docs/video/pages/terminal.html` (the way `seg05_quickstart_terminal.mp4` and `seg07_verify_terminal.mp4` were made). Label it as a replay, with the date, the machine and the speed-up, and put the link to the public GitHub run log beside it. This is not the film.
- **The film.** A `/film/` page plays a web-sized copy of `out/film/vtf_tour.mp4`: the same content, re-encoded only for size. A YouTube link is added beside it when the founder has one.
- **The deck.** The PDF, at a fixed address.

**Elsewhere on the site, only this**

- Chapter 8 shows the Docker commands beside the quickstart command, and the green Docker run beside the rerun.
- Chapter 4 gains one plain line with the mutation result on the checks' card, and the count in its hood diagram.
- Chapter 9's compact hub and the hood's `h8` follow the judges' page.
- New numbers enter `numbers.json` with their sources.

**Deploy** exactly as VTF-12 did: the six-part gate (`scripts/site/check_site.py`) on the local production build, one production deploy, the same checks live, and a rollback to the noted deployment if they fail.

### 4.6 The deck (M)

**Fixed**

- **The organizers' template:** its title card, its content frame (black header with both logos, gradient bar at the foot) and its thank-you card. The repo's copy is `docs/slides/template/innodata_template.pptx`.
- **Every template section, in the template's order,** with the template's own prompt as the small heading above each title:
  1. Brief about the idea.
  2. Opportunity: how it differs, how it solves the problem, the USP.
  3. Features.
  4. Process flow or use-case diagram.
  5. Wireframes or mock diagrams (optional).
  6. Architecture diagram.
  7. Technologies.
  8. Estimated implementation cost (optional).
  9. As per the requirements of the hackathon.
- **The title card:** Team Name: Zugzwang. Team Leader Name: Hrishikesh Hundekari. Problem Statement: Visual Task Factory.
- **The upload is a PDF of at most 5 MB.** Aim under 4.5 MB: size every image for the page and compress it. The text must be selectable, the fonts embedded, and every address a working link.
- Every number is a token (`scripts/refresh_numbers.py --check` passes), and no placeholder is left.

**Free.** How it is built. Today's route (python-pptx on the template, then Quick Look and headless Chrome) limits the shapes it can draw. You may instead lay the slides out in HTML on the template's own frame and images and print the PDF, if that gives a better deck. Either way the result must look like the template, and no stale `.pptx` or old PDF is left in `docs/slides/`.

**What is wrong with today's deck** (13 pages, built on 3 Dec)

- It reads like a report: dense text at 10 to 11 points, with the strongest numbers buried.
- It misses everything since 3 Dec: wrong grasps per 100 picks, hunt mode and its prediction, the rerun on GitHub, the guided site, and tonight's Docker, matrix and mutation results.
- It merges three template sections into one slide, and has no slide for the product's screens, the architecture, the cost or the hackathon's requirements.
- It shows where the models fail and never where they are strong. The guide asks for both.
- The title card still shows two unfilled placeholders.

**What better looks like**

- One idea per slide. The title is the claim. One picture carries it. At most three supporting lines.
- The big numbers are big. Body text is never under 12 points on the 10-inch page; source lines may be smaller.
- Real renders, real screens of the live site (`docs/media/site/` has a still of every chapter), and charts redrawn so that their labels can be read.
- Blue is the true answer and orange the flat-picture answer, as everywhere else.
- Each content slide carries a small tag naming the criterion it serves, in the guide's words.
- The limits are said once, plainly: Claude models only, one real photo, one person's audit.
- Notes on each slide: what the founder says there, in two sentences.

**The slides** (*suggested*; merge a thin one, but never drop a template section)

| # | Template section | The claim | Shows |
| --- | --- | --- | --- |
| 1 | Title card | | Team, leader, problem statement, the one line, the address |
| 2 | Brief about the idea | A robot acts on what an AI model sees, and the model is wrong in a predictable way | The trap: box against jug, labelled |
| 3 | Brief about the idea | We built a factory of fresh 3D tests with proven answers | Four big numbers: tasks shipped, points lost, wrong grasps per 100 picks, traps on demand |
| 4 | Opportunity: how it differs | One dimension further than 2D entries | The comparison, cut to five rows; prior art in one line |
| 5 | Opportunity: how it solves the problem, and the USP | Three things only a 3D factory can do | Exact truth with no AI in the answer path. Failures on demand, predicted first. Real photos with exact answers |
| 6 | Features | Every answer is proven twice, with no AI in the checking | The funnel, the seven checks, the matrix and the mutation result |
| 7 | Features | Variation in what is tested, not in the banner colour | Twelve kinds, three cameras, the dials |
| 8 | Features | It hunts for failures, and we predicted the result first | Candidates to kept scenes, traps per scene, predicted beside observed, the commit time |
| 9 | Features | It holds on a real table, and says so when it can't be sure | The photo beside its twin, the refused question, the result |
| 10 | Process flow | One task's life, from seed to finding | A plain flow of eight steps |
| 11 | Wireframes or mock diagrams | Not a mock-up: it is live | Screens of the tour, the Explorer, the judges' page and the dataset report, with addresses |
| 12 | Architecture diagram | The scene file is the truth; the image and the answer both come from it | The system map, with v1's counts |
| 13 | Technologies | What it is built with, and why | Layer, technology, reason; the models evaluated; the tools, once |
| 14 | Estimated implementation cost | What it cost to build and to run | Model calls from the repo's own records; one laptop; no key to generate. Only figures a file holds |
| 15 | As per the requirements: model evaluation | Every Claude model we tested loses about 25 points when the flat picture misleads | The chart, thinking harder, wrong grasps |
| 16 | As per the requirements: strengths and weaknesses | Strong on some questions, weak on the ones a robot needs most | Accuracy by kind of question, from `findings.json`. Today, for Opus: which is in front 89%, counting 80%; nearest to the gripper 46%, distance 51%, hidden objects 52%. Then twins, dials and the person's audit |
| 17 | As per the requirements: repeatable | One command, on our Mac, on GitHub's machine, or in your Docker | The commands, the matching table, the times, the tests |
| 18 | As per the requirements: the guide, ticked | Everything your guide asks for, in one place | The five deliverables and the three criteria, each ticked with a link; the judges' page address, with a QR code |
| 19 | Thank you | | The template's card |

### 4.7 Harbor export (M, optional, last)

Track 2 does not ask for this. It shows that our tasks run in the harness the other track uses.

- Package a dozen v1 tasks, one per family, as Harbor task folders: the instruction (the question, where the image is, the answer format), a small environment holding the image, a solution that writes the true answer, and tests that run our checker and write the reward.
- Check the format against Harbor 0.25's own documentation, not memory. Pin `harbor==0.25.*`.
- Prove it on a GitHub machine with the guide's two commands: `-a nop` must give 0.0 and `-a oracle` must give 1.0 on every packaged task.
- If it is not green after two honest attempts, drop it and claim nothing.

### 4.8 The lock (S)

1. Everything is merged to main, and tests, ruff and CI are green.
2. On the final code, the rerun workflow and the Docker workflow are both green. Documents may change after those runs; code may not. The release notes carry the links of the runs on the tag itself.
3. One quickstart on the Mac (GPU, about four minutes) is compared with the reference, and v1 with the hashes in `docs/reports/v1/FROZEN.json`. Both are unchanged.
4. The site is deployed and checked live (4.5). The deck is checked (section 7).
5. Every link in the README, the documents, the judges' page and the deck answers. No placeholder is left anywhere. The form texts are within their limits.
6. Tag `v1.1-submission`, signed, with a GitHub release: what is new since v1.0, with the deck PDF attached. `v1.0-submission` is untouched.
7. NOW.md, DECISIONS.md, CHECKLIST.md and the report.

## 5. Order, lanes and what to cut

**Order**

1. Docker starts first, because each proof takes about an hour on GitHub.
2. The deck and the form texts come next: they are the submission itself.
3. Then the matrix and the mutation suite, the documents, and the judges' page.
4. Harbor is last.

Numbers from Docker, the matrix and the mutation suite reach the deck, the site and the documents through tokens, in one pass near the end.

| Lane | Owns |
| --- | --- |
| Coordinator | RUN.md, merges, tokens, the lock, the report |
| A · Docker | The Docker file, its scripts, the workflow, `docs/reports/docker.*` |
| B · Proof | The matrix and the mutation suite, their reports, any new tests |
| C · Deck | `docs/slides/` and the deck's builder |
| D · Site | The judges' page, the film page, chapters 8, 4 and 9, the hood, the deploy |
| E · Words | The two documents, README, submission.md, QA, WALKTHROUGH, CHECKLIST |
| F · Harbor | `harbor/` and its workflow |

**If something will not work, cut from the top:**

1. the Harbor export;
2. the automated mutation tool (the hand-written faults stay);
3. Docker's `truth` mode;
4. the judge's own tick boxes;
5. the replay reel (the public run log stays linked);
6. the setup script for plain containers.

**Never cut:**

- a green Docker `check`, or an honest statement that there is none;
- the matrix;
- mutation layers 1 and 2;
- the two documents;
- the judges' checklist;
- a deck under 5 MB with every template section;
- form texts within their limits;
- the film untouched;
- production safe;
- the tag.

## 6. Traps we already know

1. **A new workflow can be started by hand only once its file is on main.** Land a first version early, or give it a push trigger on a scratch branch while it is worked out, and remove that at the end.
2. **Docker never runs on this Mac** (section 3).
3. **CPU rendering is slow.** The rerun took about 50 minutes, 44 of them rendering 21 images on 4 cores. Size `check` by measuring.
4. **A run must not reach for the network.** Assets and packages are in the image. Inside it, call the installed command directly, and prove it by running `check` with networking off.
5. **The form may count characters differently from Python.** Stay under 1,000, in plain ASCII punctuation.
6. **The PDF's weight is its images.** The template's two photo cards alone are large. Downsample to the page.
7. **Quick Look misplaces rounded boxes, arrows and dashed lines,** if you keep that route. See the note in `scripts/build_slides.py`.
8. **Never write into `out/v1`, `out/v1_hard` or `out/twins_real`.** The mutation suite reads them and writes copies.
9. **Don't run `scripts/film/make_film.py`.** It would call ElevenLabs and rebuild the film. Copy the finished file.
10. **The story's words feed the film's script.** Add words under new keys, and leave every `say` as it is.
11. **The site's gate must still pass,** with the old Explorer links, and its surface check still covers every tour stop.
12. **Packs, the film and the site's media are gitignored** and live only in the main checkout. Link them into a lane's worktree. `out/` is already shared.
13. **One Blender at a time:** `scripts/blender_lock.sh`, with 20 GB free.
14. **Signing can hang on an empty agent:** `ssh-add --apple-use-keychain ~/.ssh/id_ed25519_github`.
15. **CI runs ruff and pytest** on every push to main, and `web/AGENTS.md` still applies to the site.
16. **Preflight, in one pass:** the GitHub and Vercel logins, the disk, Docker Desktop and Blender closed, the film's hash recorded, and `caffeinate -dimsu` for the length of the run. Then tell the founder "preflight done" in one line.

## 7. How we'll know

**The lock gate.** All of these pass before the tag.

1. Tests, ruff and `scripts/refresh_numbers.py --check`.
2. The Docker workflow is green (or 4.1's honest fallback applies), and the rerun workflow is green.
3. Identity is unchanged: the Mac quickstart against the reference, v1 against FROZEN.json, and the film against its hash.
4. The matrix: nop 0 and oracle 1 on every family, on every set.
5. The mutation report exists, with every survivor named.
6. The site's six checks pass, locally and live.
7. The deck:
   - every template section is present, in order;
   - the PDF is under 4.5 MB;
   - its extracted text contains the key numbers;
   - every link in it answers;
   - no placeholder is left;
   - no text is under the size floor.
8. The form texts are within their limits.
9. Every link in the README, the documents and the judges' page answers.

**Reported, not gating.** Fix what they find.

- **A judge's eyes.** An agent that has seen neither the repo nor this brief gets the guide's requirements (section 1's rows) and the judges' page address. For each row it must find our answer and its proof, and say whether it could check it. Then it lists what was missing, unclear or slow to find.
- **A stranger's eyes on the deck.** A fresh agent gets only the PDF. It answers: what is this, why does it matter, what is the evidence, how do I rerun it, what are its limits, and which slide was hardest to read.
- **The deck's contact sheet,** judged by an agent that built none of it: nothing overflowing, nothing misaligned, every label readable.

## 8. Done when

- A judge can run `docker build` and `docker run` from a fresh clone, and a GitHub run proves it. Or the report leads with why not.
- The matrix and the mutation reports are in the repo, and both new documents exist under the guide's headings.
- The judges' page is the guide's checklist, live, with the film, the deck and the replay of a real run.
- The deck PDF is in `docs/slides/`, under 5 MB, with every template section, and is attached to the release.
- submission.md holds every field's final text, within its limit.
- `v1.1-submission` is tagged and released, `v1.0-submission` has not moved, and main is green.
- The film file is byte for byte what it was.

## 9. The report

`docs/reports/lock/REPORT.md`, with NOW.md pointing to it. Short and voice-friendly.

1. **Five lines:** locked or not, and the tag; what a judge can now run and how long it takes; where the deck is and its size; what did not make it; what the founder does next.
2. **The guide, row by row:** done, partly or not, with the proof.
3. **Docker:** the runs, the times, the comparison.
4. **The matrix and the mutation result,** with the survivors in plain words.
5. **The deck:** each slide in a line, and what the two readers said.
6. **The site:** what changed, and the gate.
7. **What was cut,** and what each cut costs.
8. **For the founder's morning, in order:** upload the film (its path) and send the link; open the form; each field's exact text from submission.md; the deck's path.

## Not in this brief

The film. Other vendors' models. New photos or renders for the dataset. The upload and the form itself. Anything after the tag except adding a video link.

## Sources (4 Dec 2026)

- The organizers' guide: https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit
- The dashboard: the challenge statement, the submission form, Resources and the team page, read through the founder's browser.
- The slide template: https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit
- Harbor: https://pypi.org/project/harbor/ (0.25.0 exists; 0.27.0 is the newest) and https://harborframework.com/docs/tasks
- The repo at `fc54007`.
