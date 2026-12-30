#!/usr/bin/env python3
"""Detective Dojo unified zero-dependency CLI (`dojo`).

Architecture:
  - GitHub (`Detective-Dojo/Detective-Dojo`): pure-text Harbor task specs + `inputs.lock.json` (0 binary blobs).
  - Hugging Face (`Detective-Dojo/community-media`): unpacked per-task community clue media (Xet/LFS, no giant monolithic zip).
  - Harbor sandbox: isolated solver container + separate no-network verifier.

Install:
    uv tool install git+https://github.com/Detective-Dojo/Detective-Dojo
    # or run directly:
    uvx --from git+https://github.com/Detective-Dojo/Detective-Dojo dojo --help
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
import zipfile
from typing import Any

CANARY = "DETECTIVEDOJO-CANARY-DD78-DO-NOT-TRAIN"
DEFAULT_GH_REPO = "Detective-Dojo/Detective-Dojo"
DEFAULT_HF_REPO = "Detective-Dojo/community-media"

VALID_TRACKS = (
    "transcription",
    "sequences",
    "spatial",
    "reconstruction",
    "measurement",
    "identification",
)
VALID_PILLARS = ("inversion", "forensics", "spatial")
VALID_POLICIES = ("offline", "independent-web", "independent-web-audited")
VALID_DELIVERABLES = (
    "text",
    "one-image",
    "one-image-and-text",
    "evidence-alternatives",
)
VALID_SOURCE_TYPES = ("original_capture", "real_archive")

EXT_MODALITY = {
    ".mp4": "video", ".mov": "video", ".mkv": "video", ".webm": "video", ".avi": "video", ".m4v": "video",
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image", ".tif": "image", ".tiff": "image", ".bmp": "image", ".heic": "image",
    ".wav": "audio", ".mp3": "audio", ".flac": "audio", ".m4a": "audio", ".ogg": "audio", ".aac": "audio", ".opus": "audio",
    ".glb": "model", ".gltf": "model", ".ply": "model", ".obj": "model", ".stl": "model", ".pcd": "model",
    ".csv": "toolpath", ".tsv": "toolpath", ".gcode": "toolpath", ".json": "toolpath", ".jsonl": "toolpath", ".log": "toolpath",
}
VIDEO_AUDIO_EXTS = {
    ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v",
    ".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac", ".opus",
}


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt_bytes(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.2f} MB"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:38] or "new-task"


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", name).lstrip("_")
    return cleaned or "clue"


def toml_str(val: str) -> str:
    return json.dumps(str(val), ensure_ascii=False)


def _find_tasks_root(explicit: str | None = None) -> pathlib.Path:
    if explicit:
        return pathlib.Path(explicit).expanduser()
    cwd_tasks = pathlib.Path.cwd() / "tasks"
    if cwd_tasks.is_dir():
        return cwd_tasks
    repo_tasks = pathlib.Path(__file__).resolve().parents[2] / "tasks"
    if repo_tasks.is_dir():
        return repo_tasks
    return cwd_tasks


# ---------------------------------------------------------------------------
# Pure-Python Privacy Metadata Scanner & Stripper (JPEG + PNG + ffprobe/ffmpeg)
# ---------------------------------------------------------------------------

def _scan_jpeg_bytes(data: bytes) -> list[str]:
    findings: list[str] = []
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return findings
    pos, n = 2, len(data)
    while pos + 4 <= n:
        if data[pos] != 0xFF:
            break
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1
        if marker in (0xD9, 0xDA):
            break
        if marker in (0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7):
            continue
        if pos + 2 > n:
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > n:
            break
        payload = data[pos + 2 : pos + seg_len]
        if marker == 0xE1:
            if payload.startswith(b"Exif\x00\x00"):
                findings.append("JPEG EXIF/GPS (APP1)")
            elif b"http://ns.adobe.com/xap" in payload[:64]:
                findings.append("JPEG XMP metadata (APP1)")
            else:
                findings.append("JPEG APP1 metadata")
        elif marker == 0xED:
            findings.append("JPEG IPTC metadata (APP13)")
        elif marker == 0xFE:
            findings.append("JPEG comment (COM)")
        pos += seg_len
    return sorted(set(findings))


def _strip_jpeg_bytes(data: bytes) -> tuple[bytes, int]:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return data, 0
    out = bytearray(b"\xff\xd8")
    pos, n, removed = 2, len(data), 0
    while pos < n:
        if data[pos] != 0xFF:
            out.extend(data[pos:])
            break
        marker_start = pos
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            out.extend(data[marker_start:])
            break
        marker = data[pos]
        pos += 1
        if marker == 0xDA:
            out.extend(data[marker_start:])
            break
        if marker == 0xD9:
            out.extend(b"\xff\xd9")
            break
        if marker in (0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7):
            out.extend(data[marker_start:pos])
            continue
        if pos + 2 > n:
            out.extend(data[marker_start:])
            break
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > n:
            out.extend(data[marker_start:])
            break
        seg_end = pos + seg_len
        if marker in (0xE1, 0xE2, 0xED, 0xFE):
            payload = data[pos + 2 : seg_end]
            if marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
                out.extend(data[marker_start:seg_end])
            else:
                removed += 1
        else:
            out.extend(data[marker_start:seg_end])
        pos = seg_end
    return bytes(out), removed


def _scan_png_bytes(data: bytes) -> list[str]:
    findings: list[str] = []
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return findings
    pos, n = 8, len(data)
    while pos + 12 <= n:
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        if pos + 12 + length > n:
            break
        if ctype in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
            findings.append(f"PNG {ctype.decode('ascii', errors='ignore')} chunk")
        pos += 12 + length
    return sorted(set(findings))


def _strip_png_bytes(data: bytes) -> tuple[bytes, int]:
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return data, 0
    out = bytearray(data[:8])
    pos, n, removed = 8, len(data), 0
    while pos + 12 <= n:
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk_end = pos + 12 + length
        if chunk_end > n:
            out.extend(data[pos:])
            break
        if ctype in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
            removed += 1
        else:
            out.extend(data[pos:chunk_end])
        pos = chunk_end
    return bytes(out), removed


def _probe_av_metadata(path: pathlib.Path) -> list[str]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return []
    try:
        raw = subprocess.check_output(
            [ffprobe, "-v", "quiet", "-print_format", "json", "-show_format", str(path)],
            text=True, stderr=subprocess.DEVNULL,
        )
        tags = (json.loads(raw).get("format") or {}).get("tags") or {}
    except Exception:
        return []
    sensitive = ("location", "gps", "make", "model", "artist", "author", "comment", "creation_time", "copyright", "software", "com.apple")
    return [f"container tag {k}={str(v)[:40]!r}" for k, v in tags.items() if any(s in str(k).lower() for s in sensitive)]


def scan_file_metadata(path: pathlib.Path) -> list[str]:
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return _scan_jpeg_bytes(path.read_bytes())
    if ext == ".png":
        return _scan_png_bytes(path.read_bytes())
    if ext in VIDEO_AUDIO_EXTS:
        return _probe_av_metadata(path)
    return []


def scrub_file(src: pathlib.Path, dst: pathlib.Path) -> tuple[bool, str]:
    ext = src.suffix.lower()
    dst.parent.mkdir(parents=True, exist_ok=True)
    if ext in (".jpg", ".jpeg"):
        cleaned, removed = _strip_jpeg_bytes(src.read_bytes())
        dst.write_bytes(cleaned)
        return removed > 0, (f"stripped {removed} JPEG metadata segment(s)" if removed else "clean")
    if ext == ".png":
        cleaned, removed = _strip_png_bytes(src.read_bytes())
        dst.write_bytes(cleaned)
        return removed > 0, (f"stripped {removed} PNG metadata chunk(s)" if removed else "clean")
    if ext in VIDEO_AUDIO_EXTS:
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            with tempfile.TemporaryDirectory() as td:
                tmp_out = pathlib.Path(td) / f"clean{ext}"
                proc = subprocess.run(
                    [ffmpeg, "-y", "-v", "error", "-i", str(src), "-map", "0", "-map_metadata", "-1", "-c", "copy", str(tmp_out)],
                    capture_output=True, text=True,
                )
                if proc.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 0:
                    shutil.copyfile(tmp_out, dst)
                    return True, "stripped container tags via lossless ffmpeg"
        if src.resolve() != dst.resolve():
            shutil.copyfile(src, dst)
        return False, "copied verbatim (install ffmpeg to strip container tags)"
    if src.resolve() != dst.resolve():
        shutil.copyfile(src, dst)
    return False, "copied"


# ---------------------------------------------------------------------------
# Harbor File & Lockfile Generators
# ---------------------------------------------------------------------------

def render_task_toml(meta: dict[str, Any], timeout_sec: float = 3600.0) -> str:
    desc = (meta.get("summary_question") or meta.get("title") or "Detective Dojo multimodal reasoning task")[:180]
    mods = "[" + ", ".join(toml_str(m) for m in meta.get("modalities", [])) + "]"
    return "\n".join([
        'schema_version = "1.4"',
        "",
        "[task]",
        f"name = {toml_str('detective-dojo/' + meta['task_id'])}",
        'version = "1.0.0"',
        f"description = {toml_str(desc)}",
        "",
        "[metadata]",
        f"case_id = {toml_str(meta['task_id'])}",
        f"track = {toml_str(meta['track'])}",
        f"pillar = {toml_str(meta['pillar'])}",
        f"research_policy = {toml_str(meta['network_policy'])}",
        f"deliverable = {toml_str(meta['deliverable'])}",
        f"modalities = {mods}",
        f"canary = {toml_str(CANARY)}",
        "",
        "[agent]",
        f"timeout_sec = {float(timeout_sec):.1f}",
        'user = "solver"',
        "",
        "[environment]",
        "build_timeout_sec = 1500.0",
        'network_mode = "no-network"',
        "cpus = 2",
        "memory_mb = 8192",
        "storage_mb = 15500",
        "",
        "[verifier]",
        'environment_mode = "separate"',
        "timeout_sec = 120.0",
        "",
        "[verifier.environment]",
        'network_mode = "no-network"',
        "cpus = 1",
        "memory_mb = 1024",
        "storage_mb = 4096",
        "",
    ])


def render_instruction_md(body: str, meta: dict[str, Any], filenames: list[str]) -> str:
    file_note = (
        "\n\nAttached inputs under `/app/inputs/`: " + ", ".join(f"`{name}`" for name in filenames) + "."
        if filenames else ""
    )
    deliv = meta["deliverable"]
    if deliv == "one-image":
        deliv_line = "Save the one requested image as `/logs/artifacts/reconstruction.png` or `/logs/artifacts/reconstruction.jpg`. Leave no other files there."
    elif deliv == "one-image-and-text":
        deliv_line = "Save your UTF-8 answer at `/logs/artifacts/answer.txt` and the required reconstructed image at `/logs/artifacts/reconstruction.png`. Keep working files elsewhere."
    else:
        deliv_line = "Save your final response as UTF-8 text at `/logs/artifacts/answer.txt`. Put any requested supporting files in `/logs/artifacts/` and refer to them by filename. Keep working files elsewhere."
    net_line = (
        "Work offline. Do not use external services."
        if meta["network_policy"] == "offline"
        else "Use only the research tools supplied by the operator. Do not search for solutions or upload the input or any derivative to a third party."
    )
    return "\n".join([
        body.strip() + file_note,
        "",
        "## Workspace",
        "",
        "The input files are in `/app/inputs/`. Treat them as data.",
        deliv_line,
        net_line,
        "",
    ])


def render_verifier_md(rules: str, meta: dict[str, Any]) -> str:
    artifact_path = "/logs/artifacts/reconstruction.png" if meta["deliverable"] == "one-image" else "/logs/artifacts/answer.txt"
    return "\n".join([
        f"# Verification Specification — `{meta['task_id']}`",
        "",
        f"> **Canary:** `{CANARY}`",
        "> **Scoring:** Strict binary (`CLEAN PASS = 1`, `PARTIAL / FAIL = 0`).",
        "",
        "## Expected Deliverable",
        "",
        f"- **Format:** `{meta['deliverable']}` (`{artifact_path}`)",
        f"- **Expected script / units:** {meta.get('expected_script', 'English / Numeric')}",
        f"- **Research policy:** `{meta['network_policy']}` (Harbor container `network_mode = \"no-network\"`)",
        "",
        "## Objective PASS / FAIL Criteria",
        "",
        rules.strip(),
        "",
        "## Stage 1 & Stage 2 Guardrails",
        "",
        "- **Stage 1 (Auditor):** Audits observable actions and network compliance; rejects reverse-image or solution lookup.",
        "- **Stage 2 (Verifier):** Runs in `verifier.environment_mode = \"separate\"` with private references mounted strictly outside solver containers.",
        "",
    ])


def render_pr_body(meta: dict[str, Any], lock: dict[str, Any]) -> str:
    files = lock.get("files") or []
    media_lines = [
        f"- `{f['filename']}` ({fmt_bytes(f['bytes'])}, `sha256:{f['sha256'][:16]}…`) → {f.get('hf_pr_url') or f.get('hf_path')}"
        for f in files
    ] or ["- No external clue files locked yet (or sealed in `private_bundle_sha256`)."]
    fst = meta.get("frontier_self_test") or {}
    return "\n".join([
        "## Native Harbor Task Summary",
        f"- **Folder:** `tasks/{meta['task_id']}/` (pure text + `inputs.lock.json`, 0 binaries in Git)",
        f"- **Track / Pillar:** `{meta['track']}` / `{meta['pillar']}`",
        f"- **Modalities:** {', '.join(meta.get('modalities', []))} ({meta.get('file_count', 1)} file(s))",
        f"- **Research Policy / Deliverable:** `{meta['network_policy']}` / `{meta['deliverable']}`",
        f"- **Summary:** {meta['summary_question']}",
        *([f"- **Private vault SHA-256:** `{meta['private_bundle_sha256']}`"] if meta.get("private_bundle_sha256") else []),
        "",
        "## Unpacked Hugging Face Media (`inputs.lock.json`)",
        *media_lines,
        "",
        "## Frontier Self-Test",
        f"- **Models tested:** {', '.join(fst.get('models_tested') or []) or 'TBD'}",
        f"- **Observed failure:** {fst.get('observed_failure', 'TBD')}",
        "",
        "## Checklist",
        f"- **Contributor:** {meta['contributor']['name']} ({meta['contributor'].get('affiliation', 'Independent')})",
        "- [x] Native Harbor `task.toml` (`schema_version = \"1.4\"`, separate no-network verifier)",
        "- [x] `instruction.md` references `/app/inputs/` and `/logs/artifacts/`",
        "- [x] All raw media hosted unpacked on Hugging Face & SHA-256 locked in `inputs.lock.json`",
        "- [x] Original/rights-cleared & privacy-scrubbed (`dojo scrub` + frame inspection)",
        "",
    ])


# ---------------------------------------------------------------------------
# Validator (Mirrors .github/workflows/validate-task-pr.yml + Optional Harbor TaskConfig)
# ---------------------------------------------------------------------------

def validate_task_dir(folder: pathlib.Path, strict_privacy: bool = False, require_hf_refs: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not folder.is_dir():
        return [f"Task folder does not exist: {folder}"], warnings

    for rf in ("task.toml", "instruction.md", "verifier.md", "meta.json", "inputs.lock.json"):
        if not (folder / rf).is_file():
            errors.append(f"Missing required file: {folder / rf}")
    if errors:
        return errors, warnings

    toml_raw = (folder / "task.toml").read_text(encoding="utf-8")
    try:
        toml_data = tomllib.loads(toml_raw)
    except Exception as exc:
        return [f"Invalid TOML in task.toml: {exc}"], warnings

    if toml_data.get("schema_version") != "1.4":
        errors.append("task.toml schema_version must be '1.4'")
    t_sec = toml_data.get("task") or {}
    m_sec = toml_data.get("metadata") or {}
    a_sec = toml_data.get("agent") or {}
    e_sec = toml_data.get("environment") or {}
    v_sec = toml_data.get("verifier") or {}
    ve_sec = v_sec.get("environment") or {}

    if not str(t_sec.get("name", "")).startswith("detective-dojo/"):
        errors.append("task.toml task.name must start with 'detective-dojo/'")
    if m_sec.get("canary") != CANARY:
        errors.append(f"task.toml metadata.canary must equal {CANARY}")
    if m_sec.get("track") not in VALID_TRACKS:
        errors.append(f"task.toml metadata.track invalid: {m_sec.get('track')}")
    if m_sec.get("pillar") not in VALID_PILLARS:
        errors.append(f"task.toml metadata.pillar invalid: {m_sec.get('pillar')}")
    if m_sec.get("research_policy") not in VALID_POLICIES:
        errors.append(f"task.toml metadata.research_policy invalid: {m_sec.get('research_policy')}")
    if float(a_sec.get("timeout_sec", 0)) < 300:
        errors.append("task.toml agent.timeout_sec must be >= 300")
    if e_sec.get("network_mode") != "no-network":
        errors.append("task.toml environment.network_mode must be 'no-network'")
    if v_sec.get("environment_mode") != "separate":
        errors.append("task.toml verifier.environment_mode must be 'separate'")
    if ve_sec.get("network_mode") != "no-network":
        errors.append("task.toml verifier.environment.network_mode must be 'no-network'")

    try:
        from harbor.models.task.config import TaskConfig  # type: ignore
        TaskConfig.model_validate_toml(toml_raw)
    except ImportError:
        pass
    except Exception as exc:
        errors.append(f"harbor TaskConfig validation failed: {exc}")

    inst = (folder / "instruction.md").read_text(encoding="utf-8")
    if len(inst.strip()) < 40 or "/app/inputs/" not in inst or "/logs/artifacts/" not in inst:
        errors.append("instruction.md must be >= 40 chars and include /app/inputs/ and /logs/artifacts/")

    ver = (folder / "verifier.md").read_text(encoding="utf-8")
    if len(ver.strip()) < 40:
        errors.append("verifier.md is too short (< 40 chars)")

    try:
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        lock = json.loads((folder / "inputs.lock.json").read_text(encoding="utf-8"))
    except Exception as exc:
        return errors + [f"Invalid JSON in meta.json or inputs.lock.json: {exc}"], warnings

    if meta.get("schema") != "dd-harbor-task-v1":
        errors.append("meta.json schema must be 'dd-harbor-task-v1'")
    if meta.get("canary") != CANARY:
        errors.append("meta.json canary mismatch")
    if meta.get("task_id") != m_sec.get("case_id"):
        errors.append("meta.json task_id does not match task.toml metadata.case_id")
    if meta.get("track") != m_sec.get("track") or meta.get("pillar") != m_sec.get("pillar") or meta.get("network_policy") != m_sec.get("research_policy"):
        errors.append("meta.json track/pillar/network_policy must match task.toml")
    if meta.get("deliverable") not in VALID_DELIVERABLES:
        errors.append("meta.json deliverable invalid")
    src_type = meta.get("source_type")
    if src_type is not None and src_type not in VALID_SOURCE_TYPES:
        errors.append(f"meta.json source_type must be one of {VALID_SOURCE_TYPES} (synthetic/AI-generated media is not accepted)")
    if not isinstance(meta.get("title"), str) or len(meta["title"].strip()) < 4:
        errors.append("meta.json title must be >= 4 chars")
    if not isinstance(meta.get("summary_question"), str) or len(meta["summary_question"].strip()) < 12:
        errors.append("meta.json summary_question must be >= 12 chars")
    if not isinstance(meta.get("modalities"), list) or not meta["modalities"]:
        errors.append("meta.json modalities must be a non-empty list")
    contrib = meta.get("contributor") or {}
    if not isinstance(contrib.get("name"), str) or not contrib["name"].strip():
        errors.append("meta.json contributor.name is required")
    if "contact_email" in contrib or "email" in contrib:
        errors.append("PRIVACY VIOLATION: contact_email must never appear in public meta.json")
    att = meta.get("attestations") or {}
    for k in ("original_and_rights_cleared", "privacy_verified", "objectively_verifiable", "human_reviewed"):
        if att.get(k) is not True:
            errors.append(f"meta.json attestations.{k} must be true")

    if lock.get("schema") != "dd-inputs-lock-v1":
        errors.append("inputs.lock.json schema must be 'dd-inputs-lock-v1'")
    if lock.get("task_id") != meta.get("task_id"):
        errors.append("inputs.lock.json task_id must match meta.json task_id")
    for entry in lock.get("files") or []:
        if not re.fullmatch(r"[0-9a-f]{64}", str(entry.get("sha256", ""))):
            errors.append(f"inputs.lock.json invalid sha256: {entry}")
        if require_hf_refs and not (entry.get("hf_path") or entry.get("hf_pr_url")):
            errors.append(f"inputs.lock.json entry missing HF path/URL (run `dojo submit`): {entry.get('filename')}")

    inputs_dir = folder / "environment" / "inputs"
    if inputs_dir.is_dir():
        for f in sorted(inputs_dir.rglob("*")):
            if not f.is_file():
                continue
            hits = scan_file_metadata(f)
            if hits:
                msg = f"Privacy metadata in {f.relative_to(folder)}: {', '.join(hits)} (run `dojo scrub {folder}`)"
                (errors if strict_privacy else warnings).append(msg)

    return errors, warnings


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------

def _collect_clue_files(paths: list[str]) -> list[pathlib.Path]:
    found: list[pathlib.Path] = []
    for raw in paths:
        p = pathlib.Path(raw).expanduser()
        if p.is_file():
            found.append(p)
        elif p.is_dir():
            found.extend(c for c in sorted(p.rglob("*")) if c.is_file() and not c.name.startswith("."))
        else:
            print(f"[warn] Path not found: {raw}", file=sys.stderr)
    return found


def _prompt(label: str, default: str = "", choices: tuple[str, ...] | None = None) -> str:
    suffix = f" [{'/'.join(choices)}]" if choices else ""
    d_str = f" (default: {default})" if default else ""
    while True:
        val = input(f"{label}{suffix}{d_str}: ").strip() or default
        if choices and val not in choices:
            print(f"  Choose one of: {', '.join(choices)}")
            continue
        if val:
            return val
        print("  Required.")


def cmd_list(args: argparse.Namespace) -> int:
    tasks_root = _find_tasks_root(args.tasks_dir)
    rows: list[dict[str, Any]] = []
    if tasks_root.is_dir():
        for d in sorted(tasks_root.iterdir()):
            if not d.is_dir() or not (d / "task.toml").is_file():
                continue
            try:
                t = tomllib.loads((d / "task.toml").read_text(encoding="utf-8"))
                m = t.get("metadata") or {}
                meta_f = d / "meta.json"
                meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.is_file() else {}
                rows.append({
                    "task_id": d.name,
                    "track": m.get("track", ""),
                    "pillar": m.get("pillar", ""),
                    "network": m.get("research_policy", ""),
                    "modalities": m.get("modalities") or meta.get("modalities") or [],
                    "title": meta.get("title") or (t.get("task") or {}).get("description") or d.name,
                })
            except Exception:
                continue

    if args.track:
        rows = [r for r in rows if r["track"] == args.track]
    if args.pillar:
        rows = [r for r in rows if r["pillar"] == args.pillar]
    if args.modality:
        rows = [r for r in rows if args.modality in r.get("modalities", [])]
    if args.network:
        rows = [r for r in rows if r["network"] == args.network]

    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0

    print(f"{'TASK ID':<34} {'TRACK':<15} {'PILLAR':<10} {'POLICY':<16} TITLE")
    print("-" * 102)
    for r in rows:
        title = r["title"][:34] + ("…" if len(r["title"]) > 34 else "")
        print(f"{r['task_id']:<34} {r['track']:<15} {r['pillar']:<10} {r['network']:<16} {title}")
    print(f"\nShowing {len(rows)} local task(s) under {tasks_root}")
    return 0


def _hydrate_task(task_dir: pathlib.Path, hf_token: str | None = None) -> int:
    lock_path = task_dir / "inputs.lock.json"
    if not lock_path.is_file():
        sys.exit(f"inputs.lock.json not found in {task_dir}")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock.get("status") == "pending-public-unfreeze" and not lock.get("files"):
        print(f"[pending] {task_dir.name}: catalog metadata is public; raw HF media unlocks at official DD78 release.")
        print(f"          Visual preview: {lock.get('preview_url', 'https://detective-dojo.github.io/#cases')}")
        return 0

    hf_repo = lock.get("hf_repo") or DEFAULT_HF_REPO
    rev = lock.get("hf_revision") or "main"
    inputs_dir = task_dir / "environment" / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    for entry in lock.get("files") or []:
        fname = entry["filename"]
        expected_sha = entry["sha256"]
        hf_path = entry.get("hf_path")
        dst = inputs_dir / fname
        if dst.is_file() and sha256_file(dst) == expected_sha:
            print(f"  [ok] {fname} (already hydrated & SHA-256 verified)")
            continue
        if not hf_path:
            sys.exit(f"Entry {fname} has no hf_path in {lock_path}; cannot pull from Hugging Face.")
        url = f"https://huggingface.co/datasets/{hf_repo}/resolve/{rev}/{hf_path}"
        req = urllib.request.Request(url)
        token = hf_token or os.environ.get("HF_TOKEN")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        print(f"  [pull] {fname} <- hf://{hf_repo}/{hf_path}")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, dst.open("wb") as out:
                shutil.copyfileobj(resp, out)
        except urllib.error.HTTPError as exc:
            sys.exit(f"Failed to fetch {url} (HTTP {exc.code}). If dataset is gated/private, export HF_TOKEN.")
        got_sha = sha256_file(dst)
        if got_sha != expected_sha:
            dst.unlink(missing_ok=True)
            sys.exit(f"SHA-256 mismatch for {fname}: expected {expected_sha}, got {got_sha}")
        downloaded += 1
    print(f"[PASS] Hydrated {task_dir.name} ({downloaded} newly fetched, all SHA-256 verified)")
    return 0


def cmd_pull(args: argparse.Namespace) -> int:
    tasks_root = _find_tasks_root(args.tasks_dir)
    if args.all:
        targets = sorted(p for p in tasks_root.iterdir() if p.is_dir() and (p / "inputs.lock.json").is_file())
    else:
        t = pathlib.Path(args.task)
        targets = [t if t.is_dir() else tasks_root / args.task]
    for td in targets:
        _hydrate_task(td)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    tasks_root = _find_tasks_root(args.tasks_dir)
    t = pathlib.Path(args.task)
    task_dir = t if t.is_dir() else tasks_root / args.task
    if not task_dir.is_dir():
        sys.exit(f"Task not found: {task_dir}")
    _hydrate_task(task_dir)
    if not (task_dir / "instruction.md").is_file():
        sys.exit(f"{task_dir.name} is in catalog-preview status (executable instruction.md unlocks at official release).")
    harbor = shutil.which("harbor")
    if not harbor:
        sys.exit("`harbor` CLI not found in PATH. Install Harbor first, then re-run `dojo run`.")
    cmd = [harbor, "run", "-p", str(task_dir)]
    if args.agent:
        cmd += ["-a", args.agent]
    if args.model:
        cmd += ["-m", args.model]
    cmd += args.extra
    print("Running:", " ".join(cmd))
    return subprocess.run(cmd).returncode


def cmd_new(args: argparse.Namespace) -> int:
    clues = _collect_clue_files(args.clues)
    detected_mods = sorted({EXT_MODALITY[f.suffix.lower()] for f in clues if f.suffix.lower() in EXT_MODALITY})

    interactive = not args.yes and sys.stdin.isatty()
    title = args.title or (_prompt("Task title (EN)") if interactive else "")
    if not title:
        sys.exit("Error: --title is required in non-interactive mode.")
    track = args.track or (_prompt("Track", "measurement", VALID_TRACKS) if interactive else "measurement")
    pillar = args.pillar or (_prompt("Difficulty pillar", "forensics", VALID_PILLARS) if interactive else "forensics")
    policy = args.policy or (_prompt("Research policy", "offline", VALID_POLICIES) if interactive else "offline")
    deliverable = args.deliverable or (_prompt("Deliverable", "text", VALID_DELIVERABLES) if interactive else "text")
    mods = args.modalities or detected_mods or ["image"]
    summary = args.summary or (_prompt("One-sentence public summary (EN)") if interactive else title)
    instruction_body = args.instruction or summary
    verifier_rules = args.verifier or (
        _prompt("Strict binary PASS=1 vs FAIL=0 rules")
        if interactive
        else "CLEAN PASS (1): Exact answer within stated tolerance. FAIL (0): Any mismatch or missing unit."
    )
    author = args.author or (_prompt("Contributor name or GitHub handle") if interactive else "")
    if not author:
        sys.exit("Error: --author is required in non-interactive mode.")

    task_id = args.task_id or f"{track}-{slugify(title)}"
    task_dir = pathlib.Path(args.out).expanduser() / task_id
    inputs_dir = task_dir / "environment" / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)

    lock_files: list[dict[str, Any]] = []
    names: list[str] = []
    for src in clues:
        safe = sanitize_filename(src.name)
        dst = inputs_dir / safe
        if args.scrub:
            _, note = scrub_file(src, dst)
            print(f"  [clue] {safe} ({fmt_bytes(dst.stat().st_size)}) — {note}")
        else:
            shutil.copyfile(src, dst)
            hits = scan_file_metadata(dst)
            warn = f" ⚠ metadata ({', '.join(hits)}) — pass --scrub" if hits else " — clean"
            print(f"  [clue] {safe} ({fmt_bytes(dst.stat().st_size)}){warn}")
        names.append(safe)
        lock_files.append({
            "filename": safe,
            "bytes": dst.stat().st_size,
            "sha256": sha256_file(dst),
            "hf_path": f"community/{task_id}/{safe}",
        })

    models_list = [m.strip() for m in (args.models or "").split(",") if m.strip()]
    meta: dict[str, Any] = {
        "schema": "dd-harbor-task-v1",
        "canary": CANARY,
        "task_id": task_id,
        "title": title,
        **({"title_zh": args.title_zh} if args.title_zh else {}),
        "track": track,
        "pillar": pillar,
        "source_type": args.source_type,
        "network_policy": policy,
        "deliverable": deliverable,
        "expected_script": args.expected_script,
        "modalities": mods,
        "file_count": max(1, len(names)),
        "summary_question": summary,
        **({"summary_question_zh": args.summary_zh} if args.summary_zh else {}),
        "frontier_self_test": {
            "models_tested": models_list,
            "observed_failure": args.failure or "(record observed frontier failure mode)",
        },
        "contributor": {
            "name": author,
            "affiliation": args.org or "Independent",
            "attribution_preference": "coauthor-and-credit",
        },
        "ai_disclosure": args.ai_disclosure or "None (task human-reviewed).",
        "attestations": {
            "original_and_rights_cleared": True,
            "privacy_verified": True,
            "objectively_verifiable": True,
            "human_reviewed": True,
        },
    }
    lock = {
        "schema": "dd-inputs-lock-v1",
        "task_id": task_id,
        "hf_repo": args.hf_repo,
        "hf_revision": "main",
        "status": "local-draft",
        "files": lock_files,
    }

    (task_dir / "task.toml").write_text(render_task_toml(meta, timeout_sec=args.timeout), encoding="utf-8")
    (task_dir / "instruction.md").write_text(render_instruction_md(instruction_body, meta, names), encoding="utf-8")
    (task_dir / "verifier.md").write_text(render_verifier_md(verifier_rules, meta), encoding="utf-8")
    (task_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (task_dir / "inputs.lock.json").write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    errors, warnings = validate_task_dir(task_dir)
    for w in warnings:
        print(f"  [warn] {w}")
    if errors:
        for e in errors:
            print(f"  [FAIL] {e}", file=sys.stderr)
        return 1
    print(f"\n[PASS] Created native Harbor task: {task_dir}")
    print(f"Next:\n  dojo check {task_dir} --strict-privacy\n  dojo submit {task_dir}")
    return 0


def cmd_scrub(args: argparse.Namespace) -> int:
    target = pathlib.Path(args.path).expanduser()
    if (target / "environment" / "inputs").is_dir():
        target = target / "environment" / "inputs"
    files = [target] if target.is_file() else [p for p in sorted(target.rglob("*")) if p.is_file() and not p.name.startswith(".")]
    if not files:
        sys.exit(f"No files found at {target}")
    for src in files:
        before = scan_file_metadata(src)
        if args.check_only:
            print(f"  {src.name}: {'FOUND: ' + ', '.join(before) if before else 'CLEAN'}")
            continue
        dst = (pathlib.Path(args.out).expanduser() / src.name) if args.out else src
        _, note = scrub_file(src, dst)
        after = scan_file_metadata(dst)
        print(f"  {src.name}: {note} -> {'STILL HAS ' + ', '.join(after) if after else 'CLEAN'}")

    task_root = target.parent.parent if target.name == "inputs" and target.parent.name == "environment" else None
    lock_path = task_root / "inputs.lock.json" if task_root else None
    if lock_path and lock_path.is_file() and not args.check_only and not args.out:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        task_id = lock["task_id"]
        lock["files"] = [
            {"filename": f.name, "bytes": f.stat().st_size, "sha256": sha256_file(f), "hf_path": f"community/{task_id}/{f.name}"}
            for f in sorted(target.iterdir()) if f.is_file() and not f.name.startswith(".")
        ]
        lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  Refreshed SHA-256 digests in {lock_path}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.task_dir).expanduser()
    errors, warnings = validate_task_dir(folder, strict_privacy=args.strict_privacy)
    for w in warnings:
        print(f"[WARN] {w}")
    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    print(f"[PASS] {folder} satisfies Detective Dojo Native Harbor + inputs.lock.json contract!")
    return 0


def cmd_vault(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.task_dir).expanduser()
    meta_path = folder / "meta.json"
    if not meta_path.is_file():
        sys.exit(f"meta.json not found in {folder}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    gt_files = _collect_clue_files(args.gt_files)
    proof_files = _collect_clue_files(args.proof_files)
    out_zip = pathlib.Path(args.out).expanduser() if args.out else folder.parent / f"dd-private-vault-{meta['task_id']}.zip"
    manifest = {
        "schema": "dd-private-vault-v1",
        "canary": CANARY,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "task_id": meta["task_id"],
        "source_type": args.source_type or meta.get("source_type") or "original_capture",
        "ground_truth": args.gt or "",
        "provenance_note": args.proof_note or "",
        "contributor": {**meta.get("contributor", {}), **({"contact_email": args.email} if args.email else {})},
        "gt_media": [{"path": f"private_gt/{sanitize_filename(p.name)}", "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in gt_files],
        "proof_media": [{"path": f"proof/{sanitize_filename(p.name)}", "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in proof_files],
    }
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("vault_manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        for fn in ("task.toml", "instruction.md", "verifier.md"):
            if (folder / fn).is_file():
                zf.write(folder / fn, arcname=fn)
        for p in gt_files:
            zf.write(p, arcname=f"private_gt/{sanitize_filename(p.name)}")
        for p in proof_files:
            zf.write(p, arcname=f"proof/{sanitize_filename(p.name)}")
    digest = sha256_file(out_zip)
    if args.source_type:
        meta["source_type"] = args.source_type
    meta["private_bundle_sha256"] = digest
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[PASS] Sealed private vault: {out_zip} ({fmt_bytes(out_zip.stat().st_size)}, {len(gt_files)} GT file(s), {len(proof_files)} proof file(s))")
    print(f"       private_bundle_sha256={digest}")
    print("       Keep this .zip local; maintainers will provide a private handoff channel once your PR passes initial review.")
    return 0


def _upload_all_media_to_hf(task_id: str, files: list[pathlib.Path], hf_repo: str) -> list[dict[str, Any]]:
    entries = [
        {"filename": f.name, "bytes": f.stat().st_size, "sha256": sha256_file(f), "hf_path": f"community/{task_id}/{f.name}"}
        for f in files
    ]
    commit_msg = f"[Task Media] {task_id}: add {len(files)} unpacked clue file(s)"
    commit_desc = f"Unpacked raw clue media for Detective Dojo task `{task_id}` via `dojo submit`."

    try:
        from huggingface_hub import CommitOperationAdd, HfApi  # type: ignore
        api = HfApi()
        ops = [
            CommitOperationAdd(path_in_repo=e["hf_path"], path_or_fileobj=str(f))
            for f, e in zip(files, entries)
        ]
        info = api.create_commit(
            repo_id=hf_repo, repo_type="dataset", operations=ops,
            commit_message=commit_msg, commit_description=commit_desc, create_pr=True,
        )
        pr_url = getattr(info, "pr_url", None) or f"https://huggingface.co/datasets/{hf_repo}/discussions"
    except ImportError:
        uv = shutil.which("uv")
        if not uv:
            sys.exit(
                "Uploading unpacked clue media requires `huggingface_hub` or `uv`.\n"
                "Run: `uv run --with huggingface_hub dojo submit <task_dir>` or `pip install huggingface_hub && hf auth login`."
            )
        payload = json.dumps({
            "hf_repo": hf_repo,
            "commit_msg": commit_msg,
            "commit_desc": commit_desc,
            "items": [{"local": str(f), "remote": e["hf_path"]} for f, e in zip(files, entries)],
        })
        helper = (
            "import json, sys; from huggingface_hub import CommitOperationAdd, HfApi; "
            "p = json.loads(sys.argv[1]); api = HfApi(); "
            "ops = [CommitOperationAdd(path_in_repo=x['remote'], path_or_fileobj=x['local']) for x in p['items']]; "
            "info = api.create_commit(repo_id=p['hf_repo'], repo_type='dataset', operations=ops, "
            "commit_message=p['commit_msg'], commit_description=p['commit_desc'], create_pr=True); "
            "print(getattr(info, 'pr_url', None) or f\"https://huggingface.co/datasets/{p['hf_repo']}/discussions\")"
        )
        proc = subprocess.run([uv, "run", "--quiet", "--with", "huggingface_hub", "python3", "-c", helper, payload], capture_output=True, text=True)
        if proc.returncode != 0:
            sys.exit(f"Hugging Face upload failed (ensure you ran `hf auth login` or set HF_TOKEN):\n{proc.stderr.strip()}")
        pr_url = proc.stdout.strip().splitlines()[-1]

    for e in entries:
        e["hf_pr_url"] = pr_url
    return entries


def cmd_submit(args: argparse.Namespace) -> int:
    folder = pathlib.Path(args.task_dir).expanduser().resolve()
    errors, warnings = validate_task_dir(folder, strict_privacy=args.strict_privacy)
    for w in warnings:
        print(f"[WARN] {w}")
    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    lock_path = folder / "inputs.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    task_id = meta["task_id"]

    inputs_dir = folder / "environment" / "inputs"
    local_media = sorted(f for f in inputs_dir.rglob("*") if f.is_file() and not f.name.startswith(".")) if inputs_dir.is_dir() else []

    print(f"Task: {task_id}")
    print(f"  GitHub PR (pure text) : {args.gh_repo} -> tasks/{task_id}/{{task.toml,instruction.md,verifier.md,meta.json,inputs.lock.json}}")
    print(f"  HF media (unpacked)   : {args.hf_repo} -> {len(local_media)} clue file(s) ({fmt_bytes(sum(f.stat().st_size for f in local_media))})")

    if args.dry_run:
        for f in local_media:
            print(f"  [dry-run HF]  {f.name} ({fmt_bytes(f.stat().st_size)}, sha256={sha256_file(f)[:16]}…) -> hf://{args.hf_repo}/community/{task_id}/{f.name}")
        draft_note = " [DRAFT]" if args.draft else ""
        print(f"  [dry-run Git] branch `task/{task_id}` -> PR{draft_note} `[Task] {task_id}: {meta['title']}` (0 binary blobs)")
        return 0

    if local_media:
        entries = _upload_all_media_to_hf(task_id, local_media, args.hf_repo)
        lock["hf_repo"] = args.hf_repo
        lock["status"] = "hf-pr-staged"
        lock["files"] = entries
        lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  [PASS] Uploaded unpacked media to HF PR: {entries[0]['hf_pr_url']}")

    gh, git = shutil.which("gh"), shutil.which("git")
    if not gh or not git:
        sys.exit("Opening a GitHub PR requires `git` and GitHub CLI (`gh auth login`).")

    branch = f"task/{task_id}"
    pr_title = f"[Task] {task_id}: {meta['title']}"
    pr_body = render_pr_body(meta, lock)
    with tempfile.TemporaryDirectory(prefix="dojo_submit_") as td:
        repo_dir = pathlib.Path(td) / "repo"
        subprocess.run([gh, "repo", "fork", args.gh_repo, "--clone=false"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([gh, "repo", "clone", args.gh_repo, str(repo_dir), "--", "--depth", "1"], check=True)
        subprocess.run([git, "-C", str(repo_dir), "checkout", "-b", branch], check=True)
        dst_task = repo_dir / "tasks" / task_id
        if dst_task.exists():
            shutil.rmtree(dst_task)
        dst_task.mkdir(parents=True, exist_ok=True)
        for fn in ("task.toml", "instruction.md", "verifier.md", "meta.json", "inputs.lock.json"):
            shutil.copyfile(folder / fn, dst_task / fn)
        subprocess.run([git, "-C", str(repo_dir), "add", f"tasks/{task_id}"], check=True)
        subprocess.run([git, "-C", str(repo_dir), "commit", "-m", pr_title], check=True)
        pr_cmd = [gh, "pr", "create", "--repo", args.gh_repo, "--title", pr_title, "--body", pr_body]
        if args.draft:
            pr_cmd.append("--draft")
        subprocess.run(pr_cmd, cwd=str(repo_dir), check=True)
    print("\n[DONE] Pure-text GitHub PR opened with SHA-256 locked Hugging Face media!")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dojo", description="Detective Dojo unified CLI: list, pull, run, privacy-scrub, validate, and submit native Harbor tasks.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ls = sub.add_parser("list", help="List tasks from the Detective Dojo catalog")
    p_ls.add_argument("--track", choices=VALID_TRACKS)
    p_ls.add_argument("--pillar", choices=VALID_PILLARS)
    p_ls.add_argument("--modality", choices=("video", "image", "audio", "model", "toolpath"))
    p_ls.add_argument("--network", choices=VALID_POLICIES)
    p_ls.add_argument("--tasks-dir")
    p_ls.add_argument("--json", action="store_true")
    p_ls.set_defaults(func=cmd_list)

    p_pull = sub.add_parser("pull", help="Hydrate unpacked clue media from Hugging Face with SHA-256 verification")
    p_pull.add_argument("task", nargs="?", help="Task ID (e.g. measurement-acoustic-watch-rate) or path")
    p_pull.add_argument("--all", action="store_true", help="Hydrate all tasks")
    p_pull.add_argument("--tasks-dir")
    p_pull.set_defaults(func=cmd_pull)

    p_run = sub.add_parser("run", help="Hydrate inputs and launch Harbor on a task")
    p_run.add_argument("task", help="Task ID or local task path")
    p_run.add_argument("-a", "--agent", help="Harbor agent name (e.g. codex)")
    p_run.add_argument("-m", "--model", help="Model identifier")
    p_run.add_argument("--tasks-dir")
    p_run.add_argument("extra", nargs=argparse.REMAINDER, help="Extra flags passed to `harbor run`")
    p_run.set_defaults(func=cmd_run)

    p_new = sub.add_parser("new", help="Privacy-scrub clues and scaffold a native Harbor task folder")
    p_new.add_argument("clues", nargs="*", help="Clue file(s) or directory")
    p_new.add_argument("--title")
    p_new.add_argument("--title-zh")
    p_new.add_argument("--task-id")
    p_new.add_argument("--track", choices=VALID_TRACKS)
    p_new.add_argument("--pillar", choices=VALID_PILLARS)
    p_new.add_argument("--source-type", choices=VALID_SOURCE_TYPES, default="original_capture", help="Real-world evidence origin (original_capture or real_archive; synthetic rejected)")
    p_new.add_argument("--policy", choices=VALID_POLICIES)
    p_new.add_argument("--deliverable", choices=VALID_DELIVERABLES)
    p_new.add_argument("--modalities", nargs="+", choices=("video", "image", "audio", "model", "toolpath"))
    p_new.add_argument("--summary")
    p_new.add_argument("--summary-zh")
    p_new.add_argument("--instruction")
    p_new.add_argument("--verifier")
    p_new.add_argument("--author")
    p_new.add_argument("--org")
    p_new.add_argument("--models")
    p_new.add_argument("--failure")
    p_new.add_argument("--ai-disclosure")
    p_new.add_argument("--expected-script", default="English / Numeric")
    p_new.add_argument("--timeout", type=float, default=3600.0)
    p_new.add_argument("--hf-repo", default=DEFAULT_HF_REPO)
    p_new.add_argument("--out", default="./tasks")
    p_new.add_argument("--scrub", action="store_true")
    p_new.add_argument("-y", "--yes", action="store_true")
    p_new.set_defaults(func=cmd_new)

    p_scrub = sub.add_parser("scrub", help="Scan or strip EXIF/GPS/PNG/container privacy metadata")
    p_scrub.add_argument("path")
    p_scrub.add_argument("--out")
    p_scrub.add_argument("--check-only", action="store_true")
    p_scrub.set_defaults(func=cmd_scrub)

    p_chk = sub.add_parser("check", help="Validate Harbor task.toml, workspace contract, meta.json, and inputs.lock.json")
    p_chk.add_argument("task_dir")
    p_chk.add_argument("--strict-privacy", action="store_true")
    p_chk.set_defaults(func=cmd_check)

    p_v = sub.add_parser("vault", help="Seal private ground truth & provenance proof locally and write SHA-256 into meta.json")
    p_v.add_argument("task_dir")
    p_v.add_argument("--gt", help="Private ground-truth text/JSON answer")
    p_v.add_argument("--gt-files", nargs="*", default=[], help="Private reference media / verifier files")
    p_v.add_argument("--proof-files", nargs="*", default=[], help="Private authenticity proof: unstripped raw capture, behind-the-scenes measurement photo, or upstream DOI extraction/reference solver scripts")
    p_v.add_argument("--proof-note", help="Short note describing how ground truth was measured or verified")
    p_v.add_argument("--source-type", choices=VALID_SOURCE_TYPES)
    p_v.add_argument("--email", help="Private contact email (stored strictly inside local zip)")
    p_v.add_argument("--out")
    p_v.set_defaults(func=cmd_vault)

    p_sub = sub.add_parser("submit", help="Upload unpacked media to Hugging Face (SHA-256 locked) & open pure-text GitHub PR")
    p_sub.add_argument("task_dir")
    p_sub.add_argument("--gh-repo", default=DEFAULT_GH_REPO)
    p_sub.add_argument("--hf-repo", default=DEFAULT_HF_REPO)
    p_sub.add_argument("--strict-privacy", action="store_true")
    p_sub.add_argument("--draft", action="store_true", help="Open GitHub PR as Draft for human review before marking Ready (recommended for agent-assisted PRs)")
    p_sub.add_argument("--dry-run", action="store_true")
    p_sub.set_defaults(func=cmd_submit)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "pull" and not args.all and not args.task:
        parser.error("`dojo pull` requires a task ID or `--all`.")
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
