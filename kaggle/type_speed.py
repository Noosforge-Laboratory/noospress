"""Runs inside a Kaggle notebook without a GPU: how fast is each type of llama.cpp, or each build, on a CPU?

One file for each type (`--pure`), the same matrix, then llama-bench with 4 threads. An item can also be one of our builds
(`s1024-fast`) or a file of Unsloth. The first type is measured again at the
end, to see whether the machine itself became faster or slower. Results: /kaggle/working/out/type_speed.json
"""
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import zipfile
from pathlib import Path

JOB = {}
OUT, BIG = Path("/kaggle/working/out"), Path("/tmp/np")


def main():
    project = BIG / "project"
    BIG.mkdir(parents=True, exist_ok=True)
    hit = next(iter(Path("/kaggle/input").rglob("noospress/engine.py")), None)
    if hit:
        shutil.copytree(hit.parent.parent, project)
    else:
        for z in Path("/kaggle/input").rglob("*.zip"):
            zipfile.ZipFile(z).extractall(project)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "gguf==" + JOB["gguf"]], check=True)
    sys.path.insert(0, str(project))
    os.chdir(project)
    from noospress import engine as E
    from noospress import recipe as R

    rec, logs = R.load(JOB["recipe"]), OUT / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    cpu = E.fetch_bins(BIG / "bin", False)
    models = BIG / "models"
    bf16 = E.fetch("bf16", models)
    matrix = project / "prior" / "imatrix" / "mix.gguf"
    state = Path(shutil.copy(matrix.with_suffix(".state"), BIG / "mix.state"))
    rows, failed = [], {}
    for n, kind in enumerate([*JOB["types"], JOB["types"][0]]):
        path, name = models / "pure.gguf", f"{n:02d}-{kind}"
        try:
            if kind.startswith("unsloth"):
                path = E.fetch(kind, models)
            elif R.split_id(rec, kind):
                E.quantize(rec, kind.partition("-")[0], cpu, bf16, matrix, path, state, logs / f"quantize-{name}.log",
                           exclude=R.exclude(rec, kind))
            else:
                E.run([str(cpu / "llama-quantize"), "--pure", "--imatrix", str(matrix), str(bf16), str(path), kind, "4"],
                      logs / f"quantize-{name}.log", env=E.bin_env(cpu))
            time.sleep(5)
            s = E.speed(rec, kind, cpu, path, logs / f"{name}.speed.json", logs / f"speed-{name}.log")
            rows.append({**s, "order": n, "types": E.tensor_types(path), "sha256": E.sha256(path)})
            print(json.dumps(rows[-1]), flush=True)
        except Exception as e:
            failed[name] = str(e)[-500:]
            print(name, "FAILED", traceback.format_exc()[-1500:], flush=True)
        path.unlink(missing_ok=True)
        E.write_json(OUT / "type_speed.json", {"rows": rows, "failed": failed})


main()
