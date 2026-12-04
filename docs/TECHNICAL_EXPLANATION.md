# Technical explanation

Under the five headings of the organizers' guide ([the guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit), "Technical explanation"). Each part is short and links to the detail. Numbers are read from the repo's report files through the site's tokens (`scripts/fill_docs.py`). How it is validated: [VALIDATION_EVIDENCE.md](VALIDATION_EVIDENCE.md).

**What it is, in one paragraph.** Visual Task Factory is Track 2's "own image family" built as a pipeline: a seeded sampler writes a 3D robot-workcell scene as a JSON file, Blender settles and photographs it from <!--n:CAMERAS-->3<!--/n--> robot cameras, typed programs ask <!--n:FAMILIES-->12<!--/n--> kinds of spatial question of the scene file and compute the answers, <!--n:GATES_ON_TASKS-->seven<!--/n--> model-free gates check the tasks against the scene and the pixels (five on every task, counterfactual twins on a sample, answer balance over the set), and an evaluation harness measures where vision models break. Frozen dataset v1 holds <!--n:SHIPPED-->3,181<!--/n--> tasks from <!--n:V1_SCENES-->300<!--/n--> scenes. The visual problem with practical impact: a robot that picks by asking a vision model what it sees grasps the wrong object when the flat picture misleads (<!--n:WRONG_GRASP_RANGE-->25 to 27<!--/n--> wrong grasps per 100 picks for the Claude models we tested).

## Design decisions

- **The scene file is the truth.** One renderer-independent JSON world state (SceneSpec 0.2.0) holds every object, pose, camera, light and physics setting. The image and the answer are both derived from it, so they cannot disagree about the world. ([ARCHITECTURE.md](ARCHITECTURE.md), [spec/scene.schema.json](../spec/scene.schema.json))
- **Answers come only from programs.** Each family is a typed program run on the settled scene file, with a written truth rule and an independent pixel route ([spec/families.md](../spec/families.md)). No model writes or checks an answer, and no AI image generator is anywhere in the image path.
- **Gates, not trust.** Every candidate question goes through model-free gates (G1 to G4 and G7 on every one, the G6 counterfactual twin on a seeded sample, G5's answer balance over the whole set; G8 for real photos), and every rejection is logged with its reason. The strongest is G2: the answer recomputed from the rendered object-index and depth pixels must agree with the scene-file answer. ([VALIDATION.md](VALIDATION.md))
- **Blender runs apart.** The `vtf` core never imports `bpy`; Blender 5.3 runs as a subprocess and talks to the core only through files (scene in; images, masks, depth and settled poses out). The physics settle writes the poses back, and every answer is computed from that settled file.
- **Everything is a pure function of the seed.** Every random draw derives from the run seed; a task ID is a content hash of the scene, camera, question, program, answer and code versions; formats are versioned. Frozen v1's four hashes are recorded ([FROZEN.json](reports/v1/FROZEN.json)).
- **The measurement is built in.** For each spatial task the factory also computes the answer a flat 2D reading of the image would give (the object nearest in the picture, the one lowest in the frame) and labels the task a conflict when it differs from the 3D truth. That label is what the headline finding rests on.
- **Failures on demand.** Hunt mode screens candidate scenes by geometry alone for those conflicts and keeps the richest, with our prediction of model accuracy committed before any model call ([hunt.md](reports/improvements/hunt.md)).
- **One step towards the real world.** A printed mat with ArUco markers lets a phone photo of real objects be registered against a generated layout (G8) and compared with its rendered twin ([real_h1.md](twins/real_h1.md)).
- **Repeatable by anyone.** One command (`uv run vtf quickstart`) runs the factory end to end; GitHub's machines rerun it; a pinned Docker image runs it with no key and no network ([docker.md](reports/docker.md)).

## Core assumptions

- A perception question a robot depends on can be posed with exactly one right answer computed from 3D state: positions, meshes, supports, the camera. Questions whose answer is too close to call are refused (rule B, G4), not guessed.
- A question must be answerable from what is visible: every object it names shows enough of itself in the image, and centimetre questions are asked only with a scale reference in view (rule A, G3).
- A photoreal render stands in for a camera image. We measured the gap on one real photo rather than assume it away.
- A settled scene is a resting scene: scenes where an object moves too far in the physics settle are rejected.
- Objects are named in everyday words (noun, then colour or size only when needed to tell two apart), and the scorer resolves a reply to exactly one visible object before comparing.
- When a model's wrong answer is exactly the flat-picture answer, it read the picture in 2D. On conflict tasks the wrong answers land on that answer far more often than chance, and the gap survives matched comparisons, a regression holding other difficulty fixed, and the removal of every task the founder's blind audit questioned ([findings.md](reports/v1/findings.md), [audit_robustness.md](reports/v1/audit_robustness.md)).

## Reused components

- **Blender 5.3** (Cycles path tracing, Bullet rigid-body physics) for every image and the settle.
- **Poly Haven CC0** 3D models and the HDRI: <!--n:ASSETS_CC0-->40<!--/n--> of the <!--n:ASSETS_TOTAL-->44<!--/n--> objects; the other <!--n:ASSETS_PROCEDURAL-->4<!--/n--> are procedural scale references ([assets/manifest.yaml](../assets/manifest.yaml)).
- **OpenCV** (ArUco marker detection and pose for the physical twins), **NumPy**, **trimesh** with **Embree** (embreex) and **Rtree** (the asset meshes and the exact mesh ray caster), **pydantic** (the versioned contracts and their JSON Schemas), **scikit-image** (SSIM for re-render checks), **Typer** (the `vtf` command), **Pillow**, **PyYAML**, **Jinja2** and **ReportLab** (images, recipes, the audit page, and the printable mat and layout sheets), **httpx** and **python-dotenv**.
- **The Anthropic SDK** and its Message Batches API for the evaluation; **Next.js, React and three.js** for the site and the Task Explorer; **Hugging Face Datasets** for the release.
- **Docker** (a pinned Ubuntu 24.04 image with the official Blender 5.3.0 Linux build) and **GitHub Actions** for runs anyone can repeat; **pytest** and **Hypothesis** for the tests.
- Our own, written for this: the sampler, the question programs, the gates, the scorer, the mesh ray caster, the eval harness and its cache, hunt mode, the twin registration, the validation matrix and the mutation suite. We did not clone Track 1's starter repositories; Track 2 does not ask for them. To show our tasks fit the other track's harness, <!--n:HARBOR_TASKS-->12<!--/n--> v1 tasks are also packaged for **Harbor 0.25**, where the nop agent scores 0 and the oracle 1 ([harbor.md](reports/harbor.md)).

## Model choices

- **Evaluated:** Claude Haiku 5.5, Claude Sonnet 5.5 and Claude Opus 5.5 at effort high, and Claude Opus 5.5 at effort xhigh, on the same <!--n:TASKS_PER_MODEL-->1,567<!--/n--> tasks ([configs/models.yaml](../configs/models.yaml), [EVAL_PROTOCOL.md](EVAL_PROTOCOL.md)). They span model size and reasoning effort within one family, which is what lets us say that a bigger model raises accuracy but more thinking does not close the gap. The findings speak only about these models.
- **One prompt per answer type, structured JSON, no example answer**, so no model is anchored on an example; the image comes first, then the question, nothing else.
- **G5 blind baseline:** Claude Sonnet 5.5 with the question and no image scores <!--n:BLIND_NO_IMAGE-->15%<!--/n-->, below the <!--n:BLIND_PRIOR-->25%<!--/n--> of always guessing the commonest answer, so the picture is needed.
- **No model in the answer path.** Models appear only as the subjects of the evaluation and in the G5 baseline. The scorer is a program; the `fake-oracle` model (the true answer) must score 100% on every run, and the empty answer 0 ([validation_matrix.md](reports/validation_matrix.md)).

## Task variation strategies

- **What is tested:** <!--n:FAMILIES-->12<!--/n--> question families: count, count by colour, nearest to the gripper, distance, front to back, relation, support, containment, occlusion, reachability, free space and gripper view ([spec/families.md](../spec/families.md)), each with several phrasings.
- **How it is seen:** <!--n:CAMERAS-->3<!--/n--> camera rigs (front, overhead, the gripper's own), each with jittered pose and focal length, and <!--n:V1_QUALITY-->four<!--/n--> camera-quality levels from clean to CCTV (lens distortion, low light, blur, sensor noise, JPEG compression), applied after the render as a seeded dial that warps the masks and depth alike, so the truth stays aligned with the image.
- **What is on the table:** clutter of 3 to 25 objects drawn from <!--n:ASSETS_TOTAL-->44<!--/n-->, stacks, containers, reach zones, look-alike pairs, a printed centimetre grid on some tables, and <!--n:V1_LIGHTING-->four<!--/n--> lighting conditions.
- **Counterfactual twins:** move, remove or flip one object by the family's rule, re-render, and the answer must change (<!--n:TWIN_TASKS-->484<!--/n--> twin tasks ship in v1).
- **Balance:** answer distributions are capped per family (G5), so guessing the commonest answer stays near chance.
- **Hard cases on demand:** hunt mode raises the share of 2D-shortcut traps <!--n:HUNT_YIELD-->3.4<!--/n--> times per scene from the same recipe.
- **Real tables:** generated layouts placed by hand on the printed mat and photographed, registered by G8.

Tools and models used to build it: written with Claude Code (Claude Opus 5.5 for planning and building, Claude Haiku 5.5 for web lookups), with a planning partner on claude.ai; the film's narration voice is ElevenLabs (Eleven v4); everything else is listed above. No model wrote or checked any task's answer.
