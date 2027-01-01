"""Tries the rule of CONTRACT-3-check.md on every file of Qwen3.5-2B in results/raw and writes results/check/REPORT.md.

    python -m noospress.report_check --results results --data data
"""
import argparse
import json
from pathlib import Path

from . import evaluate as E
from . import report as R
from . import stability as S


def write(results, data) -> dict:
    raw, items = Path(results) / "raw", S.load_items(data)
    bf16 = S.read(raw / "bf16.jsonl")
    got = {p.stem: S.judge(bf16, S.read(p), items) for p in sorted(raw.glob("*.jsonl")) if p.stem != "bf16"}
    size = {b: json.loads((raw / f"{b}.meta.json").read_text())["model_bytes"] for b in got}
    order = sorted(got, key=lambda b: (-size[b], b))
    sig = lambda b, x, s: got[b]["langs"][x]["signals"][s]
    agree = [(b, x, max(S.LEVELS.index(sig(b, x, s)["level"]) for s in ("broken", "kld")), S.LEVELS.index(sig(b, x, "lost")["level"]))
             for b in order for x in E.LANGS]
    same = sum(p == q for *_, p, q in agree)
    kinds = sorted({k for j in got.values() for r in j["langs"].values() for k in r["flaws"]})
    total = {x: sum(len(bf16.get((t, x), {})) for t in S.GENERATED) for x in E.LANGS}
    out = [f"# The stability rule, tried on {len(got)} smaller files of Qwen3.5-2B", "",
           "The rule and its limits are in [CONTRACT-3-check.md](../../CONTRACT-3-check.md), fixed before any flaw was counted. Every file is "
           "compared with the original (BF16) on the `test` half. In brackets: 95% interval. Broken answers are the share of flawed answers "
           "minus the share of the original.", ""]
    out += R.table(["file", "MB", "verdict", *(f"{S.NAMES[s]}, {x}" for s in S.LIMITS for x in ("vi", "en"))],
                   [[f"`{b}`", f"{size[b] / 1e6:.0f}", f"**{got[b]['verdict']}**",
                     *(S.show(s, sig(b, x, s)) for s in S.LIMITS for x in ("vi", "en"))] for b in order])
    out += ["## Do the signals without an answer key say the same?", "",
            f"Broken answers and distance alone give the same level as the points lost in {same} of {len(agree)} cases ({len(got)} files, 2 languages). "
            f"They are stricter in {sum(p > q for *_, p, q in agree)} and milder in {sum(p < q for *_, p, q in agree)}.", ""]
    if same < len(agree):
        out += R.table(["file", "language", "without answer key", "points lost"],
                       [[f"`{b}`", R.LANG[x], S.LEVELS[p], S.LEVELS[q]] for b, x, p, q in agree if p != q])
    out += ["## Flaws by kind", "", f"Number of answers with the flaw, of {total['vi']} in Vietnamese and {total['en']} in English. An answer can have more than one.", ""]
    count = lambda j, x, k, who: j["langs"][x]["flaws"].get(k, {}).get(who, 0)
    first = got[order[0]]
    out += R.table(["file", *(f"{k}, {x}" for k in kinds for x in ("vi", "en"))],
                   [["`bf16`", *(str(count(first, x, k, "original")) for k in kinds for x in ("vi", "en"))],
                    *([f"`{b}`", *(str(count(got[b], x, k, "small")) for k in kinds for x in ("vi", "en"))] for b in order)])
    out += ["An example of a language flaw: a Vietnamese translation with Chinese words in it. The original does this too, so only the "
            "difference counts.", ""]
    notes = [f"- `{b}`: {n}" for b in order for n in got[b]["notes"]]
    out += ["## Missing", "", *(notes or ["Nothing."])]
    folder = Path(results) / "check"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "REPORT.md").write_text("\n".join(out) + "\n")
    E.write_json(folder / "summary.json", got)
    return {b: got[b] for b in order}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", default="results")
    p.add_argument("--data", default="data")
    a = p.parse_args(argv)
    for b, j in write(a.results, a.data).items():
        print(f"{b:22}{j['verdict']:12}{', '.join(j['because'])}")


if __name__ == "__main__":
    main()
