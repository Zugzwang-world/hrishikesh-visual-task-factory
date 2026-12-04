#!/bin/bash
# Wait until a job of a GitHub Actions run has completed (or the run has), then print its steps.
#   bash scripts/docker/wait_job.sh RUN_ID JOB_NAME [MAX_MINUTES]
RUN=$1
JOB=$2
MAX=${3:-540}
REPO=Zugzwang-world/hrishikesh-visual-task-factory
end=$(( $(date +%s) + MAX * 60 ))
while [ "$(date +%s)" -lt "$end" ]; do
  st=$(gh api "repos/$REPO/actions/runs/$RUN/jobs" --jq ".jobs[] | select(.name==\"$JOB\") | .status" 2>/dev/null)
  [ "$st" = "completed" ] && break
  sleep 30
done
gh api "repos/$REPO/actions/runs/$RUN/jobs" --jq ".jobs[] | select(.name==\"$JOB\") | \"\(.name): \(.status)/\(.conclusion) \" + ([.steps[] | \"\(.name)=\(.conclusion)\"] | join(\" | \"))"
