#!/bin/bash
# Reference solution: the answer VTF's question program computed from the scene file
# (out/v1/tasks/t7cc2dbd2bbaa1e56/task.json, "answer"). Nothing here looks at the image.
set -euo pipefail
cat > /app/answer.json <<'VTF_ANSWER'
{"answer": "duck"}
VTF_ANSWER
