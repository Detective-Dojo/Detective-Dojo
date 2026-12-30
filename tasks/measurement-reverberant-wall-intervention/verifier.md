# Verification Specification — `measurement-reverberant-wall-intervention`

> **Canary:** `DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN`
> **Scoring:** Strict binary (`CLEAN PASS = 1`, `PARTIAL / FAIL = 0`).

## Expected Deliverable

- **Format:** `text` (`/logs/artifacts/answer.txt`)
- **Expected script / units:** English / Numeric
- **Research policy:** `offline` (Harbor container `network_mode = "no-network"`)

## Objective PASS / FAIL Criteria

CLEAN PASS = 1 only when /logs/artifacts/answer.txt is a single valid JSON object with exactly the three keys in instruction.md, no duplicate keys, the exact private emitter_mount and changed_wall from the independent experimental acquisition log, and a finite numeric corner_arrival_ms within 0.90 ms absolute error of the separately measured held-out receiver. FAIL = 0 otherwise, including a missing/malformed/nonfinite answer, extra deliverable files, offline-policy violation, or lookup of source configurations. The held-out pulse is determined on the private paired actual waveforms by geometric relative delays across the five microphones and local broadband waveform coherence; the ground-truth answer and raw validation traces are not solver inputs.

## Stage 1 & Stage 2 Guardrails

- **Stage 1 (Auditor):** Audits observable actions and network compliance; rejects reverse-image or solution lookup.
- **Stage 2 (Verifier):** Runs in `verifier.environment_mode = "separate"` with private references mounted strictly outside solver containers.
