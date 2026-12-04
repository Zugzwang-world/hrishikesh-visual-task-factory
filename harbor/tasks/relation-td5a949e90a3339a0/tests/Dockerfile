# The verifier's own container (verifier.environment_mode = "separate"): Python and the
# checker, which uses only the standard library. Harbor copies the agent's
# /app/answer.json (task.toml artifacts) here before it runs /tests/test.sh.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app

COPY . /tests/
