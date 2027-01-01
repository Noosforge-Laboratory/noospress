"""Applies a model contract (such as CONTRACT-4-qwen4b.md) to what `noospress press`, `check` and `speed` measured.

    python -m noospress.report_model qwen4b --collect .work/kaggle/noospress-tool/output/out    # bring the session home
    python -m noospress.report_model qwen4b                                                      # REPORT.md from it
"""
import argparse
import json
import shutil
from pathlib import Path

from . import evaluate as E
from . import recipe as R
from . import report as P
from . import stability as S

SPEED = 0.90
FAITHFUL = 0.01        # a file that answers in place of the original may be this far from it, not further


def config(name) -> dict:
    return json.loads((R.ROOT / "recipes" / f"{name}.json").read_text())


def reference(cfg) -> str:
    """Whose answers the scores are compared with: the original, or the nearly lossless file that stands in for it."""
    return "stand-in" if cfg.get("answers") else "bf16"


def collect(cfg: dict, outs: list[Path], root=R.ROOT) -> None:
    """Raw answers under the names of the contract, cards, checks and speed. The work may be split over several sessions."""
    to = Path(root) / cfg["results"]
    for d in ("raw", "checks", "cards"):
        (to / d).mkdir(parents=True, exist_ok=True)

    def raw(src: Path, build: str):
        (to / "raw" / f"{build}.jsonl").write_text("".join(json.dumps({**json.loads(x), "build": build}, ensure_ascii=False) + "\n"
                                                         for x in src.read_text().splitlines()))
        E.write_json(to / "raw" / f"{build}.meta.json", {**json.loads(src.with_name(src.stem + ".meta.json").read_text()), "build": build})

    def find(pattern: str) -> Path:
        got = [p for out in outs for p in sorted(out.glob(pattern))]
        if not got:
            raise SystemExit(f"{pattern} is in none of the sessions")
        return got[-1]

    who = f"answers-{Path(cfg['answers']).stem}" if cfg.get("answers") else "original"
    raw(find(f"cache/{cfg['model']}-*/check/{who}.jsonl"), reference(cfg))
    for b, f in cfg["files"].items():
        stem = Path(f["file"]).stem
        raw(find(f"results/{stem}-check/small.jsonl"), b)
        for kind in ("json", "md"):
            shutil.copy(find(f"results/{stem}-check/check.{kind}"), to / "checks" / f"{b}.{kind}")
        if "against" in f:
            made = {json.loads(p.read_text()).get("weights_sha256") for out in outs for p in out.glob(f"results/{stem}.json")}
            if len(made) > 1:
                raise SystemExit(f"{stem} is not the same file in all sessions, so its results cannot be put together")
            shutil.copy(find(f"results/{stem}.json"), to / "cards" / f"{b}.json")
    shutil.copy(find("results/speed.json"), to / "speed.json")


def significant(res, a, b, lower: bool) -> list[str]:
    """What speaks against file a when it is compared with file b. `lower`: its distance must be clearly lower, not only not higher."""
    bad = []
    for x in ("vi", "en"):
        k = P.compare(res, a, b, "kld", x)
        if k is None or k["ratio_ci"] is None:
            bad.append(f"the distance in {P.LANG[x]} is missing")
        elif k["ratio_ci"][1] >= 1 if lower else k["ratio_ci"][0] > 1:
            bad.append(f"the distance in {P.LANG[x]} is {'not clearly lower' if lower else 'clearly higher'}")
        for t in E.TASKS:
            c = P.compare(res, a, b, t, x)
            if c is None:
                bad.append(f"{t} in {P.LANG[x]} is missing")
            elif c["ci"][1] < 0:
                bad.append(f"{t} in {P.LANG[x]} is significantly worse ({c['diff']:+.1f} points)")
    return bad


def judge(cfg, res, checks, speed) -> dict:
    tps = {f["file"]: f["gen_tps"] for f in speed["files"]}
    usual = tps.get(cfg["files"][cfg["usual"]]["file"])
    out, unfaithful = {}, []
    if cfg.get("answers"):
        for x in ("vi", "en"):
            d = res.mean("stand-in", "kld", x)
            if d is None or d > FAITHFUL:
                unfaithful.append(f"{cfg['answers']} is no fair stand-in for the original in {P.LANG[x]} (distance {'missing' if d is None else f'{d:.4f}'})")
    for b, f in cfg["files"].items():
        if "against" not in f:
            continue
        why, size = [*unfaithful], res.bytes(b)
        if checks[b]["verdict"] not in S.LEVELS[:2]:
            why.append(f"the check says: {checks[b]['verdict']}")
        if size is None or size > f["target_mb"] * 1e6:
            why.append("the file is larger than its target")
        why += [f"against {f['against']}: {w}" for w in significant(res, b, f["against"], f["rule"] == "better")]
        ratio = tps[f["file"]] / usual if usual and f["file"] in tps else None
        if ratio is None:
            why.append("the writing speed is missing")
        elif ratio < SPEED:
            why.append(f"writes at {100 * ratio:.0f}% of the speed of the usual 4-bit")
        loss = {}
        for x in ("vi", "en"):
            ds = [res.draws([b, cfg["usual"]], t, x) for t in E.TASKS]
            if not any(d is None for d in ds):
                loss[x] = {"change": sum(res.mean(b, t, x) - res.mean(cfg["usual"], t, x) for t in E.TASKS) / 4,
                           "ci": P.interval(sum(d[:, 0] - d[:, 1] for d in ds) / 4)}
        out[b] = {"publish": not why, "why": why, "speed_ratio": ratio, "loss": loss, "verdict": checks[b]["verdict"]}
    return out


def write(cfg, root=R.ROOT, data=None) -> dict:
    folder = Path(root) / cfg["results"]
    builds = [reference(cfg), *cfg["files"]]
    res = P.Results(folder, data or R.ROOT / "data", builds=builds)
    res.broken = [b for b in res.broken if "BF16 against itself" not in b]
    checks = {b: json.loads((folder / "checks" / f"{b}.json").read_text()) for b in cfg["files"]}
    speed = json.loads((folder / "speed.json").read_text())
    tps = {f["file"]: f for f in speed["files"]}
    j = judge(cfg, res, checks, speed)
    name = {b: f["file"].removesuffix(".gguf") for b, f in cfg["files"].items()} | {"bf16": "Original, BF16", "stand-in": f"{Path(cfg.get('answers', '')).stem}, in place of the original"}
    fmt = lambda v, n=1: P.MISSING if v is None else f"{v:.{n}f}"
    four = lambda b, x: None if None in (v := [res.mean(b, t, x) for t in E.TASKS]) else sum(v) / 4
    out = [f"# {cfg['model']}", "", f"Rule: [{cfg['contract']}](../../{cfg['contract']}), fixed before the first result. All files of ours were made with "
           "`noospress press`, nothing adjusted by hand.", "", "## Which files are published", ""]
    out += P.table(["", "file", "published", "verdict of the check", "writing speed, of the usual 4-bit", "why"],
                   [[b, f"`{name[b]}`", "**yes**" if d["publish"] else "**no**", d["verdict"],
                     P.MISSING if d["speed_ratio"] is None else f"{100 * d['speed_ratio']:.0f}%", "; ".join(d["why"]) or "all conditions met"] for b, d in j.items()])
    out += ["## Scores", "", f"Test half. Speed and memory: {speed['cpu']}, {speed['threads']} threads, mean of {speed['rounds']} rounds.", ""]
    rows = []
    for b in builds:
        s = tps.get(cfg["files"].get(b, {}).get("file"))
        rows.append([f"`{name[b]}`", P.mb(res, b), fmt(four(b, "vi")), fmt(four(b, "en")), *(fmt(res.mean(b, "kld", x), 3) if b != "bf16" else "0" for x in ("vi", "en")),
                     *((fmt(s["gen_tps"]), fmt(s["prompt_tps"]), fmt(s["peak_rss_mb"], 0)) if s else ("", "", ""))])
    out += P.table(["file", "MB", "four tasks, vi", "four tasks, en", "distance, vi", "distance, en", "writing, tokens/s", "prompt, tokens/s", "peak memory, MB"], rows)
    out += P.table(["file", *(f"{t}, {x}" for t in E.TASKS for x in ("vi", "en"))],
                   [[f"`{name[b]}`", *(fmt(res.mean(b, t, x)) for t in E.TASKS for x in ("vi", "en"))] for b in builds])
    out += ["## Against Unsloth's file, with intervals", ""]
    rows = []
    for b in j:
        for x in ("vi", "en"):
            u = cfg["files"][b]["against"]
            k = P.compare(res, b, u, "kld", x)
            rows.append([b, u, P.LANG[x], f"{100 * (k['ratio'] - 1):+.0f}% [{100 * (k['ratio_ci'][0] - 1):+.0f}, {100 * (k['ratio_ci'][1] - 1):+.0f}]" if k else P.MISSING,
                         *(f"{c['diff']:+.1f} {P.ci(c['ci'])}" if (c := P.compare(res, b, u, t, x)) else P.MISSING for t in E.TASKS)])
    out += P.table(["ours", "against", "language", "distance", *E.TASKS], rows)
    out += ["## Points lost against the usual 4-bit", "", "Mean of the four tasks. The promise was at most 1 point at 20% less size (file A).", ""]
    out += P.table(["file", "Vietnamese", "English"], [[b, *(f"{d['loss'][x]['change']:+.2f} {P.ci(d['loss'][x]['ci'], 2)}" if x in d["loss"] else P.MISSING
                                                              for x in ("vi", "en"))] for b, d in j.items()])
    sig = lambda b, x, s: S.LEVELS.index(checks[b]["langs"][x]["signals"][s]["level"])
    pairs = [(b, x, max(sig(b, x, "broken"), sig(b, x, "kld")), sig(b, x, "lost")) for b in cfg["files"] for x in ("vi", "en")]
    out += ["## Blind test of the limits of the check", "",
            f"Broken answers and distance alone give the same level as the points lost in {sum(p == q for *_, p, q in pairs)} of {len(pairs)} cases, "
            f"are milder in {sum(p < q for *_, p, q in pairs)} and stricter in {sum(p > q for *_, p, q in pairs)}.", ""]
    out += P.table(["file", "verdict", "language", "broken answers", "distance", "points lost"],
                   [[f"`{name[b]}`", checks[b]["verdict"], P.LANG[x], *(f"{S.show(s, d := checks[b]['langs'][x]['signals'][s])}: {d['level']}" for s in S.LIMITS)]
                    for b in cfg["files"] for x in ("vi", "en")])
    holes = [f"{b}: {t} {x}, {len(h)} items" for b in builds for t, x, s in res.expected if s == "test" and (b, t) != ("bf16", "kld") and (h := res.holes(b, t, x, s))]
    out += ["## Missing or inconsistent", "", *([f"- {m}" for m in (*holes, *res.broken)] or ["Nothing."])]
    (folder / "REPORT.md").write_text("\n".join(out) + "\n")
    E.write_json(folder / "summary.json", j)
    return j


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--collect", nargs="+", help="the output folder of the session, or of all sessions in order")
    a = p.parse_args(argv)
    cfg = config(a.name)
    if a.collect:
        collect(cfg, [Path(c) for c in a.collect])
    for b, d in write(cfg).items():
        print(b, "publish" if d["publish"] else "no", d["verdict"], "; ".join(d["why"]))


if __name__ == "__main__":
    main()
