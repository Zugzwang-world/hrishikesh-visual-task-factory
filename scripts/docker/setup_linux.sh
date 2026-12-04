#!/usr/bin/env bash
# Set up the Visual Task Factory on Ubuntu 24.04 (x86-64): the Dockerfile runs this, and so can
# anyone starting from their own standard Ubuntu image or machine, from the repository's root:
#
#   bash scripts/docker/setup_linux.sh          # as root (or: sudo -E bash ...)
#   scripts/docker/entrypoint.sh check          # then the judge's check, as in Docker
#
# The same setup as .github/workflows/rerun.yml: its system libraries, the official Blender
# 5.3.0 Linux build checked against the same SHA-256, uv (pinned, checked) with the locked
# dependencies; then the CC0 assets from Poly Haven, so a run needs no network and no key.
#
# Steps (default: all, in this order): system blender uv deps project assets
#   system   apt packages: the rerun workflow's libraries, plus what a bare image lacks
#   blender  Blender 5.3.0 into $BLENDER_DIR (default /opt/blender), SHA-256 checked
#   uv       uv 0.13.1 into $UV_BIN_DIR (default /usr/local/bin), SHA-256 checked
#   deps     uv sync --locked without the workspace packages (the Dockerfile's cached layer)
#   project  uv sync --locked (the vtf and vtf-blender packages, editable)
#   assets   the quick recipe's models and HDRI (must succeed), then the rest of
#            assets/manifest.yaml for the test suite (best effort)
set -euo pipefail

BLENDER_VERSION=5.3.0
BLENDER_SHA256=dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05
BLENDER_FILE="Blender5.3/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
# download.blender.org first, then official mirrors (blender.org's mirror list): it has refused
# GitHub's machines with 403 at times. Every copy must match the same SHA-256, so the bytes are
# the official build's whichever answers.
BLENDER_URLS=(
  "https://download.blender.org/release/${BLENDER_FILE}"
  "https://mirrors.ocf.berkeley.edu/blender/release/${BLENDER_FILE}"
  "https://ftp.nluug.nl/pub/graphics/blender/release/${BLENDER_FILE}"
  "https://mirror.clarkson.edu/blender/release/${BLENDER_FILE}"
)
UV_VERSION=0.13.1
UV_SHA256=eadd9d27c134ab5ac1ffd4473b97a741407f3ea238288f03121fc4deddf90220
UV_URL="https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-x86_64-unknown-linux-gnu.tar.gz"
BLENDER_DIR=${BLENDER_DIR:-/opt/blender}
UV_BIN_DIR=${UV_BIN_DIR:-/usr/local/bin}
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)

# The rerun workflow's list, then what GitHub's runner image has and a bare Ubuntu image lacks.
RERUN_LIBS="libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6 libepoxy0 libgomp1"
BARE_IMAGE="ca-certificates curl xz-utils libx11-6 libxext6 libxinerama1 libxcursor1 libxrandr2 libfontconfig1 libfreetype6 libdbus-1-3 libglib2.0-0t64"

say() { printf '\n== setup: %s\n' "$*"; }
need_root() {
  if [ "$(id -u)" -ne 0 ]; then
    echo "setup: step '$1' needs root (run as root, or: sudo -E bash $0 $1)" >&2
    exit 1
  fi
}

step_system() {
  need_root system
  say "system libraries"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q
  # shellcheck disable=SC2086
  apt-get install -y -q --no-install-recommends $RERUN_LIBS $BARE_IMAGE
  rm -rf /var/lib/apt/lists/*
}

step_blender() {
  say "Blender ${BLENDER_VERSION} (official Linux x64 build) into ${BLENDER_DIR}"
  if [ -x "${BLENDER_DIR}/blender" ]; then
    echo "already there"
  else
    tmp=$(mktemp -d)
    got=""
    for url in "${BLENDER_URLS[@]}"; do
      echo "from ${url}"
      if curl -fL --retry 4 --retry-all-errors --retry-delay 15 -o "$tmp/blender.tar.xz" "$url" \
        && echo "${BLENDER_SHA256}  $tmp/blender.tar.xz" | sha256sum -c -; then
        got=$url
        break
      fi
      echo "failed or did not match the SHA-256; trying the next source"
      rm -f "$tmp/blender.tar.xz"
    done
    [ -n "$got" ] || { echo "Blender ${BLENDER_VERSION}: no source answered with the right file" >&2; exit 1; }
    mkdir -p "$BLENDER_DIR"
    tar -xJf "$tmp/blender.tar.xz" -C "$BLENDER_DIR" --strip-components=1
    rm -rf "$tmp"
  fi
  if ldd "${BLENDER_DIR}/blender" | grep "not found"; then
    echo "setup: Blender is missing the libraries above" >&2
    exit 1
  fi
  "${BLENDER_DIR}/blender" -b --factory-startup --version | head -3
}

step_uv() {
  say "uv ${UV_VERSION} into ${UV_BIN_DIR}"
  if command -v uv >/dev/null && uv --version | grep -q "^uv ${UV_VERSION}"; then
    echo "already there"
    return
  fi
  tmp=$(mktemp -d)
  curl -fL --retry 3 -o "$tmp/uv.tar.gz" "$UV_URL"
  echo "${UV_SHA256}  $tmp/uv.tar.gz" | sha256sum -c -
  tar -xzf "$tmp/uv.tar.gz" -C "$tmp"
  install -m 0755 "$tmp"/uv-x86_64-unknown-linux-gnu/uv "$tmp"/uv-x86_64-unknown-linux-gnu/uvx "$UV_BIN_DIR"/
  rm -rf "$tmp"
  uv --version
}

step_deps() {
  say "locked dependencies (uv sync --locked --no-install-workspace)"
  cd "$ROOT"
  uv sync --locked --no-install-workspace
}

step_project() {
  say "the workspace (uv sync --locked)"
  cd "$ROOT"
  uv sync --locked
  .venv/bin/vtf --help >/dev/null
  echo "vtf installed: $ROOT/.venv/bin/vtf"
}

step_assets() {
  cd "$ROOT"
  say "the quick recipe's CC0 assets (Poly Haven)"
  for attempt in 1 2 3; do  # a fetch resumes: only what is still missing is fetched again
    if .venv/bin/python - <<'PY'
from vtf.quickstart import DEFAULT_RECIPE, fetch_assets, missing_assets, required_assets

models, hdris = required_assets(DEFAULT_RECIPE)
fetch_assets(models, hdris, print)
left = missing_assets(models, hdris)
if left:
    raise SystemExit(f"setup: still missing {left}")
print(f"quick recipe: {len(models)} models and {len(hdris)} HDRI cached")
PY
    then break; fi
    [ "$attempt" -lt 3 ] || { echo "setup: the quick recipe's assets did not download" >&2; exit 1; }
    echo "setup: asset fetch failed (attempt $attempt of 3); retrying in 30 s"
    sleep 30
  done
  say "the rest of assets/manifest.yaml, for the test suite (best effort)"
  .venv/bin/python assets/fetch_manifest.py || echo "setup: some optional assets did not download; the tests that need them will say so"
  du -sh assets/cache
}

steps=("$@")
if [ ${#steps[@]} -eq 0 ]; then
  steps=(system blender uv deps project assets)
fi
for s in "${steps[@]}"; do
  case "$s" in
    system|blender|uv|deps|project|assets) "step_$s" ;;
    *) echo "setup: unknown step '$s' (system blender uv deps project assets)" >&2; exit 2 ;;
  esac
done
if [ -z "${VTF_BLENDER:-}" ]; then
  echo
  echo "setup: done. Point vtf at Blender with: export VTF_BLENDER=${BLENDER_DIR}/blender"
fi
