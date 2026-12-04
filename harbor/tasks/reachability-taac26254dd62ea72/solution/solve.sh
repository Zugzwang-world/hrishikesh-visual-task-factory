#!/bin/bash
# Reference solution: the answer VTF's question program computed from the scene file
# (out/v1/tasks/taac26254dd62ea72/task.json, "answer"). Nothing here looks at the image.
set -euo pipefail
cat > /app/answer.json <<'VTF_ANSWER'
{"answer": ["box", "elephant"]}
VTF_ANSWER
