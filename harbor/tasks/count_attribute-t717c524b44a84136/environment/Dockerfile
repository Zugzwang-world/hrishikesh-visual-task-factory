# The agent's environment: the task's picture at /app/image.png. The answer key and the
# checker are never in this container (tests/ runs in its own, see tests/Dockerfile).
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app

COPY image.png /app/image.png
