#!/bin/bash
# Verifier: score /app/answer.json with VTF's own scorer (vendored under /tests/vtf) and write
# the reward. A 0 is written first, so a crash can never leave the trial without a reward.
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python3 /tests/check.py
