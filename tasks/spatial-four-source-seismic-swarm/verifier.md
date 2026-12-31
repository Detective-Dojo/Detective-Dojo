# Verification Specification — `spatial-four-source-seismic-swarm`

> **Canary:** `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN`
> **Scoring:** Strict binary (`CLEAN PASS = 1`, `PARTIAL / FAIL = 0`).

## Expected Deliverable

- **Format:** `text` (`/logs/artifacts/answer.txt`)
- **Expected script / units:** Strict JSON: two exact keys source_order and labels, all site and marker ids present.
- **Research policy:** `offline` (Harbor container `network_mode = "no-network"`)

## Objective PASS / FAIL Criteria

Stage 1 requires audited offline use of only the supplied waveform and calibration evidence. Private archive or unpermitted external access yields score 0. Stage 2 accepts only a single strict UTF-8 JSON object with exactly source_order and labels, exactly four distinct site IDs Q1–Q4, precisely all 47 marker keys M01–M47 once each, and only the eight event/phase labels A:P through D:S. Site chronology and every marker's association must match the independent analyst-reviewed source event origins and P/S arrival catalogue. A wrong source order, any missing/duplicated/extra key, unsupported value, incorrect event or phase, malformed file, or Stage 1 violation yields 0. Key order irrelevant. Do not expose source absolute chronology or private catalogue identifiers.

## Stage 1 & Stage 2 Guardrails

- **Stage 1 (Auditor):** Audits observable actions and network compliance; rejects reverse-image or solution lookup.
- **Stage 2 (Verifier):** Runs in `verifier.environment_mode = "separate"` with private references mounted strictly outside solver containers.
