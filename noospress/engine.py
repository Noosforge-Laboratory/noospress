"""Fetch, importance matrix, quantize and measure, on top of pinned llama.cpp binaries.

    python -m noospress.engine pins                     check the pins against Hugging Face
    python -m noospress.engine fetch bin-cpu --into DIR
    python -m noospress.engine plan
    python -m noospress.engine types FILE.gguf
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from pathlib import Path

from . import recipe as R

AGENT = {"User-Agent": "noospress"}


class EngineError(RuntimeError):
    pass


# ---------- fetch ----------

def sha256(path, block=1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(block):
            h.update(b)
    return h.hexdigest()


def download(url: str, dest: Path, size: int, digest: str, tries: int = 8) -> Path:
    """Resumable download to dest. Only a file with the right size and SHA-256 gets the final name."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == size and sha256(dest) == digest:
        return dest
    part = dest.with_name(dest.name + ".part")
    err: Exception | None = None
    for attempt in range(tries):
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        try:
            if have < size:
                req = urllib.request.Request(url, headers={**AGENT, **({"Range": f"bytes={have}-"} if have else {})})
                with urllib.request.urlopen(req, timeout=60) as r:
                    resumed = have and r.status == 206
                    with open(part, "ab" if resumed else "wb") as f:
                        shutil.copyfileobj(r, f, 1 << 20)
            if part.stat().st_size == size:
                got = sha256(part)
                if got == digest:
                    part.replace(dest)
                    return dest
                part.unlink()
                err = EngineError(f"{dest.name}: SHA-256 is {got}, pinned is {digest}")
            else:
                err = EngineError(f"{dest.name}: {part.stat().st_size} of {size} bytes")
        except OSError as e:
            err = e
        time.sleep(min(30, 2 ** attempt))
    raise EngineError(f"download failed after {tries} tries: {url}: {err}")


def fetch(name: str, into) -> Path:
    p = R.pins()["files"][name]
    return download(p["url"], Path(into) / p["file"], p["size"], p["sha256"])


def fetch_bins(into, cuda: bool) -> Path:
    """Unpack the pinned binaries, return the folder with llama-quantize."""
    into = Path(into)
    root = into / ("cuda" if cuda else "cpu")
    if not (root / ".ok").exists():
        shutil.rmtree(root, ignore_errors=True)
        root.mkdir(parents=True)
        for name in (["bin-cuda", "cudart"] if cuda else ["bin-cpu"]):
            archive = fetch(name, into / "dl")
            with tarfile.open(archive) as t:
                t.extractall(root, filter="data")
            archive.unlink()
        (root / ".ok").touch()
    found = list(root.rglob("llama-quantize"))
    if not found:
        raise EngineError(f"no llama-quantize under {root}")
    return found[0].parent


def bin_env(bin_dir) -> dict:
    """The CUDA runtime comes in its own archive, so every folder with libraries goes on the path."""
    root = next((p for p in Path(bin_dir).parents if (p / ".ok").exists()), Path(bin_dir))
    dirs = [str(bin_dir)] + sorted({str(p.parent) for p in root.rglob("*.so*")} - {str(bin_dir)})
    old = os.environ.get("LD_LIBRARY_PATH")
    return {**os.environ, "LD_LIBRARY_PATH": ":".join(dirs + ([old] if old else []))}


def check_pins() -> list[str]:
    """Differences between recipes/pins.json and what Hugging Face reports for the pinned revision."""
    p = R.pins()
    url = f"https://huggingface.co/api/models/{p['hf_repo']}/tree/{p['hf_revision']}?recursive=true"
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
        remote = {f["path"]: f for f in json.load(r)}
    bad = []
    for name, f in p["files"].items():
        if "huggingface.co" not in f["url"]:
            continue
        got = remote.get(f["file"])
        if not got or got["size"] != f["size"] or got["lfs"]["oid"] != f["sha256"]:
            bad.append(name)
    return bad


# ---------- run a tool and meter it ----------

def _memory_kib(pid: int) -> tuple[int, int]:
    """(highest resident size so far, anonymous part now). The kernel starts VmHWM again when a program starts;
    ru_maxrss from wait4 does not, so it can hold the size of the program that called us."""
    hwm = anon = 0
    try:
        for line in open(f"/proc/{pid}/status"):
            if line.startswith("VmHWM"):
                hwm = int(line.split()[1])
            elif line.startswith("RssAnon"):
                anon = int(line.split()[1])
    except OSError:
        pass
    return hwm, anon


def run(cmd: list[str], log, env=None, stdout=None, cwd=None) -> dict:
    """Run cmd, everything to `log` (stdout to its own file if given).

    peak_rss_mb counts mapped model pages, which the system can drop under pressure;
    peak_anon_mb is only the memory that cannot be dropped. Both are read 10 times a second.
    """
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    peak = anon = 0
    with open(log, "ab") as lf, open(stdout or os.devnull, "wb") as of:
        lf.write(("$ " + " ".join(cmd) + "\n").encode())
        lf.flush()
        p = subprocess.Popen(cmd, stdout=of if stdout else lf, stderr=lf, stdin=subprocess.DEVNULL, env=env, cwd=cwd)
        stop = threading.Event()

        def poll():
            nonlocal peak, anon
            while not stop.wait(0.1):
                peak, anon = map(max, (peak, anon), _memory_kib(p.pid))

        th = threading.Thread(target=poll, daemon=True)
        th.start()
        try:
            _, status, usage = os.wait4(p.pid, 0)
        except BaseException:
            p.kill()
            raise
        finally:
            stop.set()
            th.join()
    p.returncode = os.waitstatus_to_exitcode(status)
    res = {"code": p.returncode, "seconds": round(time.monotonic() - t0, 1),
           "cpu_seconds": round(usage.ru_utime + usage.ru_stime, 1),
           "peak_rss_mb": round(peak * 1024 / R.MB, 1), "peak_anon_mb": round(anon * 1024 / R.MB, 1)}
    if p.returncode:
        tail = log.read_bytes()[-1500:].decode(errors="replace")
        raise EngineError(f"{Path(cmd[0]).name} ended with {p.returncode} after {res['seconds']} s, log {log.name}:\n{tail}")
    return res


# ---------- importance matrix ----------

def _gguf():
    import gguf  # only needed where matrices or models are read
    return gguf


def matrix_info(path) -> dict:
    r = _gguf().GGUFReader(str(path))
    val = {k: f.contents() for k, f in r.fields.items() if not k.startswith("GGUF")}
    kinds: dict[str, int] = {}
    names = set()
    for t in r.tensors:
        name, _, kind = t.name.rpartition(".")
        kinds[kind] = kinds.get(kind, 0) + 1
        names.add(name)
    return {"meta": val, "kinds": kinds, "tensors": sorted(names)}


def probe_rows(info: dict) -> int:
    return max((len(v) for k, v in info["meta"].items() if "probe" in k and isinstance(v, list)), default=0)


def normalize_matrix(src, dst, ctx: int, label: str) -> dict:
    """Keep only what every matrix has: the sums of squares and the counts.

    A matrix made with b13846 also holds plain sums and statistics, and llama-quantize scores tensors in another
    way when they are there. Unsloth's published file does not have them, so with them the comparison would mix
    the matrix with the scoring. chunk_size is set to `ctx` because the probe takes its context length from it
    (Unsloth's file says 11264).
    """
    gguf = _gguf()
    r = gguf.GGUFReader(str(src))
    keep = [t for t in r.tensors if t.name.endswith((".in_sum2", ".counts"))]
    if not keep:
        raise EngineError(f"{src} has no in_sum2 data")
    chunks = int(r.fields["imatrix.chunk_count"].contents())
    dst = Path(dst)
    tmp = dst.with_name(dst.name + ".tmp")
    w = gguf.GGUFWriter(str(tmp), arch="", use_temp_file=False)
    w.kv_data[0].pop("general.architecture", None)
    w.add_type("imatrix")
    w.add_array("imatrix.datasets", [label])
    w.add_uint32("imatrix.chunk_count", chunks)
    w.add_uint32("imatrix.chunk_size", ctx)
    for t in keep:
        w.add_tensor(t.name, t.data)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    tmp.replace(dst)
    return {"source_chunks": chunks, "tensors": len(keep) // 2}


def token_count(cpu_bin, model, text_file, log) -> int:
    out = Path(str(log) + ".tok")
    run([str(Path(cpu_bin) / "llama-tokenize"), "-m", str(model), "-f", str(text_file), "--ids", "--log-disable"],
        log, env=bin_env(cpu_bin), stdout=out)
    raw = out.read_text(encoding="utf-8", errors="replace")
    out.unlink()
    ids = json.loads(raw[raw.rindex("["):])
    return len(ids)


def _paragraphs(text: str) -> list[str]:
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def interleave(en: str, vi: str, en_tokens_per_char: float, vi_tokens_per_char: float, tokens: int) -> tuple[str, dict]:
    """Alternate paragraphs so that both languages stay balanced in tokens at every point of the text."""
    queues = {"en": _paragraphs(en), "vi": _paragraphs(vi)}
    rate = {"en": en_tokens_per_char, "vi": vi_tokens_per_char}
    used = {"en": 0.0, "vi": 0.0}
    out = []
    while sum(used.values()) < tokens:
        lang = min(used, key=used.get)
        if not queues[lang]:
            raise EngineError(f"not enough {lang} text for {tokens} probe tokens")
        p = queues[lang].pop(0)[:1500]
        used[lang] += len(p) * rate[lang]
        out.append(p)
    return "\n\n".join(out) + "\n", {k: round(v) for k, v in used.items()}


def make_probe_text(rec, cpu_bin, model, calib_dir, work: Path) -> tuple[Path, dict]:
    """One probe text for all matrices, from the start of the calibration texts (never from evaluation data)."""
    rate, text = {}, {}
    for lang in ("en", "vi"):
        text[lang] = (Path(calib_dir) / f"{lang}.txt").read_text(encoding="utf-8")
        head = work / f"head-{lang}.txt"
        head.write_text(text[lang][:40000], encoding="utf-8")
        rate[lang] = token_count(cpu_bin, model, head, work / "tokenize.log") / len(text[lang][:40000])
    need = rec["probe"]["chunks"] * rec["imatrix"]["ctx"]
    out, used = interleave(text["en"], text["vi"], rate["en"], rate["vi"], int(need * 1.1) + 200)
    path = work / "probe.txt"
    path.write_text(out, encoding="utf-8")
    total = token_count(cpu_bin, model, path, work / "tokenize.log")
    return path, {"needed_tokens": need, "tokens": total, "estimated_by_lang": used}


def make_matrix(rec, name: str, bins, cpu_bin, model, data, raw_unsloth, out: Path, work: Path, logs: Path) -> dict:
    """data/calib/<name>.txt (or Unsloth's file) -> normalized -> probed on the shared text."""
    info = {"matrix": name}
    work.mkdir(parents=True, exist_ok=True)
    ctx = rec["imatrix"]["ctx"]
    env = bin_env(bins)
    if name == "unsloth":
        raw = Path(raw_unsloth)
        label = "unsloth_calibration_Qwen3.5-2B.txt"
    else:
        raw = work / f"{name}.raw.gguf"
        label = f"{name}.txt"
        info["collect"] = run(R.imatrix_cmd(rec, bins, model, Path(data) / "calib" / label, raw),
                              logs / f"imatrix-{name}.log", env=env)
    norm = work / f"{name}.norm.gguf"
    info["normalize"] = normalize_matrix(raw, norm, ctx, label)
    probe = work / "probe.txt"
    if not probe.exists():
        _, info["probe_text"] = make_probe_text(rec, cpu_bin, model, Path(data) / "calib", work)
    tmp = out.with_name("tmp-" + out.name)
    info["probe"] = run(R.probe_cmd(rec, bins, model, probe, norm, tmp), logs / f"probe-{name}.log", env=env)
    got = matrix_info(tmp)
    info["probe_rows"], info["kinds"], info["tensors"] = probe_rows(got), got["kinds"], len(got["tensors"])
    if not info["probe_rows"]:
        raise EngineError(f"matrix {name} has no probe rows")
    tmp.replace(out)
    info["sha256"] = sha256(out)
    return info


# ---------- quantize ----------

def quantize(rec, point: str | None, bins, model, matrix, out, state, log, *, max_buffer_mib=None, exclude=(), target=None) -> dict:
    """Build at or below the target: that of a point of the recipe, or `target` in bytes. The tool's own estimate leaves out the metadata it adds, hence the margin."""
    target = target or R.target_bytes(rec, point)
    limit = target - rec["quantize"]["margin_bytes"]
    for _ in range(3):
        res = run(R.quantize_cmd(rec, bins, model, matrix, out, state, limit, max_buffer_mib=max_buffer_mib, exclude=exclude),
                  log, env=bin_env(bins))
        size = Path(out).stat().st_size
        if size <= target:
            return {**res, "target_bytes": target, "limit_bytes": limit, "bytes": size}
        limit -= size - target + rec["quantize"]["margin_bytes"]
    raise EngineError(f"{out}: {size} bytes is above the target of {target}")


def tensor_types(path) -> dict:
    """Number of tensors and MB for each type."""
    mix: dict[str, dict] = {}
    for t in _gguf().GGUFReader(str(path)).tensors:
        e = mix.setdefault(t.tensor_type.name, {"count": 0, "mb": 0.0})
        e["count"] += 1
        e["mb"] += int(t.n_bytes) / R.MB
    return {k: {"count": v["count"], "mb": round(v["mb"], 3)} for k, v in sorted(mix.items())}


def weights_sha256(path) -> str:
    """One hash over the names, types and bytes of all tensors. It does not change with the labels of the file."""
    h = hashlib.sha256()
    for t in sorted(_gguf().GGUFReader(str(path)).tensors, key=lambda t: t.name):
        shape = list(map(int, t.shape))
        shape += [1] * (4 - len(shape))         # as llama.cpp writes them; other programs write [576] for [576, 1, 1, 1]
        h.update(f"{t.name} {t.tensor_type.name} {shape}\n".encode())
        h.update(t.data)
    return h.hexdigest()


def set_file_type(path) -> str:
    """`--target-size` leaves the label F16 on a file of mixed types. Put the type there that holds most of the layers
    (the token embedding does not count). Only the label changes, the weights stay as they are."""
    G = _gguf()
    r = G.GGUFReader(str(path), "r+")
    size: dict[str, int] = {}
    for t in r.tensors:
        if t.name != "token_embd.weight":
            size[t.tensor_type.name] = size.get(t.tensor_type.name, 0) + int(t.n_bytes)
    main = max(size, key=size.get)
    name = {"Q3_K": "Q3_K_S", "Q4_K": "Q4_K_S", "Q5_K": "Q5_K_S"}.get(main, main)
    field = r.fields["general.file_type"]
    field.parts[field.data[0]][0] = int(G.LlamaFileType["MOSTLY_" + name])
    r.data.flush()
    return name


# ---------- speed on CPU ----------

def cpu_model() -> str:
    for line in open("/proc/cpuinfo"):
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return "unknown"


def parse_bench(rows: list[dict]) -> dict:
    p = next(r for r in rows if r["n_prompt"] and not r["n_gen"])
    g = next(r for r in rows if r["n_gen"] and not r["n_prompt"])
    return {"prompt_tps": round(p["avg_ts"], 2), "prompt_tps_sd": round(p["stddev_ts"], 2),
            "gen_tps": round(g["avg_ts"], 2), "gen_tps_sd": round(g["stddev_ts"], 2)}


def speed(rec, build: str, cpu_bin, model, out, log) -> dict:
    """llama-bench from the CPU-only release build, so that no GPU can help."""
    os.sync()
    load = os.getloadavg()[0]
    raw = Path(str(log) + ".json")
    res = run(R.speed_cmd(rec, cpu_bin, model), log, env=bin_env(cpu_bin), stdout=raw)
    data = {"build": build, "cpu": cpu_model(), "threads": rec["speed"]["threads"],
            **parse_bench(json.loads(raw.read_text())),
            "peak_rss_mb": res["peak_rss_mb"], "file_mb": round(Path(model).stat().st_size / R.MB, 3)}
    write_json(out, data)
    return {**data, "peak_anon_mb": res["peak_anon_mb"], "load_before": round(load, 2), "seconds": res["seconds"]}


# ---------- generate ----------

def generate(bins, model, prompt: str, log, n=120, gpu=True) -> str:
    """Greedy answer with thinking off (empty think block, as in the Qwen template)."""
    out = Path(str(log) + ".out")
    text = f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    run([str(Path(bins) / "llama-completion"), "-m", str(model), "-p", text, "-n", str(n), "-c", "2048", "--temp", "0",
         "-no-cnv", "--no-display-prompt", "-ngl", "99" if gpu else "0"], log, env=bin_env(bins), stdout=out)
    return out.read_text(encoding="utf-8", errors="replace").strip()


def write_json(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="noospress.engine")
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("pins")
    sub.add_parser("plan")
    f = sub.add_parser("fetch")
    f.add_argument("name", choices=sorted(R.pins()["files"]))
    f.add_argument("--into", required=True)
    t = sub.add_parser("types")
    t.add_argument("file")
    a = ap.parse_args(argv)
    if a.do == "pins":
        bad = check_pins()
        print("pins differ: " + ", ".join(bad) if bad else "all Hugging Face pins match")
        return bool(bad)
    if a.do == "plan":
        print("\n".join(R.plan(R.load())))
    if a.do == "fetch":
        print(fetch(a.name, a.into))
    if a.do == "types":
        print(json.dumps(tensor_types(a.file), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
