# Harbor export

Twelve frozen v1 tasks, one per question family, packaged as Harbor task folders (Harbor 0.25, task schema 1.4). Track 2 does not ask for this; it shows our tasks run in the harness Track 1 uses.

- `tasks/<family>-<task_id>/`: one Harbor task each. The agent's container holds the picture at `/app/image.png`; the agent writes `{"answer": ...}` to `/app/answer.json`; Harbor copies that file into the verifier's own container, where VTF's scorer (vendored, byte for byte) writes the reward.
- `index.json`: which tasks, how they were picked, and the vendored files' hashes.
- `check_rewards.py`: reads a Harbor job folder and checks that every task scored what it should.

Rebuild the folders from the frozen run (never writes into `out/v1`):

```bash
uv run python scripts/harbor_export.py           # reads out/v1, writes harbor/tasks/ and harbor/index.json
uv run python scripts/harbor_export.py --check   # a fresh export must match byte for byte
```

Run them (needs Docker; `pip install "harbor==0.25.*"`):

```bash
harbor run -p harbor/tasks -a nop -y       # an agent that does nothing: every task scores 0.0
harbor run -p harbor/tasks -a oracle -y    # the reference solution: every task scores 1.0
```

The proof on a GitHub machine is `.github/workflows/harbor.yml`; the results are in [docs/reports/harbor.md](../docs/reports/harbor.md).
