"""`noospress press`: one model in, one smaller GGUF file and a card out. The work is done by llama.cpp."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from . import engine as E
from . import recipe as R
from . import source as S

GB = 10**9
CALIB = {"en,vi": "mix", "en": "en", "vi": "vi"}
QUICK_CHUNKS = 40        # of 512 tokens; without a GPU the whole text would take hours
PART = 4 * GB            # a GPU with at least this much memory takes a part of a model that it cannot hold
MIN_BPW = 4.0            # below this, Qwen3.5-2B lost a lot
SLOW_TYPES = tuple(R.load("step2")["variants"]["fast"]["exclude"])


PLACES = {True: "on the GPU", "part": "partly on the GPU", False: "on the CPU"}


class PressError(E.EngineError):
    pass


def machine(folder) -> dict:
    """What this computer has. Memory in bytes."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=20)
        gpus = [int(x) * 2**20 for x in out.stdout.split()] if out.returncode == 0 else []
        if (only := os.environ.get("CUDA_VISIBLE_DEVICES")) is not None:    # "" hides all of them
            gpus = [gpus[int(i)] for i in only.split(",") if i.strip().isdigit() and int(i) < len(gpus)]
    except (OSError, ValueError, subprocess.TimeoutExpired):
        gpus = []
    mem = {k: int(v.split()[0]) * 1024 for k, v in (line.split(":") for line in open("/proc/meminfo"))}
    folder = Path(folder)
    while not folder.exists():
        folder = folder.parent
    return {"gpus": gpus, "ram": mem["MemTotal"], "ram_free": mem["MemAvailable"], "disk_free": shutil.disk_usage(folder).free}


def plan(size: int, target: int, here: dict, mode: str = "auto", have_model=False, split=False) -> dict:
    """Which mode, and what would stop it. `problems` end the run, `warnings` are only shown."""
    gpu = sum(here["gpus"])
    fits = gpu >= 1.1 * size + 1.5 * GB
    place = True if fits else "part" if gpu >= PART else False
    chosen = mode if mode != "auto" else "measured" if fits else "estimated"
    bpw = 16 * target / size
    disk = (0 if have_model else size * (1 + split)) + 2 * target + 2 * GB      # the file is written twice, the second time with its label
    problems, warnings = [], []
    if target >= 0.95 * size:
        problems.append(f"{target / GB:.2f} GB is not smaller than the original ({size / GB:.2f} GB)")
    if bpw < 1.7:
        problems.append(f"{target / GB:.2f} GB is {bpw:.1f} bits for each weight: no type of llama.cpp is that small")
    elif bpw < MIN_BPW:
        warnings.append(f"only {bpw:.1f} bits for each weight: expect a clear loss, and measure it with `noospress check`")
    if disk > here["disk_free"]:
        problems.append(f"about {disk / GB:.0f} GB of free disk space is needed, there is {here['disk_free'] / GB:.0f} GB")
    if chosen == "measured" and not fits:
        warnings.append("the measured mode without a GPU that holds the whole model can take many hours")
    if not fits and size + GB > here["ram_free"] + (gpu if place else 0):
        warnings.append(f"the original ({size / GB:.1f} GB) does not fit in the free memory ({here['ram_free'] / GB:.1f} GB): "
                        "it will be read from disk again and again, which is very slow")
    return {"mode": chosen, "gpu": place, "bits_per_weight": round(bpw, 2), "disk_gb": round(disk / GB, 1), "problems": problems,
            "warnings": warnings}


def _full_size(path) -> None:
    kinds = E.tensor_types(path)
    full = sum(v["mb"] for k, v in kinds.items() if k in ("BF16", "F16", "F32"))
    if full < 0.9 * sum(v["mb"] for v in kinds.values()):
        raise PressError(f"{Path(path).name} is already compressed ({', '.join(kinds)}). Start from a BF16 or F16 file")


def matrix(rec, mode: str, bins, cpu, gpu, model, text: Path, calib: Path | None, work: Path, chunks: int | None, logs: Path):
    """(path, info). Measured: reduced to what every matrix has, then probed. Estimated: as llama-imatrix writes it."""
    key = f"{E.sha256(text)[:12]}-{mode}-{chunks or 'all'}"
    out = work / f"imatrix-{key}.gguf"
    side = out.with_suffix(".json")
    if out.exists() and side.exists():
        return out, json.loads(side.read_text())
    env, raw = E.bin_env(bins), work / f"raw-{key}.gguf"
    info = {"text": text.name, "text_sha256": E.sha256(text), "chunks": chunks}
    info["collect"] = E.run(R.imatrix_cmd(rec, bins, model, text, raw, gpu=gpu, chunks=chunks), logs / "imatrix.log", env=env)
    if mode == "measured":
        norm, probed, probe = work / f"norm-{key}.gguf", work / f"probed-{key}.gguf", work / "probe.txt"
        info["normalize"] = E.normalize_matrix(raw, norm, rec["imatrix"]["ctx"], text.name)
        if calib:                                       # both languages, one paragraph after the other
            E.make_probe_text(rec, cpu, model, calib, work)
        else:
            probe.write_text(text.read_text(encoding="utf-8")[:60_000], encoding="utf-8")
        info["probe"] = E.run(R.probe_cmd(rec, bins, model, probe, norm, probed, gpu=gpu), logs / "probe.log", env=env)
        info["probe_rows"] = E.probe_rows(E.matrix_info(probed))
        if not info["probe_rows"]:
            raise PressError("llama-imatrix measured no tensor, see " + str(logs / "probe.log"))
        raw = probed
    raw.replace(out)
    info["sha256"] = E.sha256(out)
    E.write_json(side, info)
    return out, info


def press(ref: str, size: str, goal: str = "cpu", mode: str = "auto", out=None, by: str | None = None, langs: str = "en,vi",
          text=None, work=None, chunks: int | None = None, dry_run=False, say=print) -> dict:
    from . import __version__
    from .label import relabel
    target = S.parse_size(size)
    src = S.find(ref)
    work = Path(work or "~/.cache/noospress").expanduser()
    out = Path(out or f"{src.name}-{target / 10**6:.0f}MB{'-Fast' if goal == 'cpu' else ''}.gguf")
    here = machine(work)
    have = bool(src.path) or (work / "models" / Path(src.record()["file"])).exists()
    p = plan(src.size, target, here, mode, have, bool(src.parts))
    say(f"{src.record()['file']}: {src.size / GB:.2f} GB -> {target / GB:.2f} GB, {p['bits_per_weight']} bits for each weight")
    say(f"mode: {p['mode']}, {PLACES[p['gpu']]}; needs about {p['disk_gb']} GB of disk space")
    for w in p["warnings"]:
        say("warning:", w)
    if p["problems"]:
        raise PressError("; ".join(p["problems"]))
    if out.exists():
        raise PressError(f"{out} is already there, give another name with --out")
    if langs not in CALIB and not text:
        raise PressError(f"there is no built-in text for {langs!r} (only en and vi). Give your own with --text")
    if dry_run:
        return {"plan": p, "source": src.record(), "out": str(out)}

    rec = R.load("step2")
    rec = {**rec, "quantize": {**rec["quantize"], "scoring": p["mode"]}}
    here_work = work / f"{src.name}-{src.size}"
    logs = here_work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    say("fetching llama.cpp", R.pins()["llama_cpp"], "and the model")
    cpu = E.fetch_bins(work / "bin", False)
    bins = E.fetch_bins(work / "bin", True) if p["gpu"] else cpu
    model = src.get(work / "models")
    _full_size(model)
    calib = R.ROOT / "data" / "calib"
    if p["gpu"] is not True:
        chunks = chunks or QUICK_CHUNKS
    say("finding out which weights matter")
    m, minfo = matrix(rec, p["mode"], bins, cpu, p["gpu"], model, Path(text) if text else calib / f"{CALIB[langs]}.txt",
                      calib if not text and langs == "en,vi" else None, here_work, chunks, logs)
    say("choosing a type for each tensor and writing the file")
    exclude = SLOW_TYPES if goal == "cpu" else ()
    tmp = out.with_name(out.name + ".part")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        q = E.quantize(rec, None, bins, model, m, tmp, m.with_suffix(".state"), logs / "quantize.log", exclude=exclude, target=target,
                       max_buffer_mib=256 if here["ram"] < 16 * GB else None)
        weights = E.weights_sha256(tmp)
        kind = E.set_file_type(tmp)
        relabel(str(tmp), str(out), by or f"made with Noospress {__version__}")
    finally:
        tmp.unlink(missing_ok=True)
    card = {"noospress": __version__, "file": out.name, "bytes": out.stat().st_size, "sha256": E.sha256(out), "weights_sha256": weights,
            "source": src.record(), "goal": goal, "mode": p["mode"], "bits_per_weight": p["bits_per_weight"], "type": kind,
            "types": E.tensor_types(out), "llama_cpp": R.pins()["llama_cpp"], "left_out": list(exclude), "matrix": minfo, "quantize": q}
    E.write_json(out.with_suffix(".json"), card)
    say(f"{out}: {card['bytes'] / GB:.3f} GB")
    say(f"Nothing about its quality is known yet. Measure it: noospress check {ref} {out}")
    if src.repo:
        say(f"The license of the original also holds for this file: {src.license or 'not stated, look at https://huggingface.co/' + src.repo}")
    return card
