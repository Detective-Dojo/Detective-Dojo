# Verification Specification — `reconstruction-ancient-mechanical-manuscript-pagination`

> **Canary:** `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN`
> **Scoring:** Strict binary (`CLEAN PASS = 1`, `PARTIAL / FAIL = 0`).

## Expected Deliverable

- **Format:** `text` (`/logs/artifacts/answer.txt`)
- **Expected script / units:** One strict JSON object with page_order and window_starts (all 20 required window keys).
- **Research policy:** `offline` (Harbor container `network_mode = "no-network"`)

## Objective PASS / FAIL Criteria

Stage 1: audited offline use of supplied actual manuscript material only, no external archive or source catalogue. Stage 2: strict UTF-8 JSON, exactly page_order (permutation of the six P IDs in true order) and window_starts (object mapping each of the exact 20 anonymous three-line-window stems to the exact first original continuous R id). Missing/extra IDs, duplicate keys, repeated R ids, invalid JSON, any wrong ordering or alignment, or stage 1 violation receive 0. The independent authority is the original scholar-edited line sequence and line region facsimile zones; actual damaged regions not included in the tested window set. Only the complete correct page ordering and window index receive 1.

## Stage 1 & Stage 2 Guardrails

- **Stage 1 (Auditor):** Audits observable actions and network compliance; rejects reverse-image or solution lookup.
- **Stage 2 (Verifier):** Runs in `verifier.environment_mode = "separate"` with private references mounted strictly outside solver containers.
