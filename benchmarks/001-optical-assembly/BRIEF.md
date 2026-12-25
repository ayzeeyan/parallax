# 001 · Optical Assembly

## Purpose

Create an original, unbranded premium smartphone camera optical assembly as a cinematic technical visualization. The assembly should communicate optical and mechanical intent while leaving the design, materials, palette, lighting, framing, and movement to each artist.

Make visuals look better. Inspect actual rendered frames at phone and full size and refine weak elements using your own artistic judgment.

Each participant works independently from this brief. Keep submissions private until all three are complete. Do not inspect another participant's source or images during the benchmark. Shared infrastructure changes must be recorded and made available equally.

## Deliverables

Place final deliverables in `exports/001-<participant>/submission/`. Keep procedural source in the matching `benchmarks/001-optical-assembly/<participant>/` workspace. Include all of the following.

- One original detailed optical assembly.
- Three cinematic hero stills.
- One exploded assembly still.
- One macro detail still.
- One vertical animation approximately five seconds long.
- Reproducible procedural source and any required project-local assets.
- A short technical and creative explanation, including rendering measurements.

## Shared technical requirements

- Still images are vertical 9:16, at least 1080 × 1920 pixels.
- The animation is vertical 9:16, five seconds ± one second, at 30 fps, and at least 540 × 960 pixels.
- Use source-controlled procedural code to recreate the scene. Identify external assets and include their license and source. Prefer original assets. Do not use another participant's work.
- Report Blender version, engine, render device, resolution, samples, denoising, render times, animation frame count, and any known limitations.
- Organize and name outputs clearly within the submission folder. Do not include model or participant names, signatures, credits, or identifying watermarks in rendered pixels or media metadata. A collection script can anonymize file names and common metadata, but participants must review their frames for visible identifiers.
- Keep the project reproducible on the shared Parallax environment. Record any required shared infrastructure changes so equivalent access is available to every participant.

## Evaluation

| Criterion | Weight |
| --- | ---: |
| Overall visual impact | 20% |
| Lighting and materials | 20% |
| Cinematography and composition | 15% |
| Geometry and detailing | 15% |
| Animation quality | 10% |
| Artistic originality | 10% |
| Rendering efficiency | 5% |
| Code quality and reproducibility | 5% |

## Handoff

Fill in your reserved manifest (see docs/PRODUCTION.md), preserving its ID. Include exact commands and source revision in your explanation. Submit only the five final sRGB PNG stills and one SDR H.264 MP4 as media, with filenames in viewing order. Include notes separately in Markdown. Record infrastructure changes in docs/PROJECT-STATE.md and arrange access for all three before comparing.

After all three are confirmed complete, a coordinator runs `python tools/collect_submissions.py` from the root. Keep `reports/benchmark-001/private-key.json` private. Check each randomized folder in `reports/benchmark-001/blind/` for completeness and accidental visible or audible identifiers. Collection strips common metadata and makes 8-bit review copies. It cannot verify authorship, rubric compliance or anonymity by itself.

Visual reviewers should receive only the anonymized media package until the blind comparison is complete. Review source and the private identity mapping afterward.
