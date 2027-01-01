"""`noospress speed`: times files on the CPU of this computer, in turn, so that a busy moment does not hit only one of them."""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import engine as E
from . import source as S

PROMPT, WRITE, REPEAT = 128, 32, 3


def speed(refs: list[str], threads=4, rounds=4, out=None, work=None, say=print) -> dict:
    work = Path(work or "~/.cache/noospress").expanduser()
    work.mkdir(parents=True, exist_ok=True)
    cpu = E.fetch_bins(work / "bin", False)
    files = [S.find(r).get(work / "models") for r in refs]
    if len({f.name for f in files}) < len(files):
        raise E.EngineError("two of the files have the same name")
    runs: dict = {f.name: [] for f in files}
    say(f"{E.cpu_model()}, {threads} threads, {rounds} rounds")
    for n in range(rounds):
        for f in files[:: -1 if n % 2 else 1]:
            time.sleep(1)
            raw = work / "speed.json"
            got = E.run([str(cpu / "llama-bench"), "-m", str(f), "-t", str(threads), "-ngl", "0", "-p", str(PROMPT), "-n", str(WRITE),
                         "-r", str(REPEAT), "-o", "json"], work / "speed.log", env=E.bin_env(cpu), stdout=raw)
            runs[f.name].append({**E.parse_bench(json.loads(raw.read_text())), "peak_rss_mb": got["peak_rss_mb"]})
        say(f"round {n + 1} of {rounds} done")
    mean = lambda rows, k: sum(r[k] for r in rows) / len(rows)
    d = {"cpu": E.cpu_model(), "threads": threads, "rounds": rounds, "prompt_tokens": PROMPT, "written_tokens": WRITE, "files": [
        {"file": f.name, "bytes": f.stat().st_size, **{k: round(mean(runs[f.name], k), 2) for k in ("gen_tps", "prompt_tps", "peak_rss_mb")},
         "rounds": runs[f.name]} for f in files]}
    first = d["files"][0]["gen_tps"]
    for f in d["files"]:
        each = [r["gen_tps"] for r in f["rounds"]]
        say(f"{f['file']}: writes {f['gen_tps']:.1f} tokens/s ({100 * f['gen_tps'] / first:.0f}%, rounds {min(each):.1f} to {max(each):.1f}), "
            f"reads {f['prompt_tps']:.0f}, peak memory {f['peak_rss_mb']:.0f} MB")
    if out:
        E.write_json(out, d)
    return d
