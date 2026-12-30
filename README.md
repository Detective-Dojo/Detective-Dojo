<a href="https://detective-dojo.github.io/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.webp" />
    <img src="./assets/hero-light.webp" alt="Detective Dojo — Real-World Multimodal Agent Benchmark" width="100%" />
  </picture>
</a>

<p align="center">
  <a href="https://detective-dojo.github.io/">Website</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/#cases">78 Visual Cases</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/#practice">Try Case 00</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/watch/">Teaser V8</a> &nbsp;·&nbsp;
  <a href="https://detective-dojo.github.io/submit/">Contribute</a> &nbsp;·&nbsp;
  <a href="https://huggingface.co/Detective-Dojo">Hugging Face</a> &nbsp;·&nbsp;
  <a href="./README.zh-CN.md"><strong>简体中文</strong></a>
</p>

---

**Detective Dojo** is a real-world multimodal agent benchmark spanning **78 cases** across **6 tracks** and **5 modalities** (37 video · 24 image · 13 audio · 3 3D/toolpath · 1 image+audio; 56 offline · 22 audited web-enabled). Solvers run inside isolated **Harbor** Linux containers—writing Python, FFmpeg, OpenCV, signal-processing, and geometry code to crack physical mysteries—and are scored strictly binary (`CLEAN PASS = 1`, `FAIL = 0`) by a two-stage separate verifier.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/architecture-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/architecture-light.webp" />
    <img src="./assets/architecture-light.webp" alt="Detective Dojo Unified Architecture: GitHub Task Tree, Unpacked Hugging Face Media, and Harbor Sandbox" width="100%" />
  </picture>
</p>

## Contribute with Agent Skill

Install our cross-agent Skill once for **Claude Code**, **Codex**, **Antigravity**, **Cursor**, or **Gemini CLI**:

```sh
npx skills add Detective-Dojo/Detective-Dojo
```

Then tell your agent:

> *"Use `detective-dojo` to inspect `./my_clues/`, scrub EXIF/GPS metadata, scaffold a native Harbor task, and open a PR."*

### Companion CLI (`dojo`)

Prefer running the underlying zero-dependency engine directly (Python 3.11+, instant Rust `uv_build`)?

```sh
uv tool install git+https://github.com/Detective-Dojo/Detective-Dojo

# Scrub EXIF/GPS -> scaffold Harbor folder -> validate -> upload unpacked media to HF PR & open GitHub PR
dojo new ./my_clues --scrub
dojo check ./tasks/<task-id> --strict-privacy
dojo submit ./tasks/<task-id>
```

## Benchmark Overview (`78 Cases`)

Browse all 78 anonymized cases (`#01`–`#78`) with full-duration video/audio previews on [**detective-dojo.github.io/#cases**](https://detective-dojo.github.io/#cases), or inspect [`tasks/EXAMPLE-acoustic-watch-rate/`](tasks/EXAMPLE-acoustic-watch-rate/) for a complete community task template.

| Track | Cases | Modalities | Frontier Focus |
| :--- | :---: | :--- | :--- |
| **Language & transcription** | 16 | Video · Audio · Image | Obscured, silent, low-SNR, or out-of-frame speech & text |
| **Sequences & events** | 16 | Video · Audio | Multi-step physical state tracking under occlusion |
| **Spatial inference** | 13 | Image · 3D `.glb` · Toolpath/IMU · Audio+Image | 3D geometry, geolocation, kinematics, multi-sensor alignment |
| **Reconstruction** | 13 | Image · Video *(incl. image outputs)* | Optical unwrapping, deconvolution, visual reassembly |
| **Measurement** | 11 | Audio · Video · Image | Quantitative physical, acoustic, and timing estimation |
| **Identification** | 9 | Video · Audio · Image | Cross-modal recognition without direct labels or sound |

## Storage, Provenance & Integrity

- **Zero binary blobs in Git:** Community PRs under [`tasks/`](tasks/) commit pure text only (`task.toml`, `instruction.md`, `verifier.md`, `meta.json`, `inputs.lock.json`). Raw clue media uploads unpacked to [**`Detective-Dojo/community-media`**](https://huggingface.co/datasets/Detective-Dojo/community-media) via Community PR and locks via SHA-256.
- **Real physical evidence & private proof vault:** We welcome human-captured physical mysteries (`original_capture`, strongly preferred) and verified open-licensed scientific/archival measurements (`real_archive`, strict proof & single-source cap)—no synthetic/AI-generated media or brittle `p^N` stacking. `dojo scrub` strips EXIF/GPS tags; `dojo vault --proof-files` seals ground truth and authenticity proof locally (`private_bundle_sha256` only; handed off privately after initial review).
- **Candidate pool & fixed denominator:** Every task carries `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN` (max 3 concurrent open PRs/author; agent-drafted PRs open as Draft first). Official `DD78` stays frozen at 78 cases; reviewed community PRs enter the open `candidate` pool, and final inclusion in official releases (`v1.1+`) earns benchmark credit and co-authorship consideration.

See [`TASK_DESIGN.md`](TASK_DESIGN.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full specification.

## Citation

```bibtex
@misc{detectivedojo2026,
  title  = {Detective Dojo: A Real-World Multimodal Reasoning Benchmark},
  author = {Detective Dojo Team},
  year   = {2026},
  url    = {https://detective-dojo.github.io/}
}
```
