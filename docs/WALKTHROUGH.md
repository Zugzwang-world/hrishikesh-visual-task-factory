# Walkthrough: ten stops, about fifteen minutes

The guided tour of the same story is the site itself: https://vtf-task-explorer.vercel.app (the Task Explorer is at /explore/).

A tour for a judge, in order. Each stop is one link: what to look at, and why it matters.

**1. The headline.** [README, Headline finding](../README.md#headline-finding)\
Every Claude model we tested loses about 25 points when the picture's 2D impression (what looks nearest, lowest in the frame) differs from the 3D truth.\
It survives controls and more thinking does not close it: this is the failure the factory is built to expose and to prove.

**2. The trap gallery.** [Task Explorer, Conflict gallery](https://vtf-task-explorer.vercel.app/?view=gallery)\
Twelve tasks where every model took the 2D shortcut: the true answer marked blue, the shortcut answer orange, every model's answer below.\
Each card is a mistake proven from the scene file, with no model and no person deciding what is right.

**3. One trap in 3D.** [Task Explorer, scene_0103, "nearest to the gripper's tip"](https://vtf-task-explorer.vercel.app/?scene=scene_0103&task=4)\
Drag the 3D view: the jug is nearest the gripper's tip, though the box looks nearer in the camera image.\
The image and the 3D twin come from the same scene file, so the truth can be checked by eye from any angle.

**4. How it's verified.** [Task Explorer, How it's verified](https://vtf-task-explorer.vercel.app/explore/)\
The panel at the top: seven model-free gates, their pass rates, the known issues, and a link to the dataset report.\
A task ships only if every gate passes, so a judge can trace any answer to the program and the evidence behind it.

**5. The hard cases.** [Task Explorer, Hard cases](https://vtf-task-explorer.vercel.app/?pack=hard&view=gallery)\
Twelve tasks from the hard split that the three Claude settings we asked got wrong, the same way: the 2D-shortcut answer.\
The factory finds failures on demand, not by luck: hunt mode chose these scenes by geometry alone.

**6. The real photo.** [Task Explorer, Real photo](https://vtf-task-explorer.vercel.app/?pack=real)\
A phone photo of a real table beside its 3D twin, rebuilt where each object really stood; every answer still comes from programs.\
On this table the planned trap became a near tie, so the factory said so and showed none: honest answers carry over to real photos.

**7. What a wrong answer costs a robot.** [robot_cost.md](reports/improvements/robot_cost.md)\
Sent to the object nearest its gripper, a robot following the Claude models we tested grabs the wrong one 25 to 27 times in 100, and 39 to 64 times in 100 on traps.\
Accuracy becomes a consequence a robotics team can act on: wrong grasps and collisions per 100 decisions.

**8. Hunt mode and its prediction.** [hunt.md, Predicted against observed](reports/improvements/hunt.md#6-predicted-against-observed)\
Look at the prediction, committed before the first scene was rendered, beside what the models then scored (Sonnet 45% predicted, 45% observed).\
A factory that predicts a model's score before testing it understands the failure, not just its examples.

**9. The blind audit.** [human_vs_models.md](reports/v1/human_vs_models.md)\
The founder took 150 tasks blind and answered 130: 73% right, against 54 to 66% for the four Claude settings on the same tasks; every miss traced to its cause.\
A person does better on the same images, and the two bugs the audit found are disclosed and fixed for new runs.

**10. Rerun it yourself.** [The rerun workflow on GitHub](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml)\
Fork the repository first, then press Run workflow in your fork: a GitHub Linux machine runs the quickstart with no API key and gets the same scene files, task IDs and answers as our Mac.\
Or locally, `uv run vtf quickstart` ([README, Quickstart](../README.md#quickstart)): the factory is a program anyone can rerun, not a fixed dataset.\
Or in Docker, with nothing else installed: `docker build -t vtf .` then `docker run --rm vtf` runs a short check in about <!--n:DOCKER_CHECK_MIN-->12<!--/n--> minutes and ends with PASS or FAIL ([docker.md](reports/docker.md)).
