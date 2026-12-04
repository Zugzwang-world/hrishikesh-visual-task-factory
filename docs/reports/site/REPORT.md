# VTF-12 report: the guided site and its film

4 Dec 2026. Working time 19:19 to about 21:00 IST, no pauses.

## Five lines

1. Open now: https://vtf-task-explorer.vercel.app is the guided tour; the Task Explorer is unchanged at https://vtf-task-explorer.vercel.app/explore/, everything for judges is at https://vtf-task-explorer.vercel.app/judges/, and the dataset report is still at /report/.
2. Production changed once, from main at 3c01095, after the six-part gate passed on the local build; the same six checks then passed on the live site. The old deployment to roll back to is noted in RUN.md.
3. The film's first cut is out/film/vtf_tour.mp4: 2 minutes 57, narration and ochre subtitles. A voice-only copy and captions.srt sit beside it, and a still of every chapter is in docs/media/site/.
4. What doesn't work yet: the film has no music, because the ElevenLabs plan refused it. To fit under three minutes the film dropped three lines and holds are short. On phones a swipe scrolls the page instead of turning the 3D scene. The 3D table is plain colour, without the wood texture. At 390 wide the guide's folded caption still overlaps part of a few tall panels.
5. What I need from you: listen to the film and the three voice samples in out/film/auditions/. Nobody has heard them. Everything else is done.

## The journey as built

- Chapter 0, arrival: the live 3D workcell behind the title, with "Take the tour" and "Explore on my own". The scene moves; the words are still.
- Chapter 1, what the robot sees: you pick an answer on the robot's own picture, then the picture gives way to the 3D scene as the camera pulls back. The measured lines show the jug at 10.0 cm and the box at 25.0 cm, then four chips show every setting chose the box. Moves.
- Chapter 2, it isn't one bad picture: the gap bars grow per model, and "Think harder" switches to Opus at its highest effort. "Send the robot" flies the gripper to the box, then a hundred picks light up the wrong grasps. "You against Claude" gives five real traps with right or wrong after each. Moves.
- Chapter 3, so we built a factory: a recipe and seed fill in, then the objects drop and settle. The three cameras light up with their three real pictures. A wipe shows what only the factory knows, and twelve tiles open a real question each. Moves.
- Chapter 4, proof without AI: one task passes seven checks in turn, then the funnel narrows from 7,013 to 3,181, with the moved-object copies joining as a side branch. One object moves and the true answer flips. The person-versus-models bars grow. Moves.
- Chapter 5, turn the dials: three dials change the real example picture, and each model's dot slides along its measured curve. Moves.
- Chapter 6, it hunts for failures: a labelled replay. The 1,844 candidates are swept and 120 stay lit, and traps per scene climb from 1.4 to 4.8. The sealed prediction parts to show predicted beside measured. Twelve hard cases open in the Explorer. Moves.
- Chapter 7, the real table: a wipe between the phone photo and its 3D twin. "Check the plan" slides the five objects to where they stood, draws the 7.3 cm gap and the 5.7 cm tape on the mat, and stamps it "Too close to call". Moves.
- Chapter 8, run it yourself: the quickstart command copies, and the Mac and GitHub columns tick in row by row. Moves.
- Chapter 9, for judges: a compact hub and the close. The full hub at /judges/ is a still: every ask and criterion with a "Show me" into the tour and its proof links, and Under the hood opens the system map there too.
- Under the hood: nine diagrams, one per chapter plus the whole system, all moving, with real numbers and the technical names.
- The guide: a switch on every page and one stop at a time with the rest dimmed. It names what to press, and if you press next first, the cursor does it for you. Right and left arrows, Escape, a chapter rail, survives a refresh, and ends with a link to the judges' page.

## The checks

- Clean: passed, locally and live. No console errors, no failed requests on the story, the Explorer or the judges' page.
- Journey: passed, locally and live. The right arrow alone reaches all 23 stops at 1440 by 900, every focus is on screen, and every hood opens and closes.
- Old links: passed, locally and live. The four old Explorer links land on /explore/ with the same query, and /report/ loads. The Explorer check found no errors, broken images or overflow at laptop and phone sizes.
- Surface words: passed. No technical word on any stop with the hood closed, and the word budgets hold.
- Numbers: passed. No bare figure in the words or the chapters, every token resolves, and every number names its file and key. A separate trace re-read 21 on-screen figures from their files and all matched (truth.md).
- Links: passed. 40 links on the hub and in chapter 8, none dead.
- Tests and lint: 305 tests pass, ruff is clean, CI is green on main, and the tag v1.0-submission is still on 94308fd.
- 390 wide and reduced motion: no overflow, no errors.
- A stranger who saw neither the repo nor the brief took the tour and answered all seven questions right: the problem, what was built, why to trust it, the cost to a robot, hunt mode, the real table, and how to rerun it. Words they didn't understand, in their words: "2D shortcut", "four Claude settings", "traps", "Seed", "Stacks", "twins", "A person, blind", "SEALED", "fork the repository", "Run workflow", and the technical words under the hood. The first seven were replaced or explained. They also had trouble with "Press it" not saying what, the tour stopping without an end, and panels covered by the guide's rail and caption; all of those were fixed and the walk re-run.
- An agent that built none of it judged the moving pictures from their frames. The hunt and the checks read cleanly. In most of the others, the explaining panels covered the thing that moves. Each lane fixed its own; the sheets they judged are in movement/.

## What was cut

- Music. The plan refused it, so the film is voice only, and both versions have the same mix.
- The three look treatments. One look was chosen directly in the contract to keep it inside fifteen minutes.
- In the film, by the brief's length rule: holds shortened to about half a second, then the three cut lines dropped, "Try it yourself", "Three robot cameras photograph it" and the hub line. The cost is that the film's moving pictures get little time beyond their own spoken line. Tightening three long lines by a clause each would win "Try it yourself" back.
- Nothing else in section 12's list was cut. Movement at 390 wide, all five extra traps, every hood diagram's movement, the settle and the gripper's travel, chapter 5's dials and the guide's zoom all shipped.

## The film

2 minutes 57 seconds, 1920 by 1080 at 30 frames a second, recorded in film mode from the frozen site with the page's own clock stepped frame by frame. The voice is Daniel on Eleven v4, chosen by the rule. None of the three calm voices fell inside 150 to 160 words a minute (George 184, Brian 205, Daniel 178), so the nearest won; none clipped. No music. Loudness is minus 16 LUFS, there are no blank frames, and no subtitle covers a panel. Nobody has listened to it. One command remakes it: `uv run python scripts/film/make_film.py`.

## The look

Dark and cinematic: the kit's Night ground and ink, Newsreader for statements, Geist for text, Geist Mono for labels, and one teal accent for controls. Blue and orange carry the true answer and the flat-picture answer and nothing else, and ochre is only in the film's subtitles. The renders and the live scene glow against it, which is why it was chosen. No alternatives were drawn.

## Time and calls

About an hour and forty minutes of working time, no pauses. The contract landed at 0:10, every lane had merged running work by 0:24, the six-part gate first passed at 0:37, and the features stopped at 1:18, seventeen minutes early. ElevenLabs: 3 auditions and 23 narration clips, 2,788 characters in all, against a cap of two full passes. One music call was refused and not billed. Nothing else was paid.

## For your walk

1. Chapter 1 on your laptop: the picture becoming 3D is the site's signature. Check that it feels like one move and that the two measured lines read.
2. The film's pace: with three lines dropped and half-second holds, some moving pictures pass quickly. Decide whether to tighten three long lines and win "Try it yourself" back.
3. Two swaps the records forced. Chapter 4's twin is the cube and the elephant, because the brief's basket pair is flagged by the audit; here every model was wrong before the move and right after it. The fifth "You against Claude" trap comes from the pack, not the gallery, because two gallery traps are flagged.
