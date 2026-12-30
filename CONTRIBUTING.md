# Contributing to Detective Dojo (`1 PR = 1 Native Harbor Task`)

Detective Dojo welcomes direct Pull Requests—no pre-PR proposal gate required—under one unified storage & quality contract:

- **GitHub (`Detective-Dojo/Detective-Dojo`)** stores **pure text only** (`task.toml`, `instruction.md`, `verifier.md`, `meta.json`, `inputs.lock.json`) — zero raw media blobs in Git.
- **Hugging Face (`Detective-Dojo/community-media`)** stores **unpacked per-task community clue media** (`community/<task-id>/<file>`), open to public Community PRs and locked via SHA-256 in `inputs.lock.json`.
- **Private Ground Truth & Proof (`dojo vault`)** stays **strictly local** in `dd-private-vault-<task-id>.zip` (only `private_bundle_sha256` enters public `meta.json`).

## Evidence & Anti-Slop Standards

We accept **real-world physical evidence only**—two clear provenance tiers:

1. **`original_capture` *(Strongly Preferred)*** — Photos, videos, audio, 3D scans, or sensor logs captured directly by you in the physical world. Include either the **unstripped raw capture** (original camera EXIF/timestamps) or a quick **behind-the-scenes / measurement setup photo** inside your private `dojo vault --proof-files`.
2. **`real_archive` *(Accepted with Strict Verification Bar)*** — Genuine real-world experimental, scientific, or archival recordings under an open license, **provided that**: (a) license & provenance are cited in `meta.json` (never leaked into `instruction.md`), (b) clues are de-identified against lookup/memorization, (c) your private `vault` includes exact upstream DOI/record IDs plus reproducible extraction & reference verification scripts, and (d) frontier models genuinely fail blind tests. We cap multiple tasks derived from the same archive source.
3. **Not Accepted:** Synthetic/simulated/AI-generated media, low-effort repackaged internet VQA, unverified ground truth, or brittle `p^N` stacking of many independent trivial sub-questions.

## Fast Workflow

### Option A · Agent Skill *(Claude Code · Codex · Antigravity · Cursor)*

```sh
npx skills add Detective-Dojo/Detective-Dojo
```

Ask your agent: *"Use `detective-dojo` to scrub `./my_clues/`, scaffold a native Harbor task, seal my local private vault, and open a Draft PR."*

### Option B · Unified CLI (`dojo`, Python 3.11+ · zero deps)

```sh
uv tool install git+https://github.com/Detective-Dojo/Detective-Dojo

# 1. Strip EXIF/GPS/container metadata & scaffold native Harbor folder
dojo new ./my_clues --source-type original_capture --scrub

# 2. Seal private ground truth + authenticity proof locally (NEVER pushed to Git/HF)
dojo vault ./tasks/<task-id> --gt "<answer>" --proof-files <raw_or_bts_photo_or_repro_script>

# 3. Validate Harbor contract, workspace paths & privacy cleanliness
dojo check ./tasks/<task-id> --strict-privacy

# 4. Upload unpacked media to HF PR, lock SHA-256 & open pure-text GitHub PR (use --draft for agent-drafted PRs)
dojo submit ./tasks/<task-id> --draft
```

## Review Queue, Private Vault Handoff & Attribution

- **Start with 1 PR (Max 3 Open PRs):** First-time contributors should submit **1 task** first to calibrate quality; CI enforces a maximum of **3 concurrent open PRs** per contributor. If a coding agent drafts your PR, open it as **Draft**, verify every line yourself, then mark Ready.
- **Private Vault Handoff:** Never post ground truth or contact emails publicly. Once your PR passes initial public review, maintainers will comment on the PR with a private handoff channel to receive your local `dd-private-vault-<task-id>.zip` and verify its SHA-256 against `private_bundle_sha256`.
- **Candidate Pool & Co-Authorship:** Passing initial review moves a task PR into our open **`candidate`** evaluation pool (**not early-merged into `main`**). Final inclusion, release credit, and paper co-authorship apply to tasks that clear independent Harbor verification and full frontier-model curation for an official versioned release (`v1.1+`). Official `DD78` remains frozen at 78 cases for apples-to-apples comparisons.
