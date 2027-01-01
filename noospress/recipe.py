"""Pins, the step 1 recipe, build ids and the exact llama.cpp command lines (no side effects here)."""
from __future__ import annotations

import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if (HERE.parent / "recipes" / "pins.json").exists() else HERE / "files"  # a clone, or an installed package
MB = 10**6


def pins() -> dict:
    return json.loads((ROOT / "recipes" / "pins.json").read_text())


def load(name: str = "step1") -> dict:
    return json.loads((ROOT / "recipes" / f"{name}.json").read_text())


def build_id(point: str, matrix: str) -> str:
    return f"{point}-{matrix}"


def our_builds(rec: dict) -> list[str]:
    """The 16 builds, grouped by matrix, because the slow scoring is shared by the four sizes of a matrix."""
    return [build_id(p, m) for m in rec["matrices"] for p in rec["points"]]


def reference_builds(rec: dict) -> list[str]:
    return [p["reference"] for p in rec["points"].values()] + [rec["baseline"]]


def plan(rec: dict) -> list[str]:
    """Everything to measure, in order. bf16 is first: the KLD of every other build needs it."""
    return ["bf16", *reference_builds(rec), *our_builds(rec)]


def split_id(rec: dict, build: str) -> tuple[str, str] | None:
    """('s860', 'vi') for one of our builds, None for a downloaded file. A variant like `fast` gives the matrix it uses."""
    point, _, matrix = build.partition("-")
    if point in rec["points"] and matrix in rec.get("variants", {}):
        return point, rec["variants"][matrix]["matrix"]
    return (point, matrix) if point in rec["points"] and matrix in rec["matrices"] else None


def exclude(rec: dict, build: str) -> list[str]:
    """Types that must not be in this build."""
    return rec.get("variants", {}).get(build.partition("-")[2], {}).get("exclude", [])


def target_bytes(rec: dict, point: str) -> int:
    return rec["points"][point]["target_mb"] * MB


def _exe(bin_dir, tool: str) -> str:
    return str(Path(bin_dir) / tool)


def layers(gpu) -> str:
    """"part": as many layers as fit go to the GPU, the others stay in memory."""
    return "auto" if gpu == "part" else "99" if gpu else "0"


def imatrix_cmd(rec, bin_dir, model, text, out, *, gpu=True, chunks: int | None = None) -> list[str]:
    cmd = [_exe(bin_dir, "llama-imatrix"), "-m", str(model), "-f", str(text), "-o", str(out),
           "-c", str(rec["imatrix"]["ctx"]), "-ngl", layers(gpu)]
    return cmd + (["--chunks", str(chunks)] if chunks else [])


def probe_cmd(rec, bin_dir, model, text, matrix, out, *, gpu=True) -> list[str]:
    """Probe-only run: with --in-file nothing is collected, only the degrade-one KLs are added."""
    return [_exe(bin_dir, "llama-imatrix"), "-m", str(model), "-f", str(text), "--in-file", str(matrix),
            "-o", str(out), "-c", str(rec["imatrix"]["ctx"]), "--dkl-probe",
            "--probe-chunks", str(rec["probe"]["chunks"]), "-ngl", layers(gpu)]


def quantize_cmd(rec, bin_dir, model, matrix, out, state, limit: int, *, threads=None, max_buffer_mib=None,
                 exclude=()) -> list[str]:
    """`limit` is in bytes. The type is a placeholder: llama-quantize ignores it with --target-size,
    but it must be there, otherwise the thread count is taken for the type."""
    q = rec["quantize"]
    cmd = [_exe(bin_dir, "llama-quantize"), "--imatrix", str(matrix), "--target-size", f"{limit}b",
           "--target-scoring", q["scoring"], "--state-file", str(state), *q["extra_args"]]
    if exclude:  # the saved scores hold every type, llama-quantize drops these when it reads them
        cmd += ["--target-exclude", ",".join(exclude)]
    if max_buffer_mib:
        cmd += ["--max-buffer-size", str(max_buffer_mib)]
    return cmd + [str(model), str(out), "F16", str(threads or os.cpu_count() or 4)]


def speed_cmd(rec, cpu_bin_dir, model) -> list[str]:
    s = rec["speed"]
    return [_exe(cpu_bin_dir, "llama-bench"), "-m", str(model), "-t", str(s["threads"]), "-ngl", "0",
            "-p", str(s["prompt"]), "-n", str(s["gen"]), "-r", str(s["repetitions"]), "-o", "json"]


def evaluate_args(rec, **values) -> list[str]:
    return [a.format(**values) for a in rec["evaluate"]]
