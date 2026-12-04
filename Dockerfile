# check=skip=FromPlatformFlagConstDisallowed

# The platform is pinned on purpose (Blender's official Linux x64 build), so the build check that
# warns about a constant --platform is skipped (the directive above).
#
# The Visual Task Factory in one image: the official Blender 5.3.0 Linux build (SHA-256 checked),
# the locked Python environment and the quick recipe's CC0 assets, so a run needs no network and
# no API key. The setup is .github/workflows/rerun.yml's, in scripts/docker/setup_linux.sh.
#
#   docker build -t vtf .
#   docker run --rm vtf                               # the judge's check: one PASS or FAIL
#   docker run --rm -v "$PWD/out:/vtf/out" vtf        # the same, keeping the results in ./out/docker/
#   docker run --rm vtf full                          # the README quickstart (7 scenes), about 50 min
#   docker run --rm vtf help                          # every mode
#
# On Apple Silicon this linux/amd64 image runs emulated, several times slower.
FROM --platform=linux/amd64 ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    BLENDER_DIR=/opt/blender \
    VTF_BLENDER=/opt/blender/blender \
    UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1

WORKDIR /vtf

# System libraries, Blender and uv: the slow layer, rebuilt only when the setup script changes.
COPY scripts/docker/setup_linux.sh scripts/docker/setup_linux.sh
RUN bash scripts/docker/setup_linux.sh system blender uv

# The locked dependencies, rebuilt only when the lock changes.
COPY pyproject.toml uv.lock .python-version README.md ./
COPY packages/vtf/pyproject.toml packages/vtf/pyproject.toml
COPY packages/vtf-blender/pyproject.toml packages/vtf-blender/pyproject.toml
RUN bash scripts/docker/setup_linux.sh deps

# The code, the workspace packages and the CC0 assets.
COPY . .
RUN bash scripts/docker/setup_linux.sh project assets

# At run time: no uv, no network. The commit is passed by the workflow (--build-arg).
ARG VTF_COMMIT=unknown
ENV UV_OFFLINE=1 \
    HF_HUB_OFFLINE=1 \
    PATH=/vtf/.venv/bin:$PATH \
    VTF_COMMIT=$VTF_COMMIT
ENTRYPOINT ["/vtf/scripts/docker/entrypoint.sh"]
CMD ["check"]
