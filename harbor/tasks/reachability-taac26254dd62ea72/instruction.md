# One spatial question about a robot workcell picture

The picture is the file `/app/image.png` in this environment (1024 x 768 pixels, PNG). It shows a table of everyday objects seen through the robot's front camera, looking across the table. Look carefully at the picture.

**Question:** Which objects have their centre inside the yellow reach zone marked on the table?

The answer is a list of objects, each given as a JSON string. Name an object with a short everyday noun for what it is, adding its colour and the size word small or large only when they are needed to tell it apart from similar objects in the image. Colours: red, green, blue, yellow, orange, purple, white, black, brown, grey, pink. Give an empty list if there are none.

Write your answer to the file `/app/answer.json` as a JSON object of the form `{"answer": ...}` and nothing else. Only that file is read. A missing file, or one without an answer the checker can read, scores 0.
