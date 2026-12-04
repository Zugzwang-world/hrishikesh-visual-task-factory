#!/bin/bash
# Reference solution: the answer VTF's question program computed from the scene file
# (out/v1/tasks/td6753dc30efac1c9/task.json, "answer"). Nothing here looks at the image.
set -euo pipefail
cat > /app/answer.json <<'VTF_ANSWER'
{"answer": "pot"}
VTF_ANSWER
