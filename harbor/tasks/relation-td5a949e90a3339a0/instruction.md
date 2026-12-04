# One spatial question about a robot workcell picture

The picture is the file `/app/image.png` in this environment (1024 x 768 pixels, PNG). It shows a table of everyday objects seen through the robot's front camera, looking across the table. Look carefully at the picture.

**Question:** From the camera's view, looking directly to the right of the red screwdriver, which object is closest to it?

The answer is exactly one object, given as a JSON string. Name an object with a short everyday noun for what it is, adding its colour and the size word small or large only when they are needed to tell it apart from similar objects in the image. Colours: red, green, blue, yellow, orange, purple, white, black, brown, grey, pink. If the answer is the table itself, give the string table.

Write your answer to the file `/app/answer.json` as a JSON object of the form `{"answer": ...}` and nothing else. Only that file is read. A missing file, or one without an answer the checker can read, scores 0.
