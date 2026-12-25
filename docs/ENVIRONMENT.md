# Audited environment · 25 December 2026

Local snapshot at C:\Users\Izyan\Projects\parallax. Values come from CIM, Windows processor feature flags, executable queries, Blender enumeration and local jobs. Free resources vary.

| Component | Observed |
|---|---|
| System | ASUSTeK ASUS Vivobook S 14 S3407CA_S3407CA, Windows 11 Home Single Language x64, 10.0.26300 |
| CPU | Intel Core Ultra 7 255H, 16 cores / 16 logical processors. Windows reports AVX and AVX2 available, AVX-512F unavailable |
| RAM | 16 GiB installed, one module reporting speed 5600, 15.44 GiB OS-visible, 5.19 GiB free initially |
| Disk C | 1,022,090,350,592 bytes total, 505,719,136,256 free (471 GiB) |
| Display adapter | Intel(R) Graphics only, driver 32.0.101.9150. No dedicated NVIDIA or AMD device enumerated |
| Blender | 5.3.1, build 6dba84d904e6 dated 2026-12-08, Windows x64, bundled CPython 3.13.13 MSC 1944. Cycles, OCIO, OpenEXR and CPU compositor compiled in |
| Python host | `py -0p` showed one registered install, CPython 3.14.7 x64 MSC 1944. pip 26.3, uv 0.13.9, Pillow 12.3.0 already installed |
| Video | FFmpeg and FFprobe 9.0.1-essentials_build-www.gyan.dev, via WinGet links. zscale and ssim present |
| Development | Git 2.56.1.windows.1, PowerShell 7.7.1, WinGet 1.30.320, CMake 4.5.0-rc2, Node v24.20.0, npm 11.19.0. pnpm, yarn, code and magick absent from PATH. Ruff 0.17.8 run through uvx for development only |

## Discovery and setup

The host uses `%LOCALAPPDATA%\Programs\Python\Python314\python.exe`. FFmpeg tools resolve under `%LOCALAPPDATA%\Microsoft\WinGet\Links`. Blender was installed outside PATH at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`. Bundled Python lives under `5.3\python\bin` there. No system edits or driver updates were needed.

To override a tool in the current PowerShell session set `$env:PARALLAX_BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'` or set `PARALLAX_FFMPEG` and `PARALLAX_FFPROBE` to full executable paths. Invalid overrides fail explicitly. Otherwise PATH wins, then standard Program Files discovery for Blender. Run `python studio.py doctor`. See README.md for a fresh setup.

## Actual acceleration

- Blender reported CPU and ONEAPI devices. With the CPU device disabled the Intel GPU rendered a small startup scene, the study, a 72-frame sequence and production stills. Initial smoke test device update took 10.60 s. Later jobs benefited from driver caches. The [Blender 5.3 System manual](https://docs.blender.org/manual/en/5.3/editors/preferences/system.html) covers oneAPI selection. [Cycles build notes](https://developer.blender.org/docs/handbook/building_blender/cycles_gpu_binaries/) give platform context. The exact Windows adapter name is retained here.
- Cycles CPU rendered the study and recovery test. Headless EEVEE also worked. Missing CUDA/HIP library diagnostics during discovery did not prevent either path. CUDA, OptiX and HIP rendering are unavailable with the observed hardware. No discrete VRAM budget assumed.
- Local `config/local.json` contains `{"device":"oneapi"}`. For pressure or device errors use `--device cpu` consistently. Recheck after Blender or driver changes. Use one active worker. Master at 2160×3840 remains unmeasured. See [measurements](BENCHMARKS.md).
- [Intel's 255H specification](https://www.intel.com/content/www/us/en/products/sku/241751/intel-core-ultra-7-processor-255h-24m-cache-up-to-5-10-ghz/specifications.html) lists Quick Sync. FFmpeg actually encoded H.264 QSV on synthetic frames and the full PNG sequence. This media capability is independent of Cycles compute support.

`ffmpeg -hide_banner -hwaccels` listed cuda, vaapi, dxva2, qsv, d3d11va, d3d12va and amf. `ffmpeg -hide_banner -encoders` listed libx264, libx264rgb, libx265, libaom-av1, libvpx/VP9, FFV1, ProRes, PNG, EXR, and H.264/HEVC/AV1 backends including QSV, NVENC, AMF, D3D12VA, MF and VAAPI. QSV also listed MJPEG, MPEG-2 and VP9. Only libx264 and h264_qsv were exercised for delivery. Build listings alone do not establish runtime support.
