# Detective Dojo · Native Harbor Task Design Guide

Every Detective Dojo task is a self-contained **native Harbor multimodal investigation**: raw evidence mounts read-only at `/app/inputs/`, the agent writes and runs tools inside an isolated sandbox, and final deliverables land in `/logs/artifacts/`.

## 1. Unified Storage Architecture (`GitHub Text × HF Unpacked Media`)

```text
tasks/<task-id>/              (GitHub: pure text only, 0 raw media binaries)
├── task.toml                 # Harbor schema_version = "1.4", separate no-network verifier
├── instruction.md            # Solver prompt + /app/inputs/ → /logs/artifacts/ contract
├── verifier.md               # Strict binary {0, 1} tolerances & PASS/FAIL gates
├── meta.json                 # dd-harbor-task-v1 metadata, canary, privacy attestations
└── inputs.lock.json          # SHA-256 + byte size + unpacked HF paths (hydrated by `dojo pull`)
```

Hydrating locally (`dojo pull <task-id>`) materializes verified raw files into the gitignored `tasks/<task-id>/environment/inputs/` directory so `harbor run` works out of the box without bloating Git history.

## 2. Six Tracks & Three Frontier Pillars

| Track (`track`) | Focus | Modalities |
|---|---|---|
| `transcription` | Obscured, silent, low-SNR, or out-of-frame text/speech | Video, audio, image |
| `sequences` | Multi-step physical state tracking under occlusion | Video, audio |
| `spatial` | 3D geometry, geolocation, kinematics, multi-sensor fusion | Image, 3D `.glb`, toolpath/IMU, audio+image |
| `reconstruction` | Optical unwrapping, deconvolution, visual reassembly | Image, video |
| `measurement` | Quantitative physical/acoustic/timing estimation with tolerances | Audio, video, image |
| `identification` | Cross-modal recognition without direct labels or sound | Video, audio, image |

Pillars (`pillar`): `inversion` (Hidden-State Inversion) · `forensics` (Cross-Modal Forensics) · `spatial` (Spatial & Physical Reconstruction).

## 3. Evidence Provenance, Verification & Anti-Slop Guardrails

- **Real physical evidence only (`source_type`):**
  - `original_capture` *(strongly preferred)*: personally filmed, recorded, photographed, or measured physical clues. Include unstripped raw capture or behind-the-scenes measurement photo in your private `dojo vault --proof-files`.
  - `real_archive` *(accepted with strict proof)*: open-licensed real experimental/scientific/archival data, thoroughly de-identified against lookup/memorization, with exact upstream DOI/record IDs and reproducible extraction/reference verification scripts in `dojo vault --proof-files` (single-source count capped).
  - **Rejected:** synthetic/simulated/AI-generated media, low-effort VQA repackaging, or brittle `p^N` stacking of many independent trivial sub-questions.
- **Workspace & deliverables:** read-only inputs at `/app/inputs/` (scrubbed via `dojo scrub`); deliverables at `/logs/artifacts/answer.txt` or `/logs/artifacts/reconstruction.png` / `.jpg`.
- **Two-stage judge:** Stage 1 audits actions and web-search boundaries; Stage 2 runs in `verifier.environment_mode = "separate"` with `network_mode = "no-network"` and private references outside solver containers.
- **Canary & candidate pool:** `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN` must appear in `task.toml`, `verifier.md`, and `meta.json`. Approved community PRs enter the open `candidate` pool (not early-merged to `main`); official release inclusion and co-authorship follow full Harbor blind verification.
