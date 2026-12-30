---
name: New Native Harbor Task
about: Submit 1 pure-text Native Harbor task (media SHA-256 locked via inputs.lock.json + local dojo vault)
title: "[Task] <track>-<slug>: <short description>"
labels: task-submission
---

## Native Harbor Task Summary
- **Folder:** `tasks/<track>-<slug>/`
- **Track / Pillar:** `<track>` / `<pillar>`
- **Source Type:** `original_capture` *(human-captured physical clues)* / `real_archive` *(open-licensed real scientific/archival measurements)*
- **Modalities & File Count:** e.g., `video (2 files)`
- **Research Policy / Deliverable:** `offline` / `text`
- **One-sentence public summary:**

## Contributor Note (3 Plain Sentences)
1. **How the real-world evidence was captured or sourced:**
2. **How the ground truth was independently measured or verified:**
3. **Why visual glance or single-shot guessing fails (and why this is not a brittle `p^N` stack):**

## Unpacked Media & Private Vault
- [ ] All model-visible clue media uploaded unpacked to `Detective-Dojo/community-media` via `dojo submit` and SHA-256 locked in `inputs.lock.json` (0 binary files committed to Git)
- [ ] Private ground truth + authenticity proof (unstripped raw capture / BTS measurement photo / upstream DOI & verification script) sealed locally via `dojo vault --proof-files` and `private_bundle_sha256` recorded in `meta.json`

## Frontier Self-Test
- **Models tested:**
- **Observed failure mode:**

## Mandatory Checklist (Enforced by `validate-task-pr.yml`)
- [ ] Exactly one task folder under `tasks/` with pure text files (`task.toml`, `instruction.md`, `verifier.md`, `meta.json`, `inputs.lock.json`)
- [ ] `task.toml` conforms to Harbor `schema_version = "1.4"` (`verifier.environment_mode = "separate"`, `network_mode = "no-network"`)
- [ ] `instruction.md` includes `/app/inputs/` and `/logs/artifacts/` and leaks no archive IDs or ground truth
- [ ] `verifier.md` specifies objective strict binary `{0, 1}` rules
- [ ] Privacy verified (`dojo scrub` + frame-by-frame PII inspection), canary intact, and human-reviewed (if agent-drafted, opened as Draft first)
