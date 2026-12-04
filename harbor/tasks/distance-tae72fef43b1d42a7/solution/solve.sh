#!/bin/bash
# Reference solution: the answer VTF's question program computed from the scene file
# (out/v1/tasks/tae72fef43b1d42a7/task.json, "answer"). Nothing here looks at the image.
set -euo pipefail
cat > /app/answer.json <<'VTF_ANSWER'
{"answer": 44.0}
VTF_ANSWER
