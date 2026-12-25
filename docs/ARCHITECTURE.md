# Architecture and decisions

## Small production boundary

`studio.py` parses commands. `studio/core.py` resolves manifests, tools, selection and render identity. It launches Blender with argument arrays, factory startup and [Python exception exit code 7](https://docs.blender.org/manual/en/5.3/advanced/command_line/arguments.html). The worker `studio/blender.py` configures the installed API and invokes the production's builder. Blender owns geometry, shader nodes, lights, animation and optional compositor work. The study uses direct mesh generation and keyframes. [GeometryNodeTree](https://docs.blender.org/api/5.3/bpy.types.GeometryNodeTree.html) is available for future procedural networks. No web runtime, third-party scene library or GUI is required.

Each invocation writes a job plan, log and, on success, timing JSON. The worker announces finished temporary PNGs on stdout. The host checks order, dimensions and PNG integrity, decodes the image, hashes bytes, atomically replaces the final PNG then writes a sidecar. A missing or mismatched sidecar requires a rerender. A zero exit without completion and the expected frame count is a failure. Do not run two writers for one job.

The key covers manifest, production Python files, declared inputs, worker bytes, Blender version/build information, resolved profile, device, variant, seed and timing. It excludes output location and selected frame subset. Asset changes outside the declared inputs, external environment variables and driver changes cannot be inferred. Use a fresh output root for driver comparisons. Seeds and frame times are reproducible. Floating point differences, denoising and PNG timestamps can change file bytes across runs.

## Color and review

Phase 0C keeps the original Blender worker bytes intact. When a prefilter or adaptive option is active, the hashed scene adapter in `studio/tune.py` loads the builder and applies the requested Cycles sampling settings. The original builder still owns light paths and art direction. Export scaling and graphics are downstream of frame identity. A content digest distinguishes overlay revisions. Forecasts use only validated frames and job overhead from matching records. The glTF, Three.js and Rust prototypes in `tools/phase00c/` are separate experiments without production recovery or general scene support.

Blender 5.3's installed OCIO configuration exposes Standard, Khronos PBR Neutral, AgX, Filmic and ACES views among others. The study uses AgX Medium High Contrast on sRGB for controlled highlights and a stronger midtone separation. Compare PBR Neutral for future color-critical products. See [Blender displays and views](https://docs.blender.org/manual/en/5.3/render/color_management/displays_views.html).

The worker writes 16-bit RGB PNG after the view transform. This is a lossless record of displayed values. It cannot recover scene-linear highlights. A half-float OpenEXR smoke render succeeded. For future compositing, preserve linear passes in EXR and convert through the appropriate Blender view once before SDR encoding. The CLI currently accepts PNG sequences for export. No EXR-to-display automation or HDR delivery was verified.

`studio/media.py` uses [image2](https://ffmpeg.org/ffmpeg-formats.html#image2-1) with explicit input rate, starting frame and count. [zscale](https://ffmpeg.org/ffmpeg-filters.html#zscale) maps full sRGB RGB to BT.709 transfer, primaries, matrix and limited YUV with dithering for 8-bit 4:2:0. H.264 MP4 uses faststart and explicit tags per [YouTube SDR guidance](https://support.google.com/youtube/answer/1722171?hl=en). A temporary MP4 must pass [FFprobe](https://ffmpeg.org/ffprobe.html) checks before replacement. Video review reverses the transfer and range into sRGB. Pillow provides 8-bit working previews. Sequence stills are copied at their original precision. Display calibration and platform transcoding remain external.

## Prism

`studio/prism_export.py` runs a production's builder in Blender once and writes a bundle with evaluated meshes, per-frame transforms, materials, lights, cameras, a baked world and the view transform as a lookup table. `studio/prism/` is a Rust program using [wgpu](https://docs.rs/wgpu/30.0.2/wgpu/) compute shaders with Vulkan ray queries. It loads the OpenImageDenoise library that ships with Blender. The host in `studio/prism.py` compiles it on demand. Jobs, stamps, resume, validation and export are the same as for Blender.

The frame key adds the renderer source and bundle identity. The bundle key covers the production, exporter, timing, size and variant, so sampling and shader changes skip Blender. WebGL has no ray tracing API. The measured cost of a shader BVH is in the [Phase 0D report](../reports/PHASE-00D-REPORT.md). The wgpu ray query feature is marked experimental upstream, so versions are pinned in `Cargo.lock`.

## Shared context

[Codex discovery](https://developers.openai.com/codex/guides/agents-md/) and [Claude Code memory](https://code.claude.com/docs/en/memory) inform the single shared instruction file and Windows-friendly import. Manual reading works without discovery. The [Opus 5.6 guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6) and [Sonnet 5.6 guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6) informed explicit visual expectations, clear stopping conditions and bounded research. No model settings are stored here. Cross-client automatic import was not tested.
