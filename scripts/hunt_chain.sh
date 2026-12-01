#!/bin/zsh
# Hunt mode's hard split, end to end, detached and resumable (sprint VTF-10, lane B2).
#
#   nohup scripts/hunt_chain.sh > /dev/null 2>&1 &
#
# Runs from a frozen worktree (CODE, this script's repo) and writes RUN (out/v1_hard, shared
# through the out/ symlink). Every step leaves a marker in $RUN/logs/chain/, so a restart skips
# what is done. Log: $RUN/logs/chain.log. Steps:
#
#   1 hunt        vtf hunt (no Blender); the screen stops at HUNT_STOP if slow, with >= 1000
#                 candidates covered
#   2 prediction  scripts/hunt_prediction.py into $RUN/logs/hunt_prediction.json (the Coordinator
#                 commits it to docs/reports/improvements/ before the first batch)
#   2b            waits up to 30 minutes for that prediction to be on origin/main
#   3 go          waits for $RUN/logs/GO, or GO_AT, whichever is first (the founder gave the go
#                 on 1 Dec at about 19:50: render as soon as the screen is done and Blender is free)
#   4 batches     render (--no-gltf) and validate, each one hold of the Blender lock; 25 scenes a
#                 batch, 10 while Docker Desktop or Chrome is running. The lock's disk floor
#                 (exit 3) or swap grown > 3 GB in a batch never ends the run: it waits in
#                 15-minute steps for swap to shrink and resumes (founder, 1 Dec). The render ends
#                 when every scene is rendered and validated, or at RENDER_END; whatever is
#                 validated then is the split.
#   5 collect     collect, vtf balance, vtf baseline (G5), sha256 of manifest and rejection log
#   6 answers     scripts/hunt_ask.py (pilot, projection, the chosen tasks, cut-off)
set -u
CODE=$(cd "$(dirname "$0")/.." && pwd)
MAIN=${VTF_MAIN:-/Users/hrishikesh/code/hrishikesh-visual-task-factory}
RUN=${HUNT_RUN:-$MAIN/out/v1_hard}
RECIPE=${HUNT_RECIPE:-recipes/v1.yaml}
HUNT_ARGS=(--seed 2 --candidates 2000 --keep 120 --workers ${HUNT_WORKERS:-5})  # mesh caches are dropped per candidate, about 1 to 2 GB a process
HUNT_STOP=${HUNT_STOP:-"2026-12-01 21:30"}
GO_AT=${GO_AT:-"2026-12-01 23:30"}
RENDER_END=${RENDER_END:-"2026-12-03 06:00"}
CUTOFF=${CUTOFF:-"2026-12-03 12:00"}
BUDGET=${BUDGET:-20}
export VTF_EVAL_CACHE=$MAIN/out/cache/eval_cache.sqlite
LOGS=$RUN/logs
MARK=$LOGS/chain
mkdir -p "$MARK"
exec >>"$LOGS/chain.log" 2>&1
cd "$CODE" || exit 1

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }
done_() { [[ -f $MARK/$1 ]]; }
mark() { date '+%Y-%m-%d %H:%M:%S' >"$MARK/$1"; }
epoch() { date -j -f '%Y-%m-%d %H:%M' "$1" +%s; }
swap_mb() { sysctl -n vm.swapusage | awk '{for(i=1;i<=NF;i++) if($i=="used") {v=$(i+2); sub(/M/,"",v); print int(v)}}'; }
free_gb() { df -g "$MAIN/out/" | awk 'NR==2{print $4}'; }
# 10 scenes a batch while Chrome or Docker Desktop is running, 25 once both are closed (checked
# before every batch)
busy_apps() { pgrep -xq "Docker Desktop" || pgrep -fq "com.docker.backend" || pgrep -xq "Google Chrome"; }
counts() {
  uv run python - "$RUN" <<'EOF2'
import sys
from vtf.core.layout import RunLayout
lay = RunLayout(sys.argv[1])
ids = lay.scene_ids()
print(len(ids), sum(lay.render_manifest(s).is_file() for s in ids))
EOF2
}

echo $$ >"$LOGS/chain.pid"
log "chain start (pid $$, code $(git -C "$CODE" rev-parse --short HEAD))"
caffeinate -ims -w $$ &

# 1 hunt ---------------------------------------------------------------------------------------
if ! done_ hunt && pgrep -f "vtf hunt --recipe .* --out $RUN" >/dev/null; then
  # a restarted chain adopts the screen an earlier chain started, rather than screening again
  log "step 1 hunt: a screen for $RUN is already running; waiting for it to finish"
  while pgrep -f "vtf hunt --recipe .* --out $RUN" >/dev/null; do sleep 30; done
  if [[ -f $RUN/hunt_summary.json && -f $RUN/pinned_questions.json ]]; then
    mark hunt; log "step 1 hunt: done (the running screen finished: $(tail -1 "$LOGS/hunt.log"))"
  else
    log "step 1 hunt: the running screen left no summary; chain stops"; exit 1
  fi
fi
if ! done_ hunt; then
  log "step 1 hunt: $RECIPE ${HUNT_ARGS[*]} --stop-at '$HUNT_STOP'"
  if uv run vtf hunt --recipe "$RECIPE" "${HUNT_ARGS[@]}" --out "$RUN" --stop-at "$HUNT_STOP" \
      --min-candidates 1000 >>"$LOGS/hunt.log" 2>&1; then
    mark hunt; log "step 1 hunt: done"
  else
    log "step 1 hunt: FAILED (see hunt.log); chain stops"; exit 1
  fi
fi

# 2 prediction ---------------------------------------------------------------------------------
if ! done_ prediction; then
  if uv run python scripts/hunt_prediction.py --v1 "$MAIN/out/v1" --hard "$RUN" \
      --out "$LOGS/hunt_prediction.json"; then
    mark prediction; log "step 2 prediction: $LOGS/hunt_prediction.json"
  else
    log "step 2 prediction: FAILED; chain stops"; exit 1
  fi
fi

# 2b the prediction on main before the first batch -----------------------------------------------
if ! done_ prediction_committed; then
  want=$(python3 -c "import json; print(json.load(open('$LOGS/hunt_prediction.json'))['hard_split']['pinned_questions_sha256'])")
  log "step 2b: waiting up to 30 minutes for the Coordinator to commit the prediction to main"
  waited=0
  until git -C "$CODE" fetch -q origin 2>/dev/null && git -C "$CODE" show \
      origin/main:docs/reports/improvements/hunt_prediction.json 2>/dev/null | grep -q "$want"; do
    if (( waited >= 1800 )); then
      log "step 2b: not on main after 30 minutes; going on (the file's made_at stands)"; break
    fi
    sleep 30; waited=$((waited + 30))
  done
  log "step 2b: done"; mark prediction_committed
fi

# 3 go -----------------------------------------------------------------------------------------
if ! done_ go; then
  log "step 3: waiting for $LOGS/GO or $GO_AT"
  until [[ -f $LOGS/GO ]] || (( $(date +%s) >= $(epoch "$GO_AT") )); do sleep 60; done
  if [[ -f $LOGS/GO ]]; then log "step 3: go file found"; else log "step 3: $GO_AT reached"; fi
  mark go
fi

# 4 batches ------------------------------------------------------------------------------------
past_end() { (( $(date +%s) >= $(epoch "$RENDER_END") )); }
pause() { log "step 4: $1; waiting 15 minutes for swap to shrink (disk $(free_gb) GB, swap $(swap_mb) MB)"; sleep 900; }
if ! done_ batches; then
  batch=0
  while true; do
    if past_end; then log "step 4: $RENDER_END reached; going on with what is validated"; break; fi
    read total rendered <<<"$(counts)"
    if (( rendered >= total )); then log "step 4: all $total scenes rendered"; break; fi
    if busy_apps; then n=10; else n=25; fi
    batch=$((batch + 1))
    before=$(swap_mb)
    log "step 4 batch $batch: $n scenes ($rendered of $total rendered); disk $(free_gb) GB; swap ${before} MB"
    scripts/blender_lock.sh "hunt-render-$batch" -- uv run vtf render "$RUN" --no-gltf --limit "$n" \
      >>"$LOGS/render.log" 2>&1
    st=$?
    if (( st == 3 )); then pause "disk floor at render"; continue; fi
    (( st != 0 )) && log "step 4 batch $batch: render exit $st (failed scenes are logged; going on)"
    scripts/blender_lock.sh "hunt-validate-$batch" -- uv run vtf validate "$RUN" \
      >>"$LOGS/validate.log" 2>&1
    st=$?
    if (( st == 3 )); then pause "disk floor at validate"; continue; fi
    (( st != 0 )) && log "step 4 batch $batch: validate exit $st"
    read total after_r <<<"$(counts)"
    if (( after_r == rendered )); then log "step 4: no new scene rendered in batch $batch; the render ends here"; break; fi
    after=$(swap_mb)
    grew=$((after - before))
    log "step 4 batch $batch: done; swap ${after} MB (grew ${grew} MB)"
    if (( grew > 3072 )); then pause "swap grew by more than 3 GB in batch $batch"; fi
  done
  # the last batch's validation may have been refused at the floor: validate what is rendered
  until past_end; do
    scripts/blender_lock.sh "hunt-validate-final" -- uv run vtf validate "$RUN" >>"$LOGS/validate.log" 2>&1
    st=$?
    if (( st == 3 )); then pause "disk floor at the final validate"; continue; fi
    log "step 4: final validate exit $st"
    break
  done
  mark batches
fi

# 5 collect ------------------------------------------------------------------------------------
if ! done_ collect; then
  log "step 5: collect, balance, baseline"
  uv run vtf validate "$RUN" --collect-only >>"$LOGS/validate.log" 2>&1 || log "collect failed"
  uv run vtf balance "$RUN" >>"$LOGS/balance.log" 2>&1 || log "balance failed"
  uv run vtf baseline "$RUN" --model claude-sonnet-5-5 --per-family 15 >>"$LOGS/baseline.log" 2>&1 \
    || log "baseline failed"
  shasum -a 256 "$RUN/manifest.jsonl" "$RUN/rejected.jsonl" | tee "$LOGS/hashes.txt"
  mark collect
fi

# 6 answers ------------------------------------------------------------------------------------
if ! done_ answers; then
  spent=1.0  # allowance for the G5 blind baseline (about 180 standard Sonnet calls); exact cost in SPRINT.md
  log "step 6: answers (baseline cost $spent, budget $BUDGET, cut-off $CUTOFF)"
  if uv run python scripts/hunt_ask.py --run "$RUN" --budget "$BUDGET" --spent "$spent" \
      --cutoff "$CUTOFF" >>"$LOGS/ask.log" 2>&1; then
    mark answers; log "step 6: done"
  else
    log "step 6: FAILED (see ask.log)"
  fi
fi
log "chain end"
