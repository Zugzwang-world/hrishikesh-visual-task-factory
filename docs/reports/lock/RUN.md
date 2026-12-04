# VTF-13 run: lock for submission

The brief: [docs/briefs/VTF-13-submission-lock.md](../../briefs/VTF-13-submission-lock.md). No clock; at most three lanes at once. A "continue" in the morning starts from **Next** below.

## Preflight (5 Dec 2026, 00:3x IST)

- GitHub: logged in as Zugzwang-world (repo and workflow scopes). Vercel: zugzwang-world.
- Docker Desktop and Blender closed (only Docker's privileged helper is resident). Docker never runs on this Mac.
- Film: `out/film/vtf_tour.mp4`, 23,580,847 bytes, SHA-256 `b5964de7643401a9906fc7cf15443f10a61febf84ef1cfad9a1a911d0066b958`.
- Disk: 5.5 GB free at start. Removed 30 old worktrees whose commits are all on main and which held no uncommitted work (branches kept), and pruned uv's unused cache: 12 GB free. Docker Desktop's VM disk (43 GB) is not ours to delete. The Mac quickstart at the lock needs the 20 GB floor; decided there.
- `caffeinate -dimsu` running for the length of the run.
- Signing: ssh key loaded in the agent; commits signed.

## Lanes

| Lane | Branch / worktree | State |
| --- | --- | --- |
| A Docker | | not started |
| B Proof (matrix, mutation) | | not started |
| C Deck | | not started |
| D Site | | not started |
| E Words | Coordinator | not started |
| F Harbor | | not started |

## Log

- 00:3x preflight done; brief saved to docs/briefs/.

## Next

- Dispatch lane A (Docker) first.
