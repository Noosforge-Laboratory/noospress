"""Runs inside a Kaggle notebook: installs the noospress package and runs the commands of the job, several at the same time
where the job says so. Cards, checks and logs go to /kaggle/working/out, and out/cache holds what a next session can go on with."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

JOB = {}
OUT, BIG = Path("/kaggle/working/out"), Path("/tmp/np")
WORK, HERE = BIG / "work", BIG / "here"
T0 = time.monotonic()
done = []
SAVING = threading.Lock()


def say(*a):
    print(f"[{(time.monotonic() - T0) / 60:6.1f} min]", *a, flush=True)


def save():
    with SAVING:
        _save()


def _save():
    for f in HERE.rglob("*"):
        if f.is_file() and f.suffix != ".gguf" and not f.name.endswith(".part"):
            to = OUT / "results" / f.relative_to(HERE)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, to)
    for f in WORK.rglob("*"):
        keep = f.is_file() and f.stat().st_size < (400e6 if f.name.startswith("imatrix-") else 60e6) and f.parts[len(WORK.parts)] not in ("bin", "models")
        if keep and not f.name.startswith(("raw-", "norm-")):
            to = OUT / "cache" / f.relative_to(WORK)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, to)
    (OUT / "summary.json").write_text(json.dumps({"commands": done, "minutes": round((time.monotonic() - T0) / 60, 1)}, indent=1))


def lane(name, spec):
    env = {**os.environ, "PYTHONUNBUFFERED": "1", **({"CUDA_VISIBLE_DEVICES": spec["gpu"]} if "gpu" in spec else {})}
    for args in spec["run"]:
        t = time.monotonic()
        say(name, "$ noospress", " ".join(args))
        p = subprocess.Popen(["noospress", *args, "--work", str(WORK)], cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        tail = []
        for line in p.stdout:
            say(name, line.rstrip())
            tail = [*tail[-30:], line.rstrip()]
        done.append({"run": args, "code": p.wait(), "minutes": round((time.monotonic() - t) / 60, 1), "tail": tail})
        save()
        say(name, "ended with", p.returncode, "after", done[-1]["minutes"], "min")


def main():
    for d in (OUT, WORK, HERE, BIG / "wheel"):
        d.mkdir(parents=True, exist_ok=True)
    [packed] = Path("/kaggle/input").rglob("*.whl.bin")
    wheel = Path(shutil.copy(packed, BIG / "wheel" / packed.name.removesuffix(".bin")))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", str(wheel)], check=True)
    for c in Path("/kaggle/input").rglob("cache"):
        if c.is_dir() and c.parent.name != "out":      # not what the sessions of "models_of" measured
            shutil.copytree(c, WORK, dirs_exist_ok=True)
    for f in Path("/kaggle/input").rglob("models/*.gguf"):  # copied, so that all files are read from the same disk
        say("taking", f.name)
        shutil.copy(f, HERE / f.name)
    say(subprocess.run("nvidia-smi -L; nproc; free -g | sed -n 2p; df -h /tmp | tail -1", shell=True, capture_output=True, text=True).stdout)
    for n, phase in enumerate(JOB["phases"]):
        lanes = [threading.Thread(target=lane, args=(f"{n}{'abcdef'[i]}", s)) for i, s in enumerate(phase)]
        for x in lanes:
            x.start()
        for x in lanes:
            x.join()
        for f in JOB.get("keep", []):       # large files that are wanted after the session, saved early in case it is cut off
            if (HERE / f).exists() and not (OUT / "models" / f).exists():
                (OUT / "models").mkdir(exist_ok=True)
                shutil.copy(HERE / f, OUT / "models" / f)
    say("all done", [(d["run"][:3], d["code"]) for d in done])


main()
