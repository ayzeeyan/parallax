---
name: multi-model-collaboration
description: Coordinate edits, independent benchmark work and concise handoffs on main.
---

Read AGENTS.md, docs/PROJECT-STATE.md and the current assignment. Check `git status -sb`. Claim only the files needed and preserve edits outside that scope. On shared files inspect the diff again before staging. Avoid simultaneous edits to the same implementation.

During benchmark 001 use only the common BRIEF.md, shared tools and your own workspace. Never open peer source, images or results during independent work. Record shared changes, version and affected capabilities in project state for equivalent access. Keep identity out of visible work.

After all three submissions are complete the coordinator may run `python tools/collect_submissions.py`. Confirm five stills and one clip per anonymous folder. Check for identifying details and hold back the key and source until scoring. Existing blind packages are protected against overwrite.

Review `git diff --cached --check` and staged paths. Use your own subject prefix. Leave concise reproduction commands, verified results, unresolved issues and next scope. Keep model settings external.
