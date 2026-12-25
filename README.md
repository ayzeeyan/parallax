# Parallax

An independent studio for original vertical educational animation. Phase 0A ships a procedural Blender study, a Python CLI, recoverable renders and checked SDR video delivery. The [phase report](reports/PHASE-00A-REPORT.md) lists local media. Generated work stays outside Git.

## Start on Windows

The audited laptop already has the required software. From the repository root run the following in PowerShell.

```powershell
python studio.py doctor
python studio.py list
python studio.py render 000 --resume
python studio.py inspect 000 --safe
python studio.py export 000
```

For a fresh machine install [Python](https://www.python.org/downloads/) 3.14 x64, [Blender](https://www.blender.org/download/) 5.3.1 and a [Windows FFmpeg build](https://ffmpeg.org/download.html) with FFprobe, zscale and libx264. See [environment](docs/ENVIRONMENT.md) for exact versions and executable overrides. An isolated host setup uses the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py doctor
```

Use that interpreter in place of `python` if the environment is inactive. Blender runs its own bundled Python. CPU is the portable default. This laptop selects oneAPI through ignored `config/local.json`.

## Continue

- Read [shared instructions](AGENTS.md), [current state](docs/PROJECT-STATE.md) and the relevant [skills](.skills/INDEX.md).
- Use the [production guide](docs/PRODUCTION.md) for commands and tests, [architecture](docs/ARCHITECTURE.md) for implementation and [benchmarks](docs/BENCHMARKS.md) to plan render time.
- The [independent optical brief](benchmarks/001-optical-assembly/BRIEF.md) is prepared for a subsequent assignment.
