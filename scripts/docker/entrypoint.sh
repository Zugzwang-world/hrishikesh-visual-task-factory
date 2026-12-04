#!/bin/sh
# The Docker image's entrypoint (and the same command on a machine set up by setup_linux.sh):
#   scripts/docker/entrypoint.sh [check|full|tests|mutation|help] [--out DIR] [--n K]
# It runs the installed Python directly (never `uv run`, which may reach for the network).
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
export UV_OFFLINE=1 HF_HUB_OFFLINE=1
if [ -z "${VTF_BLENDER:-}" ] && [ -x /opt/blender/blender ]; then
  export VTF_BLENDER=/opt/blender/blender
fi
exec "$ROOT/.venv/bin/python" "$ROOT/scripts/docker/judge.py" "$@"
