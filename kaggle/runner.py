"""Runs inside a Kaggle GPU notebook. kaggle/launch.py puts the job in the JOB line and uploads this file.

Finished work is in /kaggle/working/out: results/, imatrix/, logs/. A build is finished when
results/builds/<id>.json exists; `launch.py pull` brings it home and the next `launch.py push` sends the
finished list along, so that a new session goes on where the last one stopped.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
import zipfile
from pathlib import Path

JOB = {}

T0 = time.monotonic()
INPUT = Path("/kaggle/input")
OUT = Path("/kaggle/working/out")
BIG = Path("/tmp/np")  # not saved by Kaggle, so large files never count as output


def say(*a):
    print(f"[{(time.monotonic() - T0) / 60:6.1f} min]", *a, flush=True)


def heartbeat(logs: Path):
    """The last line of the newest log every two minutes, because Kaggle shows only what this script prints."""
    while True:
        time.sleep(120)
        try:
            newest = max(logs.glob("*.log"), key=lambda p: p.stat().st_mtime)
            say("...", newest.name, newest.read_bytes()[-400:].decode(errors="replace").strip().splitlines()[-1][:200])
        except (OSError, ValueError, IndexError):
            pass


def unpack_project() -> Path:
    dst = BIG / "project"
    shutil.rmtree(dst, ignore_errors=True)
    src = INPUT
    hit = next(iter(src.rglob("noospress/engine.py")), None)
    if hit:
        shutil.copytree(hit.parent.parent, dst)
        return dst
    for z in src.rglob("*.zip"):
        with zipfile.ZipFile(z) as f:
            f.extractall(dst)
    if not (dst / "noospress" / "engine.py").exists():
        raise SystemExit("the project is not in the attached dataset")
    return dst


def main():
    BIG.mkdir(parents=True, exist_ok=True)
    project = unpack_project()
    prior = project / "prior"
    if prior.exists():
        shutil.copytree(prior, OUT, dirs_exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "gguf==" + JOB["gguf"]], check=True)
    sys.path.insert(0, str(project))
    os.chdir(project)
    from noospress import engine as E
    from noospress import recipe as R

    rec = R.load(JOB["recipe"])
    data, logs, work = project / JOB["data"], OUT / "logs", BIG / "work"
    res = OUT / "results"
    for d in (logs, work, res / "raw", res / "builds", OUT / "imatrix"):
        d.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=heartbeat, args=(logs,), daemon=True).start()
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip().splitlines()
    host = {"gpu": gpu, "cpu": E.cpu_model(), "cpus": os.cpu_count(), "python": sys.version.split()[0],
            "disk_free_gb": round(shutil.disk_usage(BIG).free / 1e9, 1),
            "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)}
    say("host", host)
    cuda, cpu = E.fetch_bins(BIG / "bin", True), E.fetch_bins(BIG / "bin", False)
    E.run([str(cuda / "llama-bench"), "--list-devices"], logs / "devices.log", env=E.bin_env(cuda))
    say("binaries ready")
    bf16 = E.fetch("bf16", BIG / "models")
    say("bf16 ready")
    failed, bad_matrix = {}, {}

    def matrix(name):
        path = OUT / "imatrix" / f"{name}.gguf"
        if name in bad_matrix:
            raise E.EngineError(f"matrix {name} failed before: {bad_matrix[name]}")
        if not (path.exists() and path.with_suffix(".json").exists()):
            try:
                raw = E.fetch("imatrix-unsloth", BIG / "models") if name == "unsloth" else None
                info = E.make_matrix(rec, name, cuda, cpu, bf16, data, raw, path, work, logs)
            except Exception as e:
                bad_matrix[name] = str(e)[:300]
                raise
            E.write_json(path.with_suffix(".json"), info)
            say("matrix", name, json.dumps(info))
        return path

    def evaluate(build, model):
        raw = res / "raw" / f"{build}.jsonl"
        args = R.evaluate_args(rec, build=build, model=model, bf16=bf16, data=data, bin=cuda, work=work, out=raw)
        m = E.run([sys.executable, *args], logs / f"evaluate-{build}.log", cwd=project,
                  env={**E.bin_env(cuda), "PYTHONPATH": str(project)})
        if not raw.exists() or not raw.stat().st_size:
            raise E.EngineError(f"the evaluation of {build} wrote no results")
        return m

    def one(build):
        info = {"build": build, "host": host}
        ours = R.split_id(rec, build)
        if build == "bf16":
            path = bf16
        elif ours:
            point, name = ours
            m = matrix(name)
            path = BIG / "models" / f"{build}.gguf"
            info["quantize"] = E.quantize(rec, point, cuda, bf16, m, path, OUT / "imatrix" / f"{name}.state",
                                          logs / f"quantize-{build}.log", exclude=R.exclude(rec, build))
            info["matrix_sha256"] = E.sha256(m)
        else:
            path = E.fetch(build, BIG / "models")
        try:
            info.update(bytes=path.stat().st_size, sha256=E.sha256(path), types=E.tensor_types(path))
            say(build, "is ready,", info["bytes"], "bytes")
            if JOB["speed"] and build != "bf16":
                info["speed"] = E.speed(rec, build, cpu, path, res / "raw" / f"{build}.speed.json",
                                        logs / f"speed-{build}.log")
            if JOB["prompt"]:
                info["sample"] = E.generate(cuda, path, JOB["prompt"], logs / f"sample-{build}.log")
            if JOB["evaluate"]:
                info["evaluate"] = evaluate(build, path)
        finally:
            if build != "bf16":
                path.unlink(missing_ok=True)
        E.write_json(res / "builds" / f"{build}.json", info)
        (res / "failed" / f"{build}.json").unlink(missing_ok=True)
        say(build, "done", json.dumps(info, ensure_ascii=False))

    def memory():
        """What the engine itself needs with little memory: the collection on CPU only, and the quantizer with a small
        buffer, first with scoring and then from the saved scores. The default buffer is measured by every build."""
        name = JOB["memory"]
        m = matrix(name)
        text = data / "calib" / f"{'mix' if name == 'unsloth' else name}.txt"
        info = {"imatrix_cpu_2_chunks": E.run(R.imatrix_cmd(rec, cpu, bf16, text, work / "mem.gguf", gpu=False, chunks=2),
                                              logs / "memory-imatrix.log", env=E.bin_env(cpu))}
        for label in ("scoring_256_mib", "write_256_mib"):
            out = BIG / "models" / "mem.gguf"
            info["quantize_" + label] = E.quantize(rec, "s860", cpu, bf16, m, out, work / "mem.state",
                                                   logs / f"memory-{label}.log", max_buffer_mib=256)
            info["quantize_" + label]["sha256"] = E.sha256(out)
            out.unlink()
        E.write_json(res / "memory.json", info)
        say("memory", json.dumps(info))

    def guarded(label, fn, *a):
        try:
            fn(*a)
        except Exception as e:
            failed[label] = str(e)[-600:]
            E.write_json(res / "failed" / f"{label}.json", {"build": label, "error": traceback.format_exc()[-4000:]})
            say(label, "FAILED:", failed[label])

    def release(build):
        """Build a finished one again, make sure it is the file that was measured, name its main type, and keep it."""
        point, name = R.split_id(rec, build)
        path = OUT / "models" / f"{build}.gguf"
        path.parent.mkdir(parents=True, exist_ok=True)
        E.quantize(rec, point, cuda, bf16, matrix(name), path, OUT / "imatrix" / f"{name}.state", logs / f"release-{build}.log",
                   exclude=R.exclude(rec, build))
        measured = json.loads((res / "builds" / f"{build}.json").read_text())
        if E.sha256(path) != measured["sha256"]:
            path.unlink()
            raise E.EngineError("the new file is not the one that was measured")
        label = E.set_file_type(path)
        info = {"build": build, "measured_sha256": measured["sha256"], "sha256": E.sha256(path), "bytes": path.stat().st_size,
                "file_type": label, "sample": E.generate(cpu, path, JOB["prompt"], logs / f"release-sample-{build}.log")}
        E.write_json(OUT / "models" / f"{build}.json", info)
        say("release", json.dumps(info, ensure_ascii=False))

    left = []
    for build in JOB.get("release", []):
        guarded(f"release-{build}", release, build)
    for build in JOB["builds"]:
        if (res / "builds" / f"{build}.json").exists():
            say(build, "was finished before")
        elif (time.monotonic() - T0) / 3600 > JOB["hours"]:
            left.append(build)
        else:
            guarded(build, one, build)
    for name in JOB["matrices"]:
        guarded(f"matrix-{name}", matrix, name)
    if JOB["memory"] and not (res / "memory.json").exists() and not left:
        guarded("memory", memory)
    E.write_json(OUT / "summary.json", {"host": host, "failed": failed, "not_started": left,
                                        "minutes": round((time.monotonic() - T0) / 60, 1)})
    say("summary: failed", sorted(failed), "not started", left)


if __name__ == "__main__":
    main()
