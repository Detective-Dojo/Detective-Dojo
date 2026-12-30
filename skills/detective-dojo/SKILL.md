---
name: detective-dojo
description: Unified Agent Skill for Detective Dojo — inspect local real-world multimodal clues (video, image, audio, 3D, sensor logs), strip EXIF/GPS/container privacy metadata, scaffold runnable native Harbor tasks, seal private ground truth and authenticity proof locally via dojo vault, validate contracts, upload unpacked media to Hugging Face (Detective-Dojo/community-media) with SHA-256 locks, and open pure-text GitHub Pull Requests. Activate when a user wants to contribute, scrub, validate, hydrate, or run a Detective Dojo task.
---

# Detective Dojo — Agent Skill

This Skill pairs with the zero-dependency `dojo` engine (`uv tool install git+https://github.com/Detective-Dojo/Detective-Dojo`).

## Non-Negotiable Anti-Slop & Authenticity Rules (READ FIRST)
- **Never autonomously bulk-scrape public datasets or mass-generate PRs.** Every task must be human-authored around a genuine real-world physical investigation.
- **Strictly real physical evidence only (`source_type`):**
  - `original_capture` *(strongly preferred)*: video, audio, photo, 3D scan, or sensor recording captured directly by the human contributor.
  - `real_archive` *(accepted with strict proof)*: genuine real-world experimental/scientific/archival recordings under an open license, thoroughly de-identified against lookup/memorization, with independently verifiable ground truth and demonstrated frontier model failure.
  - **Hard reject:** AI-generated or simulated/synthetic media, repackaged internet VQA memes, or brittle `p^N` stacking of many independent trivial sub-questions.
- **Human accountability & Draft-first PRs:** When drafting a PR on behalf of a human, open it with **`dojo submit --draft`** and have the human read `instruction.md`, `verifier.md`, and the PR summary before marking Ready. First-time contributors should open **1 PR** first to verify quality before submitting more (max **3** concurrent open PRs per contributor).

## Storage Invariant
- **GitHub (`Detective-Dojo/Detective-Dojo`)** stores **pure text only**: `task.toml`, `instruction.md`, `verifier.md`, `meta.json`, and `inputs.lock.json` (**zero binary media blobs in Git**).
- **Hugging Face (`Detective-Dojo/community-media`)** stores **unpacked per-task community clue media** (`community/<task-id>/...`), open to public Community PRs (`create_pr=True`) and locked byte-for-byte via `inputs.lock.json` SHA-256 digests.
- **Private Ground Truth & Proof (`dojo vault`)** stays **strictly local** in `dd-private-vault-<task-id>.zip` (only `private_bundle_sha256` enters `meta.json`).

## 5-Step Contribution Workflow

1. **Inspect Clues, Confirm Origin & Scrub Privacy Metadata**
   - Ask the user whether the clues are `original_capture` (personally recorded/filmed/measured) or `real_archive` (open-licensed real scientific/archival measurements). Refuse synthetic/AI-generated media.
   - Run `dojo scrub --check-only <clue_path>` to flag embedded JPEG/PNG EXIF, GPS, or video/audio container tags.
   - Confirm frames and audio have zero unmasked faces, badges, addresses, license plates, or PII; mask visually if needed.
2. **Short Conversational Interview**
   - Infer modalities (`video`, `image`, `audio`, `model`, `toolpath`) and file count. Ask only for missing essentials: EN title, 1-sentence summary, exact solver prompt, strict binary `{0, 1}` verification tolerances, research policy (`offline` / `independent-web` / `independent-web-audited`), deliverable (`text` / `one-image` / `one-image-and-text` / `evidence-alternatives`), observed frontier failure, and contributor handle.
3. **Scaffold & Seal Private Vault (Ground Truth + Authenticity Proof)**
   ```bash
   dojo new <clues> \
     --title "<EN title>" --track <track> --pillar <pillar> \
     --source-type <original_capture|real_archive> \
     --policy <policy> --deliverable <deliverable> \
     --summary "<One-sentence summary>" --instruction "<Full solver prompt>" \
     --verifier "<Strict binary PASS=1 vs FAIL=0 rules>" \
     --author "<Name (@github)>" --scrub --yes

   # Mandatory: seal ground truth + authenticity proof locally (NEVER pushed to Git/HF)
   # - original_capture: attach unstripped raw capture or behind-the-scenes measurement photo via --proof-files
   # - real_archive: attach upstream DOI/record IDs + extraction & physical reference solver scripts via --proof-files
   dojo vault ./tasks/<id> \
     --gt "<exact ground truth>" \
     --gt-files <optional_private_ref_media> \
     --proof-files <raw_capture_or_bts_photo_or_repro_script> \
     --proof-note "<how ground truth was measured or verified>"
   ```
4. **Validate (+ Optional Local Harbor Stress-Test)**
   ```bash
   dojo check ./tasks/<id> --strict-privacy
   dojo run ./tasks/<id>   # optional: test frontier model failure locally
   ```
5. **Submit as Draft First (`--dry-run` → `--draft`)**
   ```bash
   dojo submit ./tasks/<id> --dry-run
   dojo submit ./tasks/<id> --draft
   ```
   Remind the user to review the Draft PR and mark Ready once satisfied. After initial maintainer review, maintainers will provide a private handoff channel on the PR to receive the local `.zip` vault and verify its SHA-256 against `private_bundle_sha256`.
