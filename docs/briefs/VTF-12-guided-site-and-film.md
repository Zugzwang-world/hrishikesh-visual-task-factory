# VTF-12: The guided site and its film

**Size:** L, one unattended stretch. **For:** a fresh Coordinator session (Opus 5.5 at xhigh) in `~/code/hrishikesh-visual-task-factory`. **From:** the thinking partner, 4 Dec 2026, 19:15 IST.

Written against main `b77d8aa`; tag `v1.0-submission` is on `94308fd`, and nothing has landed since 4 Dec 00:30. Every path, number and link below was read from that commit today. Where the repo has moved on, the repo wins: log the difference in DECISIONS.md and carry on.

## 0. What this is, and how it runs

The tech is frozen. The founder now wants the one thing judges will open: a website that tells the whole story, works as his pitch, lets a judge try everything, and is recorded as the demo video. This run builds that site and the video's first cut. He reviews both, then refines.

1. **The clock is working time.** Soft stop at 2 h 15 min, hard stop at 2 h 30 min (section 12). A pause for usage does not count.
2. **You are the technical lead.** This brief fixes the outcomes, the limits, the story's words and the facts. Methods are yours, and anything marked *suggested* is yours to change. Log each change in DECISIONS.md.
3. **Never stop to ask.** Nothing waits on the founder. If something only he can do is missing (a login, a key), say it in one line, carry on with everything else, and put it first in the report.
4. **The time goes into building.** What you would otherwise look up is in sections 6 to 10: the script, the source of every number, the assets and every link. Read the files a lane edits or draws from, and no others.
5. **Roster:** CLAUDE.md's. Coordinator and builders on Opus 5.5 at xhigh; the scout on Haiku 5.5. Never Fable or Mythos. Don't edit `.claude/agents/`, and never set `CLAUDE_CODE_EFFORT_LEVEL`.
6. **No Blender and no model calls.** The only paid calls are ElevenLabs narration and music, through a ledger (section 10).
7. **Only the website and a few doc lines change** (section 15). No data, program, recipe, report or number changes. The tag stays where it is.

## 1. The idea

One site, at the Explorer's address, that a stranger can walk alone and the founder can pitch from. Ten chapters, in the order the argument runs:

0. A robot asks an AI model what it sees.
1. The model gets it wrong, and the visitor sees why.
2. It is wrong everywhere, and thinking harder doesn't help.
3. So we built a factory of fresh scenes with known answers.
4. Its answers are proven without AI.
5. It can make a scene harder on purpose.
6. It hunts for failures.
7. It holds up on a real table.
8. Anyone can rerun it.
9. Everything the organizers asked for, in one place.

**Three layers, the same at every stop:**

- **The surface:** plain words, big real images and the live 3D scene. No technical words.
- **The guide:** a switch. On, the site leads one stop at a time: the view moves to the one thing that matters and zooms in, and a sentence says what it is. Off, it is just the site.
- **Under the hood:** one press away at every stop. A moving architecture diagram with our real numbers. Every technical name lives here, and only here.

**A browser can't run Blender**, so nothing pretends to generate a scene live. What the visitor holds is the factory's real output: a real trap to answer, the real 3D twin to turn, a real counterfactual twin to flip, the measured curves, the real hunt run replayed from its records, the real photo beside its twin. Where a picture replays a past run, it says so.

**The 3D theme:** one live 3D workcell sits behind the whole story, built from our own scene files. Nothing is modelled or rendered from scratch in this run.

**The film** is the guide running by itself, recorded from the site as a visitor would use it, with narration and burned-in subtitles.

**Judging lens:** what the site must make obvious for each criterion.

| Criterion | The site must make obvious |
| --- | --- |
| Working, repeatable implementation (25%) | One command, the rerun on GitHub's machines, the frozen release (chapter 8) |
| Validity and validation evidence (25%) | Seven checks with their real counts, the twin, the blind audit, the real photo (chapters 4 and 7) |
| Meaningful variation (20%) | Twelve kinds of question, three cameras, the difficulty dials (chapters 3 and 5) |
| Originality and engineering judgment (15%) | Exact 3D truth, two computations, twins, hunt mode with a prediction made first, the physical twin (chapters 3, 4, 6, 7) |
| Practical impact and communication (15%) | Wrong grasps per 100 picks, and the site itself (chapters 1 and 2) |

## 2. Decided (founder, 4 Dec 2026)

| # | Decision |
| --- | --- |
| 1 | **One website** at the Explorer's address. The Explorer moves to `/explore/`, and every old link still opens what it opened |
| 2 | It is **his walkthrough, his pitch and the working product** at once. A judge can use it alone and feels they are doing it themselves |
| 3 | **Tech stays under the hood.** The surface is short and plain, with no technical words |
| 4 | **Under the hood** is architecture flow diagrams and motion infographics, with real numbers |
| 5 | **A guide switch** that anyone can use. It walks the visitor through, zooming in and focusing on one element at a time |
| 6 | **A 3D website.** The Blender work is the theme. Reuse what exists; build nothing new from scratch |
| 7 | **Many motion infographics:** explanatory, high quality, never childish. The bar is the kit's Stage player |
| 8 | **Movement is coherent:** scrolling and moving between pages follow one grammar |
| 9 | **Every control explains itself:** why it is there, what we did, what it solves |
| 10 | **For judges:** one place with everything the organizers asked for, each item with its proof, crisp and compact |
| 11 | **The film:** the site used as a visitor, ElevenLabs narration in the best voice, burned-in subtitles in ochre yellow, zoomed in on whatever is being shown, 2:30 to 3:00 long |
| 12 | Dark, cinematic look. "You against Claude" is in. Hunt mode is a labelled replay. No desk shots. Quiet music, with a voice-only version saved. The slides are not part of this run |
| 13 | Soft stop at 2 h 15 min and hard stop at 2 h 30 min of working time, with the work run in parallel lanes |
| 14 | **No statement anywhere of which tools or AI built this** |

## 3. Must be true, must not happen

**Must be true**

- A stranger with no technical background can say, after the tour, what the problem is, what we built and why its answers can be trusted.
- Every stop has something real on screen: a real image, scene, task, answer or count from the repo's files.
- Every number on screen comes from a file (section 9) through one generated file. No number is typed into a component or into the words.
- Every control answers three things, a line each: why it is here, what we did, what it solves.
- The whole tour runs with the right-arrow key alone.
- Every chapter starts from its own default state. Nothing depends on what the visitor did earlier.
- All movement plays the same way every time (section 5), so the film can be recorded and remade.
- The Explorer works exactly as it does today, at `/explore/`.
- Production is never left broken (section 14).

**Must not happen**

- A technical word on the surface (the list is in section 14).
- A claim the repo can't back. In particular:
  - the factory does not generate in the browser;
  - it has no finished training-data export;
  - findings are about "the Claude models we tested": four settings on v1, three on the hard split (no xhigh there);
  - there is one real photo;
  - the audit is one person's, and it shows that a person does better, not that a person gets them right.
- An example task that the audit's rules flag (`docs/reports/v1/audit_robustness.json`).
- A fake or staged result, or a number that looks measured and isn't. Replays are labelled as replays.
- Anything fetched from another site at run time. Fonts, scripts, images and lighting maps are served by us.
- A new line saying which tools or AI built the project: on the site, in the film, in the docs, or in commit messages of your own choosing.
- Childish or decorative movement: nothing bounces, flashes or loops for its own sake. No icon packs, emoji or clip art in a picture, no stock art, and no generated images.

## 4. The contract (lands first)

**Routes**

| Route | What |
| --- | --- |
| `/` | The story: one page, chapters 0 to 9 |
| `/explore/` | The Task Explorer, unchanged |
| `/judges/` | The judges' hub (also the tour's last chapter) |
| `/report/` | The dataset report, unchanged |

Old links (`/?view=…`, `/?pack=…`, `/?scene=…&task=…`) go to `/explore/` with the same query, before the story paints.

**Layout (*suggested*)**

```
web/app/                  page.tsx (story), explore/page.tsx, judges/page.tsx, site.css
web/content/story/        chN.json: the words, one file per chapter (section 6)
web/site/engine/          clock and motion, story position, guide, focus and zoom, cursor, film mode, numbers
web/site/stage/           the 3D workcell
web/site/chapters/chN/    one folder per chapter
web/site/hood/            the diagrams
web/public/site/          generated: numbers.json, media, film/timeline.json
scripts/site/             builds web/public/site/ from the repo's files; one runner, scripts/site_data.py
scripts/film/             narration, recorder, assembly; one runner
docs/reports/site/        RUN.md, REPORT.md, small check evidence
docs/media/site/          a still of every chapter, 1920 x 1080
```

**The contract** goes onto a `site` branch before any lane builds on it. The names are *suggested*; the seven ideas are fixed.

1. **One words file per chapter.** Each stop has:
   - `id`, `title`, `line`
   - `say`: the guide's caption, the narration and the subtitle, all from this one field
   - `focus`, `zoom`: the element to move to, and how far in
   - `shot`: the stage's camera position
   - `act`: what the guide does if the visitor hasn't done it
   - `hood`: which diagram opens
   - `card`: why, did, solves
   - `hold`, `film`, `cut`: for the film (section 10)

   Components hold no sentences of their own.
2. **One clock.** Every movement reads time from one source in the engine. No CSS transitions or animations, no Web Animations API, no autoplaying video and no browser smooth-scroll on anything the tour shows. Section 13, trap 1 says why.
3. **One story position** (chapter, and progress inside it). Scrolling moves it when the guide is off; the guide and the film move it themselves. Between chapters, movement follows the position. Inside a chapter, a picture plays on the clock when the visitor or the guide starts it, and can be replayed.
4. **One store for controls.** Every control has a focus id and a state key, so the guide and the film can press anything a visitor can.
5. **The stage API** (section 5): load a scene, go to a named shot, mark objects, draw measured lines.
6. **Numbers.** Words carry `{{TOKENS}}`; components read values by token from `web/public/site/numbers.json`, where every entry holds its value and the file and key it came from.
7. **Film mode** (`?film=1`): the tour plays from `timeline.json` on the clock, with a drawn cursor and no guide caption (the subtitles carry it), and tells the recorder when it is ready and when it has ended.

*Your call, logged:* whether the small generated JSON in `web/public/site/` is committed or remade at deploy. Its media stays out of git, like the packs.

**The guide**

- **A switch, in the same place on every page.** A first-time visitor can't miss the invitation, and nobody is trapped in it. Off, only the switch is left.
- **One stop, one thing.** One element is in focus, the rest recedes, the view moves to it and zooms where it is small, and it is plain what to press.
- **The visitor does the real thing.** If they press next without doing it, the guide does it for them, visibly: the cursor moves and presses. So a presenter can run the whole tour with one key.
- **Keys:** right and left for next and back, escape to leave. A chapter rail shows where the visitor is and jumps to any chapter.
- **It survives a refresh,** and it offers the hood at every stop.

## 5. The look and the movement

**The bar** is the kit's Stage player. Read, don't edit:

- `~/code/hrishikesh-kit/stage/README.md`
- `~/code/hrishikesh-kit/stage/theme/keynote-README.md`
- `~/code/hrishikesh-kit/plugins/kit/skills/motion/reference/loops.md`
- `~/code/hrishikesh-kit/plugins/kit/skills/shotgun/reference/directions.md`

Take its method: one idea per screen in a few large words; the picture carries the argument; timed beats; quiet chrome; calm, slow camera moves. Its fonts (Newsreader, Geist and Geist Mono, in `stage/fonts/`) may be copied into `web/public/fonts/`. Don't load the kit plugin for this run. If the kit can't be read, use system fonts and carry on.

**The look:** dark and cinematic, so the renders and the 3D scene glow. Choose it once, in the contract, in one tokens file that every screen reads. *Suggested:* if it costs under five minutes, draw the arrival screen in three treatments, pick one, log why, and keep the three stills for the founder. Never wait for him. The Explorer keeps its own look: the site's styles must not leak into `/explore/`.

**Colour roles**

| Colour | Meaning |
| --- | --- |
| Blue `#2a78d6` | The true answer, always with the label "true answer" |
| Orange `#eb6834` | The 2D shortcut, always with its label |
| Ochre yellow `#E0A526` | The film's subtitles, and nothing on the site |

Blue and orange are used for nothing else.

**The stage:** one WebGL canvas, fixed behind the story.

- **Scenes:** the Explorer packs' own scene files and compressed 3D files (`/data/`, `/data_hard/`, `/data_real/`). The formats are in `web/lib/types.ts`, and the frame conversions in `web/lib/geometry.ts`.
- **Start from the pieces** of `web/components/SceneView3D.tsx`: 3D loading, the gripper, zones, camera outlines, role outlines and labels, the snap to a camera. Leave that file and `Explorer.tsx` as they are.
- **Named shots**, moved between on the clock: the arrival, the robot's eye for each camera, the pull-back, the orbit, the top view, the three cameras.
- **Marks:** truth and shortcut outlines with labels, and measured lines with their length in centimetres.
- **Light and finish:** local only. A quiet finish, capped at twice the device pixel ratio.
- **If WebGL fails**, the scene's own render shows in its place, never a blank.

**One grammar of movement**

- Going forward in the story always moves the same way.
- **The lens move** is the site's signature. The robot's flat picture and the true 3D world are the same scene from the same camera: the picture sits exactly over the 3D view, then gives way to it as the camera pulls back. The reverse move returns to the picture. Chapters 1, 3 and 7 all use it.
- Something the visitor just made or revealed is carried into the next view, not drawn again.
- Zooming is one move too: the page moves toward a flat element, and for a 3D stop the stage's camera moves in instead.
- Moving to `/explore/` and `/judges/` uses one plain transition.

**Every moving picture**

- carries one idea, and carries it without its caption;
- is drawn from the repo's data, never typed in;
- starts from empty and builds in the order of cause and effect;
- plays from its start on demand, the same way each time;
- shows its end state as a still for visitors who ask for reduced motion;
- never delays an action, and stays smooth on the founder's laptop at 1440 wide.

**These six must move.** The rest may ship as stills in the same language.

1. The lens move: the trap's flat picture becoming 3D, with the measured lines.
2. The factory line: recipe and seed to scene, to three cameras, to questions (surface in chapter 3, system map under the hood).
3. The seven checks and the funnel.
4. The hunt: candidates screened down to the kept scenes, then the prediction opened beside the result.
5. The real table: the photo giving way to its twin, the objects sliding from planned to measured.
6. The gripper travelling to the wrong object, and the hundred picks.

**Words on the surface:** a headline of 2 to 7 words, a supporting line of 14 at most, a guide line of two sentences at most, a card of three lines. Under the hood: the diagram first, then at most 60 words beside it.

## 6. The story: chapters, stops and words

These words are the script. Tighten a line if it doesn't fit; never change a claim. Numbers appear only as tokens (section 9 gives each one's source and today's value). `say` is spoken in the film, so it must read well aloud. Each card is three lines: why it is here, what we did, what it solves.

### Chapter 0 · Arrival

- **Title:** Visual Task Factory. **Line:** Questions a robot must get right. Answers that are proven, not guessed.
- Two buttons: "Take the tour" and "Explore on my own". Always in reach, on every page: the guide switch, Under the hood, Explorer, For judges.

| Stop | On screen | Say |
| --- | --- | --- |
| `ch0.arrive` | The workcell in 3D (scene_0103), its three cameras faintly marked | A robot looks at a table through its camera and asks an AI model what it sees. Then it acts on the answer. |

### Chapter 1 · What the robot sees

- **Title:** What the robot sees. **Line:** One picture. One question. Try it.
- **Data:** the v1 pack, `scene_0103`, front camera, task 4 (`t08138724d906efd6`): "Which object is nearest to the gripper's tip?" Truth: jug. Shortcut: box.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch1.ask` | Picks an answer | The robot's camera picture, the question as the models got it, and choices from the scene's own objects | Try it yourself. Which object is nearest the gripper? *(cut 1)* |
| `ch1.pullback` | Drags to turn the scene | The lens move. A blue line from the gripper's tip to the jug and an orange one to the box, each with its length | In the flat picture the box looks nearest. Turn the scene and measure: it's the jug. |
| `ch1.models` | | Four chips, one per setting, each with its recorded answer | Every Claude model we tested chose the box. |

- After the visitor's pick: "Right. You beat four AI models." or "So did every model we tested." In the film, the cursor picks the box.
- The line lengths come from the program's own trace: the task's `gates.G1.evidence` in the pack's `scene.json`, or `out/v1/tasks/<task_id>/task.json` if the pack's copy doesn't carry the distances. Nothing is recomputed in the browser.
- **Card.** Why: a robot asks this before every pick. Did: took a real image from our dataset and measured the true answer in 3D. Solves: shows a mistake that a flat picture hides and a 3D scene proves.

### Chapter 2 · It isn't one bad picture

- **Title:** It isn't one bad picture. **Line:** The same mistake, on hundreds of tasks, from every model.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch2.gap` | Switches model (Haiku 5.5, Sonnet 5.5, Opus 5.5); turns "think harder" on for Opus | Two bars for the chosen model: when the picture agrees with the truth, and when it misleads. The gap stays near {{GAP_ABOUT}} | This is not one bad picture. On {{CONFLICT_TASKS}} tasks where the flat picture misleads, every model loses about {{GAP_ABOUT}} points. Letting the strongest one think longer doesn't close the gap. |
| `ch2.cost` | Presses "Send the robot" | The gripper travels to the object the model named, the orange one. A hundred picks tick by and the wrong grasps light up | For a robot, that means {{WRONG_GRASP_RANGE}} wrong grasps in every hundred picks, and up to {{WRONG_GRASP_TRAPS_MAX}} on tasks like this one. |
| `ch2.you` *(not in the film)* | Answers five real traps | After each: the truth in blue, the shortcut in orange, what each model said. Then the visitor's score beside the models' | |

- **You against Claude:** five tasks from the v1 pack's gallery (`/data/index.json`), the first of each kind in gallery order, skipping scene_0103. Choices are the scene's own object names, always including the true and the shortcut answers, in an order fixed by the task id.
- **Card, model switch.** Why: one example proves nothing. Did: asked four Claude settings the same {{TASKS_PER_MODEL}} tasks, split by whether the flat picture agrees with the truth. Solves: shows the failure is systematic.
- **Card, think harder.** Why: the obvious fix is more thinking. Did: ran the largest model again at its highest effort. Solves: shows that more thinking doesn't fix it: the gap moves by {{XHIGH_GAP_POINTS}} points.
- **Card, send the robot.** Why: a score means little to a robotics team. Did: turned every answer into what a robot would do, by rule. Solves: a number a team can act on.

### Chapter 3 · So we built a factory

- **Title:** So we built a factory. **Line:** Endless fresh scenes. Every answer known exactly.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch3.make` | Presses "Make a scene"; switches between three real scenes | A recipe card and a seed. The objects arrive and settle | So we built a factory. A recipe and a seed become a 3D scene, and physics settles every object where it would really rest. |
| `ch3.cameras` | | Three cameras light up; three real images: front, overhead, gripper | Three robot cameras photograph it. *(cut 2)* |
| `ch3.knows` | Drags a wipe across the image | The photo on one side. On the other, what only the factory knows: every object's outline, then its distance | The factory also keeps what no camera shows: every object's exact shape, position and distance. |
| `ch3.kinds` | Opens any of twelve tiles | Twelve kinds of question, each with a real example | Programs then write twelve kinds of question and compute each answer from the scene itself. |

- **Scenes:** the first three scenes in the v1 pack's index that have a 3D file and are not gallery scenes.
- **The settle** replays each object from its sampled pose to its settled pose, both read from the run's two scene files. It illustrates the settle; it is not a physics run in the browser.
- **Twelve plain names:** How many · How many of a colour · Nearest to the gripper · How far apart · Which is in front · What is beside it · What it rests on · What is inside · What is hidden · What is within reach · Is there room · What the gripper sees.
- **Card, make a scene.** Why: a fixed test set gets memorised. Did: a recipe and a seed build a new scene, and the same seed always builds the same one. Solves: endless fresh tests that anyone can reproduce.
- **Card, what the factory knows.** Why: to mark an answer you must know the truth exactly. Did: kept each object's shape, position and distance from the scene itself. Solves: exact answers about depth, distance and hidden things, which no flat image can give.
- **Card, twelve kinds.** Why: a robot needs more than naming things. Did: wrote twelve kinds of question a robot must get right. Solves: variety in what is tested, not in colours.

### Chapter 4 · Proof without AI

- **Title:** Proof without AI. **Line:** No AI writes an answer. No AI checks one.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch4.gates` | Presses "Check a task" | One real task passes seven checks in turn. Then the funnel: {{CANDIDATES}} drafted, {{SHIPPED}} shipped, with what was dropped at each step | No AI writes or checks an answer. Every task must pass seven checks. Of {{CANDIDATES}} candidate questions, {{SHIPPED}} shipped, and every rejection is logged with its reason. |
| `ch4.twin` | Moves the lemon out of the basket | The picture changes and the true answer flips from no to yes. Each model's two answers sit underneath | One check moves a single object and takes the picture again. The answer has to change with it. |
| `ch4.audit` | | One bar for a person, four for the models, on the same tasks | And a person, answering blind, did better than every model on the same tasks. |

- **The seven checks, in plain words:**
  1. The answer is computed from the scene.
  2. It is computed again from the picture's own pixels, and both must agree.
  3. Everything the question needs can be seen.
  4. No near ties: one clear answer.
  5. It can't be guessed without the picture.
  6. Move one object, and the answer must change.
  7. Same seed, same task, every time.
- **The twin** is the pair the video already uses: scene_0013, "Would the tape fit on the table in the gap between the basket and the lemon?" (`ta2f65762a12d745d` to `t8148039cbc8d78da`). Confirm that no audit rule flags either task. If one does, take the first unflagged pair in the v1 pack by the same rule.
- **Card, check a task.** Why: a wrong answer key ruins a test. Did: seven checks on every task, none of them an AI, and a log of every reject. Solves: answers a judge can trust without trusting us.
- **Card, the twin.** Why: a model can be right by habit. Did: moved one object and asked again, {{TWIN_PAIRS}} times. Solves: proves the answer depends on the scene. The models got both versions right only {{TWIN_BOTH_SPAN}} of the time.
- **Card, the audit.** Why: someone has to check the checker. Did: the founder answered {{AUDIT_ANSWERED}} of {{AUDIT_SAMPLED}} sampled tasks blind, and every miss was traced to its cause. Solves: shows the tasks are fair to a person. It also found two bugs of ours, both disclosed and fixed for new runs.

### Chapter 5 · Turn the dials

- **Title:** Turn the dials. **Line:** Make a scene harder, and watch each model give way.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch5.dials` | Turns three dials: how much is hidden, camera quality, objects on the table | The example image changes with the dial, and each model's line moves along its measured curve | The factory controls how hard a scene is. Hide the evidence, degrade the camera, or crowd the table, and we see where each model starts to fail. |

- **Images:** the four camera presets applied to one real render (as `scripts/make_media_pack.py` does for its strip); real pack scenes with the fewest, the middle and the most objects. A dial level with no real example shows the curve alone.
- **Card.** Why: hard should be something you set, not something you hope for. Did: built controls for hidden evidence, camera quality and clutter, and measured every level. Solves: shows where each model breaks, not just its average.

### Chapter 6 · It hunts for failures

- **Title:** It hunts for failures. **Line:** Ask for the hardest cases. Get them.
- **Label, always visible:** A replay of our run on 1 December 2026. The records are real.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch6.hunt` | Presses "Hunt" | {{HUNT_CANDIDATES}} candidate scenes appear as points. The geometry check sweeps them, and the {{HUNT_KEPT}} richest in traps stay lit. Traps per scene climb from {{YIELD_V1}} to {{YIELD_HARD}} | It can also hunt. From {{HUNT_CANDIDATES}} candidate scenes it kept the ones richest in traps, by geometry alone, before a single image was made. |
| `ch6.predict` | Presses "Open the prediction" | A sealed card with the time it was committed. It opens: three predicted scores, then the measured ones beside them | We wrote down each model's score before the first image was made. The results landed inside our prediction. |
| `ch6.cases` *(not in the film)* | Opens any hard case | Twelve hard cases; each opens in the Explorer. "On the hardest kind, the models were right {{HUNT_NTG_RANGE}} of the time." | |

- Three settings were asked on the hard split (Haiku, Sonnet, Opus at high). Say three, never four.
- **Card, hunt.** Why: random scenes spend effort on easy cases. Did: checked every candidate's geometry and kept the trap-rich ones, without reading any model's answer. Solves: failures on demand, {{HUNT_YIELD}} times as many traps per scene.
- **Card, prediction.** Why: anyone can explain a result afterwards. Did: committed our prediction before the first scene was made. Solves: shows we understand the failure, not just collect examples of it.

### Chapter 7 · The real table

- **Title:** The real table. **Line:** Real objects. A phone. The same exact answers.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch7.wipe` | Drags a wipe | The phone photo on one side, its 3D twin on the other, seen from the phone's own position | Then, a real table. One phone photo of real objects on a printed mat, rebuilt in 3D where each object actually stood. |
| `ch7.refuse` | Presses "Check the plan" | The five objects slide from where the plan put them to where they stood. The planned question's gap is measured: {{REAL_GAP}} cm for a {{REAL_TAPE}} cm tape. It is stamped "Too close to call. Not asked." Then the question that was asked, and the result | Here our planned trap became too close to call. So the factory refused to ask it, and asked a question it could prove instead. |

- **Result line:** On this photo's five tasks the models were right {{REAL_PHOTO_RIGHT}}; on the same scene rebuilt in 3D, {{REAL_RENDER_RIGHT}}. **Honest line:** One photo so far.
- **Card, the wipe.** Why: rendered scenes must stand for real ones. Did: placed real objects on a printed mat, photographed them and rebuilt the scene as placed. Solves: exact answers on a real photo.
- **Card, check the plan.** Why: real tables are messy. Did: measured where things really stood and checked every question again. Solves: the factory says so when it can't be sure, instead of guessing.

### Chapter 8 · Run it yourself

- **Title:** Run it yourself. **Line:** One command. The same tasks, on any machine.

| Stop | The visitor | On screen | Say |
| --- | --- | --- | --- |
| `ch8.run` | Copies the command | The quickstart command from the README. Two columns, our Mac and GitHub's machine, their rows ticking: scene files, settled scenes, task IDs and answers match | One command rebuilds everything. A GitHub machine ran it and got the same scenes, the same tasks and the same answers as our Mac. |

- **Plain line under the columns:** Object outlines and distance maps differ at the pixel level between the two machines, as documented.
- **Links:** the repository, the release, the rerun, the dataset, the report. "To press Run workflow yourself, fork the repository first."
- **Card.** Why: a result nobody can rerun is only a claim. Did: one command, a rerun on GitHub's machines, and a frozen release. Solves: repeatability a judge can check.

### Chapter 9 · For judges

| Stop | On screen | Say |
| --- | --- | --- |
| `ch9.hub` | The hub (section 8) | Everything the challenge asks for is here, each with its proof, one click away. *(cut 3)* |
| `ch9.close` | The workcell again, the title, the site's address | Visual Task Factory. Questions a robot must get right, with answers that are proven, not guessed. |

## 7. Under the hood

Every chapter from 1 to 8 has one diagram. It opens in place and closes back to where the visitor was. Exact names belong here: Blender 5.3, Cycles, rigid-body settle, object index and depth passes, the mesh ray caster, typed programs, gates G1 to G8, content hashes, ArUco markers, camera pose, Message Batches, scene bootstrap, logistic regression. Every count is a token.

| Id | Chapter | The diagram | Must move |
| --- | --- | --- | --- |
| `map` | All (reachable from every hood and from the hub) | The system map, after the README's "How it works": recipe and seed, the sampler, the scene file (the truth), Blender (settle; image, index, depth, masks), the question programs (G1), gates G2 to G7, task package and rejected log, the eval harness, findings and Explorer. Side branches: hunt (screen before rendering) and the physical twin (G8). v1's counts flow along it | Yes |
| `h1` | 1 | How this answer is known: the program measures from the gripper's tip to each object's nearest surface (the trace's distances); the 2D rule picks the nearest in pixels; the two disagree, so the task is flagged; G2 recomputes from depth pixels; G4's margin | Still is fine |
| `h2` | 2 | How the models were asked and scored: the same tasks to four settings, image and question only; the typed scorer; intervals from a bootstrap over scenes; the controls (same family and camera; the regression); the rule that turns an answer into a robot outcome | Still is fine |
| `h3` | 3 | The factory line in full: recipe, seeded sampler, scene file, headless Blender settle, settled scene, Cycles image plus index, depth and masks, twelve program families, tasks | Shares `map`'s movement |
| `h4` | 4 | The funnel with every gate's method and count, the rejected log, and the audit's loop: sample, answer blind, label each miss, two bugs fixed for new runs | Yes |
| `h5` | 5 | How a breaking-point curve is made: bins per dial, adjusted for question kind, the regression's terms, the four camera presets | Still is fine |
| `h6` | 6 | `vtf hunt` end to end: candidates, ray-cast screen on every camera, kept scenes, pinned traps, render, gates, shipped tasks; the prediction's commit time against the first batch's | Yes |
| `h7` | 7 | Photo to twin: four markers, camera pose, G8's placement check and why the planned layout failed it, measuring each object on the mat, the as-placed twin, the gates on its five questions, the question fixed before any model saw the photo | Still is fine |
| `h8` | 8 | Quickstart and verify: what one command does, what verify re-makes and compares, and the Mac against Linux table | Still is fine |

## 8. For judges: the hub

One compact page, in plain words with links. Link labels may name documents and tools. It opens with a three-step path: take the tour; open the Explorer and turn a scene; run one command. Then four blocks, built from `docs/thinking-partner/CHECKLIST.md` (it already maps every requirement to its evidence) and `docs/submission.md`.

**1. What you asked for.** The official statement's five asks. Each row: our answer in one line, a "Show me" button that jumps into the tour, and the proof link.

| The ask | Show me | Proof (CHECKLIST rows) |
| --- | --- | --- |
| A real problem that matters | Chapters 1 and 2 | C01, C03, I1 |
| A system, not a one-off dataset: automated and repeatable | Chapters 3, 6 and 8 | C02, I2, I3 |
| Questions that need the image, with the evidence in it | Chapter 4 | C04, C05 |
| Answers set independently of the model being tested | Chapter 4 | C06, C07 |
| A real model evaluation, with strengths and weaknesses | Chapters 2, 5 and 6 | C08 |

**2. How you score it.** The five criteria with their weights (CHECKLIST J1 to J5). Each row: our evidence in one line, a "Show me", and the proof link.

**3. Everything to submit, linked** (CHECKLIST S1 to S6, and the links in section 9): source code, setup instructions, sample outputs, validation evidence, the technical explanation, the working prototype, the dataset, the release, the rerun, the judge Q&A. The video and slides rows appear only when `docs/submission_inputs.json` holds their links.

**4. What we did by hand, and what to know.** Write this only from what the repo records, each item with its file: DECISIONS.md, VALIDATION.md, `docs/reports/v1/FROZEN.json`, `verify_showcase.md`, `human_vs_models.md`, `audit_robustness.md`, `docs/twins/real_h1.md`, and the limits answer in `docs/QA.md`. Likely items, each to be confirmed in its file:

- v1 was frozen at 300 of the 500 generated scenes;
- one person's blind audit, and the labels on its misses;
- two bugs it found, kept in frozen v1 and fixed for new runs;
- the real photo placed and taken by hand, with stand-in objects, its twin rebuilt as placed;
- the renderer material bug that verify caught;
- Claude models only, one real photo, one domain.

Invent nothing.

## 9. Sources, assets and links

**Numbers.** `scripts/demo_numbers.py` already returns most headline values from `docs/reports/v1/findings.json` as tokens; use them. Build the rest in `scripts/site/`. Every value in `numbers.json` carries its source file and key. Today's values are given so you can check your wiring, not to be typed.

| Token | Today | Source |
| --- | --- | --- |
| GAP_ABOUT; the four agree and conflict pairs | 25; 55 and 30, 68 and 44, 72 and 46, 74 and 48 | `demo_numbers.numbers()` |
| CONFLICT_TASKS; TASKS_PER_MODEL | 234; 1,567 | `demo_numbers.numbers()` |
| XHIGH_GAP_POINTS (and its interval) | 0 (−5 to +5) | `demo_numbers.numbers()` |
| TWIN_PAIRS; TWIN_BOTH_SPAN | 484; 34 to 52% | `demo_numbers.numbers()` |
| Dial costs; each model's curve | hidden 10 to 13 points; harsh camera 12 to 16 | `demo_numbers.numbers()`; `findings.json` → `breaking_point.axes.{visible,camera,objects}.models.<setting>.adjusted` |
| WRONG_GRASP_RANGE; WRONG_GRASP_TRAPS_MAX | 25 to 27; 64 (traps 39 to 64) | `docs/reports/improvements/robot_cost.json` → `settings.<setting>.nearest_to_gripper.audit_sound.{all,trap}.wrong_grasp.per_100` |
| CANDIDATES; SHIPPED; the funnel's steps | 7,013; 3,181; 3,653 reached, 3,475 passed, +484 twins | `docs/reports/v1/FROZEN.json`, `docs/reports/v1/report_data.json` → `tiles`, and the funnel as `scripts/make_media_pack.py` builds it |
| Each gate's passed and run counts | G1 3,653 of 3,653; G2 95.4%; G3 99.5%; G4 99.9%; G6 484 of 484; G7 100% | `FROZEN.json` → `gates` |
| Blind baseline (check 5) | no image 15% against 25% | `out/v1/baselines/prior.json` and `blind.json`, as `docs/VALIDATION.md` quotes them |
| AUDIT_ANSWERED; AUDIT_SAMPLED; person against models | 130; 150; 73% against 54 to 66% | `docs/reports/v1/human_vs_models.json` → `splits.all`; `FROZEN.json` → `audit.tasks` |
| HUNT_CANDIDATES; HUNT_KEPT; hunt's own funnel | 1,844; 120; 96 validated, 1,076 shipped | `docs/reports/improvements/hunt.json` → `screen`, `funnel` |
| YIELD_V1; YIELD_HARD; HUNT_YIELD | 1.4; 4.8; 3.4 | `hunt.json` → `yield.{v1,v1_hard}.traps_per_rendered_scene` |
| HUNT_NTG_RANGE | 3 to 6% | `hunt.json` → `accuracy.sound.settings.<setting>` (trap by family, nearest to gripper) |
| Predicted against observed; commit times | Haiku 30 and 32, Sonnet 45 and 45, Opus 52 and 52; committed 21:31:28, first batch 21:31:47 | `hunt.json` and `hunt_prediction.json`; `hunt.json` → `prediction_timing` |
| REAL_GAP; REAL_TAPE; planned and measured positions | 7.3; 5.7; moves of 0.3 to 1.8 cm | `docs/reports/improvements/real_h1.json` → `tape_question`, `objects.<id>` |
| REAL_PHOTO_RIGHT; REAL_RENDER_RIGHT | 20 of 20; 19 of 20 | `real_h1.json` → `right_of` |
| Rerun table; quickstart counts | 7 scenes, 21 images, 103 tasks; four rows match, masks and depth differ | `docs/reports/improvements/rerun.md`, `rerun_reference.json` |

**Assets**

- **The three Explorer packs:** `web/public/data/` (v1: 6 coverage and 12 gallery scenes), `web/public/data_hard/` (12 hard cases), `web/public/data_real/` (the photo and its as-placed twin); also `web/public/report/`. They are gitignored and exist only in the main checkout.
- **The frozen runs**, in the main checkout's `out/`: `out/v1` (per scene: `scene.json`, and `render/` with the settled scene, the image, the object index, depth and masks), `out/v1_hard`, `out/twins_real`, `out/twins_asplaced`.
- **Already in the repo:** `docs/media/` (hero renders, charts), `docs/media/pack/` (triptych, camera strip, funnel, twin pair, turntables), `docs/video/pages/media/twin_before.jpg` and `twin_after.jpg`, `docs/twins/media/`.

**Links** (all checked at the freeze)

| What | Link |
| --- | --- |
| The site | https://vtf-task-explorer.vercel.app |
| Explorer, after this run | `/explore/`, `/explore/?view=gallery`, `/explore/?scene=scene_0103&task=4`, `/explore/?pack=hard&view=gallery`, `/explore/?pack=real` |
| Dataset report | https://vtf-task-explorer.vercel.app/report/ |
| Repository | https://github.com/Zugzwang-world/hrishikesh-visual-task-factory |
| Release | https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/releases/tag/v1.0-submission |
| Rerun workflow | https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml |
| Rerun, green on the tag | https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47169742699 |
| Dataset | https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory |
| Docs, under `/blob/main/` in the repository | `README.md#quickstart`, `docs/WALKTHROUGH.md`, `docs/VALIDATION.md`, `docs/EVAL_PROTOCOL.md`, `docs/ARCHITECTURE.md`, `docs/QA.md`, `docs/reports/v1/findings.md`, `docs/reports/v1/risk_cards.md`, `docs/reports/v1/human_vs_models.md`, `docs/reports/v1/audit_robustness.md`, `docs/reports/v1/verify_showcase.md`, `docs/reports/improvements/robot_cost.md`, `docs/reports/improvements/hunt.md`, `docs/reports/improvements/rerun.md`, `docs/reports/quickstart_check.md`, `docs/twins/real_h1.md`, `spec/families.md` |

## 10. The film

**What it is:** the tour in film mode, recorded from the local production build, so it never waits on a deploy. It opens on the problem (chapters 0 to 2), then shows our answer (3 to 8), then the hub and the close.

| | |
| --- | --- |
| Picture | 1920 x 1080, 30 frames a second, H.264 |
| Length | 2:30 to 3:00. Never over 3:00 |
| Narration | The `say` lines, in order, in one voice |
| Subtitles | Burned in, ochre yellow `#E0A526` with a near-black outline, at most two lines of 42 characters, in the bottom safe area |
| Zoom | Whatever a line is about is in focus and zoomed while it is spoken |
| Cursor | Drawn on the page. It moves and presses like a visitor |

**Reuse what the repo already has.**

- **The recorder's method** is in `scripts/record_screens/record.py`: Playwright 1.64.0 with its own Chromium, headless with GPU WebGL; the page's clock installed and paused; each frame advances it by exactly 1/30 s; frames piped straight into ffmpeg; a drawn cursor. It records the repo's nine segments (about 100 seconds) and the media pack in about six minutes.
- *Suggested:* record the chapters as separate slices in parallel and join them. Every chapter starts from its default state, so the slices join cleanly.
- **Captions and loudness** are in `scripts/video_kit.py` (`write_ass`) and `scripts/make_video.sh` (the `ass` filter, with its fallback when burning fails, and the loudness pass).

**Narration**

- **Voice model:** Eleven v4, model id `eleven_v4` (ElevenLabs help centre, read 4 Dec 2026). The scout confirms the request shape against the API reference before the first call.
- **Key and caller:** the kit's module at `~/code/hrishikesh-kit/modules/elevenlabs/` (read-only; copy its caller) and the kit's keys file through `~/code/hrishikesh-kit/machine/key-list` and `key-pull`. Never print a key.
- **One clip per `say` line**, cached by the line's text, voice and settings, so a changed line costs one clip. Each clip's length sets its stop's time in `timeline.json`.
- **The voice.** No agent can hear. Choose by rule and say so:
  1. List the account's voices.
  2. Take three English narration voices described as calm and clear. By name, if present: George, Brian, Daniel.
  3. Speak the opening line with each.
  4. Pick the one whose pace is nearest 150 to 160 words a minute with no clipping.
  5. Keep all three samples for the founder in `out/film/auditions/`.

  The voice is one setting.
- **Figures:** subtitles show digits. If a figure needs spelling out for the voice, spell it for the voice only.
- **Ledger:** every call is written to `out/film/ledger.jsonl`. Cap: the auditions, two full passes of the script, and one music track. If the account refuses for quota, stop calling, say so in the report, and ship what exists.

**Music:** one quiet instrumental bed under the voice, lowered while it speaks, if the account's music generation works. Unverified: the scout checks the endpoint and the plan. If it doesn't work, ship voice only.

**Assembly:** one command remakes everything: site data, narration, build, record, assemble.

- `out/film/vtf_tour.mp4`: narration, music and burned-in subtitles.
- `out/film/vtf_tour_voice_only.mp4`: the same without music.
- `out/film/captions.srt`.
- A 1920 x 1080 JPEG still of every chapter in `docs/media/site/` (committed; tomorrow's deck uses them).

**Length rule:** if the cut runs over 3:00, shorten holds first, then drop the lines marked cut 1, 2, 3 in that order. If it runs under 2:30, lengthen the holds on the six moving pictures.

**Film mode on the page**

- Keeps what matters out of the bottom 180 pixels, where the subtitles sit.
- Hides the guide's caption.
- Raises the 3D canvas's pixel ratio so a zoomed scene stays sharp.
- Loads everything a chapter needs before that chapter's first frame.

**Check the cut without ears:** a contact sheet of one frame every two seconds; no blank frames; no subtitle over key content; an audio track that is present and level; the length. The report says plainly that nobody has listened to it yet.

**If the full tour can't be recorded in time**, record the story scrolled chapter by chapter with the same narration and subtitles. A film with narration and ochre subtitles always ships.

## 11. Lanes

One Coordinator; lanes as builders in worktrees, as CLAUDE.md says. Every lane commits small and at least every 15 minutes. Only the Coordinator merges, and only the Coordinator edits the contract's files.

| Lane | Owns | Delivers |
| --- | --- | --- |
| **Coordinator** | The contract; `web/app/`; `web/content/story/`; `scripts/site_data.py` and the core numbers; `docs/` | The shell, the words, the Explorer's move and the old-links guard, merges, the gate, the deploy, the docs, the report |
| **A · Stage** | `web/site/stage/` | The 3D workcell: scenes, named shots, the lens move, marks and measured lines, the gripper's travel, the settle replay, the three cameras |
| **B · Story 1 to 4** | `web/site/chapters/ch0` to `ch4`; their media builders in `scripts/site/` | Chapters 0 to 4 with their controls, cards and pictures |
| **C · Story 5 to 8, and the hub** | `web/site/chapters/ch5` to `ch9`; `web/app/judges/` content; their media builders | Chapters 5 to 8 and the judges' hub |
| **D · Hood** | `web/site/hood/` | The nine diagrams of section 7 and the drawer they open in |
| **E · Guide** | `web/site/engine/` beyond the contract's interfaces | The guide: the switch, focus and zoom, next and back, keys, the chapter rail, the cursor, doing a stop's action for the visitor, film mode |
| **F · Film** | `scripts/film/`; `out/film/` | Voice choice, narration, the timeline, the recorder, assembly, the stills |

**Start F and the scout at once:** neither needs the contract. A, D and E can start from sections 4 to 7 while the shell lands; B and C start when it has.

**The scout verifies, in parallel, without blocking anyone:**

- the ElevenLabs request shape and voice list;
- music generation on this account;
- the latest stable version of any library you add;
- Vercel's rollback command.

## 12. The clock, the order, and what to cut

**The clock**

- `date` at the start is time zero. Write the wall-clock time of every mark below into `docs/reports/site/RUN.md`, and give every lane its stop time as a wall-clock time.
- Every agent appends a line (time, who, what) to `out/site/clock.log` at each commit. `out/` is shared by every worktree.
- **If the session stops for usage and is resumed:**
  1. Work done so far runs from time zero to the last line in `clock.log` before the gap.
  2. The pause doesn't count.
  3. Recompute the marks and write them into RUN.md.
  4. Look at each lane's branch and worktree.
  5. Send each unfinished lane back out with what is left.

| Mark | Latest, in working time | What is true by then |
| --- | --- | --- |
| Start | 0:00 | Clock started, the Mac kept awake, preflight run (section 13, trap 14), lane F and the scout sent out |
| Contract | 0:15 | The `site` branch has the shell, the words, the engine's interfaces, the look and the core numbers; every lane is out |
| First merge | 0:50 | Every lane has merged something that runs. Lane F has a voice, the narration's first pass, a ten-second test recording of the shell, and the seconds each frame takes |
| Feature stop | 1:35 | Lanes stop adding. Everything is merged and the build is green |
| Checks and fixes | 1:35 to 1:55 | Section 14, with fixes in the order below |
| Film | Starts by 1:50 | The final recording and assembly |
| **Soft stop** | **2:15** | Nothing new is built. What remains: the film's last assembly, the deploy decision, the live check, the docs, the report |
| **Hard stop** | **2:30** | Stop, even mid-step. The last act is committing and pushing what is already written |

If recording and assembly measure longer than 20 minutes, move the feature stop earlier by the difference.

**If it runs short, cut from the top:**

1. the music (ship voice only);
2. the three look treatments;
3. movement at 390 wide (pictures become stills there);
4. the four extra traps of "You against Claude" (chapter 1 keeps the one that matters);
5. movement in every hood diagram except `map`, `h4` and `h6`;
6. the settle replay and the gripper's travel (they become stills);
7. chapter 5's dials (a still chart with three states);
8. the zoom in the guide (it keeps focus, with the rest receding).

**Never cut:**

- the ten chapters in order, with real data;
- the guide switch and the arrow keys;
- the trap's lens move in 3D;
- a hood at every chapter (a still with real numbers at least);
- the judges' hub with working links;
- the Explorer at `/explore/` with the old links working;
- the film's first cut, with narration and ochre subtitles;
- numbers from files; nothing fake; production never broken.

## 13. Traps we already know

1. **The film's clock.** The recorder pauses the page's clock and steps it. That controls timers, animation frames and the time functions. It does not control CSS transitions and animations, the Web Animations API, playing video, or the browser's smooth scroll: those run on real time and come out as jumps. Hence contract point 2. Libraries that animate through the Web Animations API break it too. *Suggested:* a small tween helper of our own, or a library whose only time source is the page clock.
2. **Next 16 is not the Next you know** (`web/AGENTS.md`). Read `node_modules/next/dist/docs/` before writing routes. The site is a static export.
3. **The packs and the report are gitignored** and live only in the main checkout's `web/public/`. A lane's worktree has none of them: link them in. `out/` is already linked the same way. Each worktree needs its own `npm ci` and its own dev port.
4. **Preview deployments sit behind a Vercel login,** so an agent can't check one. Check the local production build, then deploy (section 14).
5. **The Explorer's styles are global** (`web/app/globals.css`, with light and dark by system setting). Keep the site's styles from changing `/explore/`, and the Explorer's from changing the site.
6. **The Explorer reads its place from the path,** so it works at `/explore/` as it is. `scripts/record_screens/record.py` and `scripts/explorer_check.py` default to the site's root: point their default at `/explore`.
7. **One WebGL canvas on the story page.** Browsers limit live contexts, and the laptop has 24 GB. Run at most three recorder processes at once.
8. **A zoomed canvas goes soft** unless its pixel ratio is raised.
9. **Never say "every model" from memory.** Two gallery cards were taken by two settings, not four. Read each task's own records.
10. **The hard split has three settings.** The "think harder" switch belongs to chapter 2 alone.
11. **The front door changes what the root link means.** The Hugging Face card and the release notes link to the root. They now land on the site, which has the Explorer one press away. Leave them.
12. **CI runs ruff and pytest** on every push to main. New scripts stay lint-clean.
13. **Commit signing can hang on an empty agent.** If a commit hangs, run `ssh-add --apple-use-keychain ~/.ssh/id_ed25519_github` once. If it still fails, commit unsigned on the `site` branch and say so.
14. **Preflight, in one pass:**
    - Vercel and GitHub logins;
    - the ElevenLabs key present by name;
    - ffmpeg;
    - Playwright's Chromium;
    - Node 26;
    - at least 20 GB free;
    - Docker and Blender closed;
    - `caffeinate -dimsu` running for the length of the run.

    Tell the founder "preflight done" in one line, with anything missing.

## 14. How we'll know

Evidence goes under `docs/reports/site/`, kept small: contact sheets, not hundreds of files.

**The gate.** All six pass on one commit of the local production build before anything reaches production.

1. **Clean.** The build is green. No console errors and no failed requests on `/`, `/explore/` and `/judges/`.
2. **The journey walk.** At 1440 x 900, the tour from the first stop to the last with the right-arrow key alone. Every stop is reached, its focus element is on screen, and its hood opens and closes.
3. **Old links.** `/?view=gallery`, `/?pack=hard&view=gallery`, `/?pack=real` and `/?scene=scene_0103&task=4` open what they opened before. `/report/` loads. `scripts/explorer_check.py --explorer-only`, pointed at the local `/explore`, reports no errors, no broken images and no overflow.
4. **The surface, read by a script** on every stop with its hood closed. None of these appear: API, JSON, YAML, glTF, GLB, Blender, Cycles, render pass, ray cast, mesh, mask, hash, checksum, ArUco, homography, bootstrap, confidence interval, regression, odds ratio, batch, VLM, xhigh, gate codes (G1 to G8), anything in snake_case, task ids, commit ids, file paths. Model names are allowed. The hub's link labels are exempt. Words are counted against section 5's budgets and reported.
5. **Numbers.** No bare figure in the words files or the chapter components; every token resolves; `numbers.json` names a source for each.
6. **Links.** Every link on the hub and in chapter 8 answers.

**Then:**

1. Note the current production deployment.
2. Merge `site` to main, and deploy to production once, from the main checkout (the command is in `web/README.md`, under Deploy).
3. Run checks 1 to 3 on the live site.
4. If the live check fails and the fix isn't immediate, roll back to the noted deployment and report it.

**If the gate hasn't passed by the soft stop:** main and production stay as they are. Push `site`, deploy it as a preview for the founder (he is signed in), and lead the report with why.

**Reported, not gating.** Fix what they find in section 12's order.

- **A stranger's eyes.** An agent that has seen neither the repo nor this brief gets only the local address and "take the tour". It then answers from what it saw:
  - what problem this is about;
  - what was built;
  - why the answers can be trusted;
  - what a wrong answer costs a robot;
  - what hunt mode does;
  - what happened on the real table;
  - how a judge reruns it.

  It also lists every moment it didn't know what to press, and every word it didn't understand. Each gap is a fault in the site.
- **Movement, judged by an agent that built none of it,** from frames at the start, middle and end of each of the six pictures: one idea, built from empty, nothing bouncing or flashing, readable words.
- **Truth.** For each chapter, three figures on screen are traced back to their file and key.
- **390 wide and reduced motion.** Nothing is broken; pictures may be stills.

## 15. Done when

- Production serves the site at `/` on a commit that passed the gate. Or it does not, the Explorer is still live as it was, and the report leads with why.
- `/explore/`, `/judges/` and `/report/` work, and the four old links open what they did.
- The film's first cut, its voice-only version, the captions, the three voice samples and the chapter stills exist.
- One command remakes the site's data, and one remakes the film.
- **Docs say what is true.** Nothing else changed outside `web/`, `scripts/site/`, `scripts/site_data.py`, `scripts/film/`, `docs/media/site/`, `docs/reports/site/`, `docs/briefs/`, the two default addresses of trap 6, and these lines:
  - **README.md:** the first line points to the guided tour, then the walkthrough.
  - **docs/WALKTHROUGH.md:** stop 4 links to `/explore/`; stop 5 says "the three Claude settings we asked", not every model; stop 10 says to fork the repository before pressing Run workflow; one line at the top points to the site.
  - **docs/submission.md:** a "Guided tour" link row, and the Explorer's links moved to `/explore/`.
  - **docs/thinking-partner/:** DEMO.md gains the journey as numbered lines; CHECKLIST.md's J5 and S4 evidence; DECISIONS.md; NOW.md.
- CI is green on main. The tag has not moved.

## 16. The report

`docs/reports/site/REPORT.md`, with NOW.md pointing to it. Short and voice-friendly.

1. **Five lines:** what he can open now and where; whether production changed; where the film is; what doesn't work yet; what you need from him.
2. **The journey as built:** each chapter in a line, with what moves and what is a still.
3. **The checks,** one line each, and what the stranger didn't understand, in its own words.
4. **What was cut** (section 12), and what each cut costs.
5. **The film:** its length, the voice and why, with or without music, that nobody has listened to it, and the one command that remakes it.
6. **The look:** which one, and why.
7. **Working time used,** pauses, and ElevenLabs calls made.
8. **For his walk:** the three things you would look at hardest if you were him.

## Not in this brief

The founder's refinements after his walk. The film's final cut (the same command, run again). The deck on the organizers' template. The submission form and the uploads. A new tag. Other vendors' models. New photos.

## Sources (4 Dec 2026)

- The repo at `b77d8aa`: README.md, CLAUDE.md, docs/WALKTHROUGH.md, docs/submission.md, docs/thinking-partner/CHECKLIST.md and NOW.md, docs/reports/, `web/`, `scripts/`.
- ElevenLabs help centre, "What is Eleven v4?": https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/what-is-eleven-v4
