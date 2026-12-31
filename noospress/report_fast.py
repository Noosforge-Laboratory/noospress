"""Applies the rule of CONTRACT-2-fast.md and writes results/fast/REPORT.md.

    python -m noospress.report_fast --results results --data data

Reads the scores in results/raw/, and results/fast/speed.json, where all files were timed in one session.
"""
import argparse
import json
from pathlib import Path

from . import evaluate as E
from . import report as R

POINTS = ("s1024", "s932", "s860")
FAST = [f"{p}-fast" for p in POINTS]
SPEED = 0.90  # of the writing speed of Q4_K_M


def speeds(results) -> dict:
    """Mean over the runs of a file in the session. Files timed on different processors do not count."""
    try:
        rows = json.loads((Path(results) / "fast" / "speed.json").read_text())["rows"]
    except (OSError, ValueError, KeyError):
        return {}
    if len({(r["cpu"], r["threads"]) for r in rows}) != 1:
        return {}
    out = {}
    for b in {r["build"] for r in rows}:
        mine = [r for r in rows if r["build"] == b]
        out[b] = {k: sum(r[k] for r in mine) / len(mine) for k in ("prompt_tps", "gen_tps", "peak_rss_mb")}
        out[b] |= {"runs": len(mine), "cpu": mine[0]["cpu"], "sha256": {r["sha256"] for r in mine}}
    return out


def judge(res: R.Results, speed: dict) -> dict:
    out = {}
    for p in POINTS:
        b = f"{p}-fast"
        d = R.judge_build(res, p, b)
        s, q = speed.get(b), speed.get(R.Q4)
        ratio = s["gen_tps"] / q["gen_tps"] if s and q else None
        measured = (res._json(res.dir / "builds" / f"{b}.json") or {}).get("sha256")
        if s and s["sha256"] != {measured}:
            ratio = None
            d["why"].append("the file that was timed is not the file that was scored")
        fast = None if ratio is None else ratio >= SPEED
        state = "no" if fast is False or d["state"] == "no win" else "undecided" if fast is None or d["state"] != "win" or res.broken else "publish"
        if ratio is None and not (s and q):
            d["why"].append("the writing speed is missing")
        if fast is False:
            d["why"].append(f"writes at {100 * ratio:.0f}% of the speed of Q4_K_M, the rule asks for 90%")
        price = {t: {x: R.compare(res, b, f"{p}-mix", t, x) for x in E.LANGS} for t in ("kld", *E.TASKS)}
        out[p] = {**d, "unsloth": R.POINTS[p][1], "speed_ratio": ratio, "verdict": state, "price": price,
                  "promise": R.judge_promise(res, b)}
    return out


def report(res: R.Results, speed: dict, j: dict) -> str:
    out = ["# Noospress step 2: small and fast on a CPU", "",
           "The rule is in [CONTRACT-2-fast.md](../../CONTRACT-2-fast.md): write at 90% or more of the speed of Q4_K_M, and be better "
           "than Unsloth's file of the same size.", ""]
    rows = []
    for p, d in j.items():
        vi, en = d["kld"]["vi"], d["kld"]["en"]
        rows.append([f"`{p}-fast`", f"**{d['verdict']}**", R.MISSING if d["speed_ratio"] is None else f"{100 * d['speed_ratio']:.0f}%",
                     f"`{d['unsloth']}`", f"{100 * (vi['ratio'] - 1):+.1f}%" if vi else R.MISSING,
                     f"{100 * (en['ratio'] - 1):+.1f}%" if en else R.MISSING, "; ".join(d["why"]) or "both conditions met"])
    out += R.table(["build", "verdict", "writing speed, of Q4_K_M", "compared with", "Vietnamese KLD", "English KLD", "why"], rows)
    out += ["## The price of speed", "", "Fast file minus the step 1 file of the same size, on test. KLD in percent, tasks in points.", ""]
    rows = []
    for p, d in j.items():
        for x in ("vi", "en"):
            k = d["price"]["kld"][x]
            rows.append([p, R.LANG[x], f"{100 * (k['ratio'] - 1):+.0f}%" if k else R.MISSING,
                         *(f"{c['diff']:+.1f} {R.ci(c['ci'])}" if (c := d["price"][t][x]) else R.MISSING for t in E.TASKS)])
    out += R.table(["size", "language", "KLD", *E.TASKS], rows)
    out += ["## The promise", "", "At least 20% lighter than Q4_K_M and at most 1 point lost in each language (mean of the four tasks).", ""]
    rows = []
    for p, d in j.items():
        q = d["promise"]
        c = q["loss"].get(R.Q4, {})
        rows.append([f"`{p}-fast`", R.MISSING if not q["size_ratio"] else f"{100 * (1 - q['size_ratio']):.1f}% lighter",
                     *(f"{c[x]['change']:+.2f} {R.ci(c[x]['ci'], 2)}" if c.get(x) else R.MISSING for x in ("vi", "en")), q["state"]])
    out += R.table(["build", "size", "Vietnamese", "English", "promise"], rows)
    out += ["## Scores and speed", "", "Test half. Speed and memory: `llama-bench`, 4 threads, all in one session.", ""]
    builds = [R.REF, R.Q4]
    for p in POINTS:
        builds += [f"{p}-fast", f"{p}-mix", R.POINTS[p][1]]
    rows = []
    for b in builds:
        s = speed.get(b)
        means = []
        for x in ("vi", "en"):
            v = [res.mean(b, t, x) for t in E.TASKS]
            means += [R.num(res.mean(b, "kld", x), 4), R.MISSING if None in v else f"{sum(v) / len(v):.1f}"]
        rows.append([f"`{b}`", R.mb(res, b), *means, *((f"{s['gen_tps']:.1f}", f"{s['prompt_tps']:.1f}", f"{s['peak_rss_mb']:.0f}") if s else ("", "", ""))])
    out += R.table(["build", "MB", "KLD vi", "four tasks vi", "KLD en", "four tasks en", "writing, tokens/s", "prompt, tokens/s", "peak memory, MB"], rows)
    if speed:
        out += [f"Processor: {next(iter(speed.values()))['cpu']}.", ""]
    out += ["## Missing or inconsistent", "", *([f"- {m}" for m in (*res.missing, *res.broken)] or ["Nothing."])]
    return "\n".join(out) + "\n"


def write(results, data) -> dict:
    res, speed = R.Results(results, data, builds=[*R.BUILDS, *FAST]), speeds(results)
    j = judge(res, speed)
    folder = Path(results) / "fast"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "REPORT.md").write_text(report(res, speed, j))
    E.write_json(folder / "summary.json", j)
    return j


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", default="results")
    p.add_argument("--data", default="data")
    a = p.parse_args(argv)
    for p, d in write(a.results, a.data).items():
        print(p, d["verdict"], "; ".join(d["why"]))


if __name__ == "__main__":
    main()
