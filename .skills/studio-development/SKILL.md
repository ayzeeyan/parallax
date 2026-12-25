---
name: studio-development
description: Add a scene or change host commands, settings and tests.
---

Start with `python studio.py list`, `git status -sb` and the setup in README.md.
Use `projects/<slug>/project.json` and `scene.py` for new work. The manifest contract is in docs/PRODUCTION.md. Give each ID a unique lowercase name. Duplicate IDs prevent discovery.

1. Put reusable option parsing in studio.py and project resolution in studio/core.py. Keep bpy in Blender.
2. Include every render-affecting option in settings() before computing the key. Declare shared dependencies via manifest `inputs`. Leave frame subsets out of identity.
3. Pass paths as separate subprocess arguments. Preserve stderr and fail on nonzero exits.
4. Test a subset under `--output "renders/smoke path"`. Change a quality option and confirm a different directory. Restore it and verify reuse.

Run `python -m unittest discover -s tests -v`. Enable PARALLAX_INTEGRATION=1 for worker changes. A new option that changes pixels but leaves the key unchanged risks mixed sequences.
