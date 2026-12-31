"""Applies the decision rule of CONTRACT.md to results/raw and writes the report.

  python -m noospress.report --results results --data data

Writes results/REPORT.md, results/summary.json and results/cards/<build>.md. What was not measured is shown as
missing, is never filled in, and keeps the verdict from being "go on".
"""
import argparse
import json
import math
import zlib
from pathlib import Path

import numpy as np

from . import evaluate as E

POINTS = {"s768": (768, "unsloth-UD-IQ2_XXS"), "s860": (860, "unsloth-UD-IQ2_M"),
          "s932": (932, "unsloth-UD-IQ3_XXS"), "s1024": (1024, "unsloth-Q3_K_S")}
MATRICES = ("en", "vi", "mix")
CONTROL, REF, Q4 = "unsloth", "bf16", "unsloth-Q4_K_M"
BUILDS = [REF, Q4, *(u for _, u in POINTS.values()), *(f"{p}-{m}" for p in POINTS for m in (*MATRICES, CONTROL))]
PROMISE_POINT, PROMISE_SIZE, PROMISE_LOSS = "s1024", 0.8, 1.0
GUARD_KLD, WINS_NEEDED = 1.02, 2
SEED, DRAWS = 20261231, 10_000
SELF_KLD = 0.002  # BF16 measured against itself must give about zero, otherwise the KLD numbers mean nothing
SPEED_KEYS = ("build", "cpu", "threads", "prompt_tps", "prompt_tps_sd", "gen_tps", "gen_tps_sd", "peak_rss_mb", "file_mb")
LANG = {"vi": "Vietnamese", "en": "English"}
MISSING = "missing"


def point_of(build: str) -> str | None:
    head = build.split("-")[0]
    return head if head in POINTS else next((p for p, (_, u) in POINTS.items() if u == build), None)


class Results:
    """Everything that was measured, and a list of what is missing or does not fit together."""

    def __init__(self, results, data, builds=BUILDS):
        self.dir, self.scores, self.groups = Path(results), {}, {}
        self.missing, self.broken, self.failed = [], [], []
        self.expected = {("kld", x, s): E.kld_ids(s) for x in E.LANGS for s in E.SPLITS}
        for t in E.TASKS:
            try:
                items = E.load_items(data, t)
            except (OSError, ValueError, E.EvalError) as e:
                self.missing.append(f"the list of {t} items cannot be read: {e}")
                items = []
            for x in E.LANGS:
                for s in E.SPLITS:
                    self.expected[(t, x, s)] = [i["id"] for i in items if (i["lang"], i["split"]) == (x, s)]
                if items and not self.expected[(t, x, "test")]:
                    self.missing.append(f"there are no {t} test items in {LANG[x]}")
        prompts, bases = {}, {}
        for path in sorted((self.dir / "raw").glob("*.jsonl")):  # not *.speed.json, not *.meta.json
            self._read(path, prompts, bases)
        for (t, x, i), seen in prompts.items():
            if len(seen) > 1:
                self.broken.append(f"{t} {x} {i}: the builds did not all get the same prompt")
        for (x, s), seen in bases.items():
            if len(seen) > 1:
                self.broken.append(f"the {s} KLD in {LANG[x]} was measured against different reference files")
        self.meta = {b: self._json(self.dir / "raw" / f"{b}.meta.json") or {} for b in builds}
        self.speed = {b: self._speed(b) for b in builds}
        for b in builds:
            self.failed += [{"build": b, **f} for f in self.meta[b].get("failed", [])]
            if d := self._json(self.dir / "failed" / f"{b}.json"):
                self.failed.append({"build": b, "error": str(d.get("error", "")).strip().rpartition("\n")[2]})
            holes = [f"{t} {x} {s} {len(m)} of {len(self.expected[(t, x, s)])}" for (t, x, s) in self.expected
                     if (m := self.holes(b, t, x, s))]
            if holes:
                self.missing.append(f"{b}: " + ", ".join(holes))
            if self.bytes(b) is None:
                self.missing.append(f"{b}: file size")
        for x in E.LANGS:
            m = self.mean(REF, "kld", x)
            if m is not None and m > SELF_KLD:
                self.broken.append(f"BF16 against itself has a KLD of {m:.4f} in {LANG[x]}, it should be about 0")

    @staticmethod
    def _json(path):
        try:
            d = json.loads(path.read_text())
            return d if isinstance(d, dict) else None
        except (OSError, ValueError):
            return None

    def _read(self, path, prompts, bases):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            try:
                d = json.loads(line)
                key, i, score = (d["build"], d["task"], d["lang"], d["split"]), d["id"], d["score"]
            except (ValueError, KeyError, TypeError):
                self.broken.append(f"{path.name}:{n} is not a result line")
                continue
            if d["build"] != path.stem:
                self.broken.append(f"{path.name}:{n} belongs to {d['build']}")
                continue
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                continue  # no number: stays missing
            here = self.scores.setdefault(key, {})
            if i in here:
                self.broken.append(f"{path.name}:{n}: {d['task']} {d['lang']} {i} is there twice")
                continue
            here[i] = float(score)
            out = d.get("output") if isinstance(d.get("output"), dict) else {}
            if "prompt" in out:
                prompts.setdefault((d["task"], d["lang"], i), set()).add(out["prompt"])
            if "base" in out:
                bases.setdefault((d["lang"], d["split"]), set()).add(out["base"])
            if "group" in out:
                self.groups[(d["task"], d["lang"], i)] = out["group"]

    def _speed(self, build):
        d = self._json(self.dir / "raw" / f"{build}.speed.json")
        if not d or any(k not in d for k in SPEED_KEYS) or d["build"] != build:
            return None
        ok = all(isinstance(d[k], (int, float)) and math.isfinite(d[k]) for k in SPEED_KEYS[2:])
        return d if ok and d["prompt_tps"] > 0 and d["gen_tps"] > 0 else None

    def bytes(self, build) -> int | None:
        for d, k in ((self.meta[build], "model_bytes"), (self._json(self.dir / "builds" / f"{build}.json") or {}, "bytes")):
            if isinstance(d.get(k), int):
                return d[k]
        return None

    def holes(self, build, task, lang, split) -> list[str]:
        have = self.scores.get((build, task, lang, split), {})
        return [i for i in self.expected[(task, lang, split)] if i not in have]

    def values(self, build, task, lang, split="test"):
        """Scores in the order of the expected items, or None when even one is missing."""
        ids = self.expected[(task, lang, split)]
        if not ids or self.holes(build, task, lang, split):
            return None
        have = self.scores[(build, task, lang, split)]
        return np.array([have[i] for i in ids])

    def mean(self, build, task, lang, split="test"):
        v = self.values(build, task, lang, split)
        return None if v is None else float(v.mean())

    def draws(self, builds, task, lang, split="test"):
        """Bootstrap means, one column for each build. The same items are drawn for all builds (paired), and items
        about one passage are drawn together. None when a build has a missing item."""
        cols = [self.values(b, task, lang, split) for b in builds]
        if any(c is None for c in cols):
            return None
        ids = self.expected[(task, lang, split)]
        names = [self.groups.get((task, lang, i), i) for i in ids]
        index = {g: n for n, g in enumerate(dict.fromkeys(names))}
        sums = np.zeros((len(index), len(cols) + 1))
        for r, g in enumerate(names):
            sums[index[g]] += [*(c[r] for c in cols), 1]
        rng = np.random.default_rng([SEED, zlib.crc32(f"{task}/{lang}/{split}".encode())])
        g = len(index)
        total = np.concatenate([rng.multinomial(g, np.full(g, 1 / g), size=1000) @ sums for _ in range(DRAWS // 1000)])
        return total[:, :-1] / total[:, -1:]


def interval(d) -> list[float]:
    return [float(x) for x in np.percentile(d, [2.5, 97.5])]


def compare(res: Results, ours, theirs, task, lang) -> dict | None:
    """Ours minus theirs on test, with its paired 95% interval."""
    d = res.draws([ours, theirs], task, lang)
    if d is None:
        return None
    a, b = res.mean(ours, task, lang), res.mean(theirs, task, lang)
    out = {"ours": a, "theirs": b, "diff": a - b, "ci": interval(d[:, 0] - d[:, 1])}
    if task == "kld":
        out |= {"ratio": a / b if b else None, "ratio_ci": interval(d[:, 0] / d[:, 1]) if (d[:, 1] > 0).all() else None}
    return out


def judge_point(res: Results, point: str) -> dict:
    """Pick the matrix on dev, then test the pick against Unsloth's file on test."""
    unsloth = POINTS[point][1]
    dev = {m: res.mean(f"{point}-{m}", "kld", "vi", "dev") for m in MATRICES}
    dev_en = {m: res.mean(f"{point}-{m}", "kld", "en", "dev") for m in MATRICES}
    dev_en["unsloth"] = res.mean(unsloth, "kld", "en", "dev")
    out = {"unsloth": unsloth, "target_mb": POINTS[point][0], "dev_kld_vi": dev, "dev_kld_en": dev_en, "pick": None,
           "state": "undecided", "why": []}
    if None in dev.values() or None in dev_en.values():
        out["why"] = [f"the dev KLD of {point}-{m} is missing" for m in MATRICES if dev[m] is None or dev_en[m] is None]
        if dev_en["unsloth"] is None:
            out["why"].append(f"the English dev KLD of {unsloth} is missing")
        return out
    # Lowest Vietnamese KLD among the matrices that keep English on dev; if none does, the lowest Vietnamese KLD.
    keeps = [m for m in MATRICES if dev_en[m] <= GUARD_KLD * dev_en["unsloth"]]
    out["pick"] = f"{point}-{min(keeps or MATRICES, key=dev.get)}"
    return {**out, **judge_build(res, point, out["pick"])}


def judge_build(res: Results, point: str, pick: str) -> dict:
    """The test of rules 2 and 3 for one build against Unsloth's file at the point."""
    target, unsloth = POINTS[point]
    out = {}
    out["kld"] = {x: compare(res, pick, unsloth, "kld", x) for x in ("vi", "en")}
    out["tasks"] = {t: {x: compare(res, pick, unsloth, t, x) for x in ("vi", "en")} for t in E.TASKS}
    size = res.bytes(pick)
    out["bytes"] = size
    lost, unknown = [], []
    vi, en = out["kld"]["vi"], out["kld"]["en"]
    if size is None:
        unknown.append("the file size is missing")
    elif size > target * 1e6:
        lost.append(f"the file is larger than the target ({size / 1e6:.1f} MB)")
    if vi is None:
        unknown.append("Vietnamese KLD is missing")
    elif not vi["ci"][1] < 0:
        lost.append("Vietnamese KLD is not clearly lower than Unsloth's")
    if en is None or en["ratio_ci"] is None:
        unknown.append("English KLD is missing")
    elif en["ratio_ci"][1] > GUARD_KLD:
        lost.append(f"guard: English KLD may be up to {100 * (en['ratio_ci'][1] - 1):.1f}% above Unsloth's (limit 2%)")
    for t in E.TASKS:
        for x, c in out["tasks"][t].items():
            if c is None:
                unknown.append(f"{t} in {LANG[x]} is missing")
            elif c["ci"][1] < 0:
                lost.append(f"guard: {t} in {LANG[x]} is significantly worse ({c['diff']:+.1f} points)")
    out["state"] = "no win" if lost else "undecided" if unknown else "win"
    out["why"] = lost + unknown
    return out


def judge_promise(res: Results, pick: str | None) -> dict:
    """At least 20% lighter than Q4_K_M and at most 1 point lost per language, at s1024."""
    out = {"build": pick, "state": MISSING, "size_ratio": None, "size_ok": None, "loss": {}}
    if not pick:
        return out
    a, b = res.bytes(pick), res.bytes(Q4)
    if a and b:
        out |= {"size_ratio": a / b, "size_ok": a <= PROMISE_SIZE * b}
    for base in (Q4, REF):
        out["loss"][base] = {}
        for x in ("vi", "en"):
            ds = [res.draws([pick, base], t, x) for t in E.TASKS]
            if any(d is None for d in ds):
                out["loss"][base][x] = None
                continue
            diff = float(np.mean([res.mean(pick, t, x) - res.mean(base, t, x) for t in E.TASKS]))
            ci = interval(np.mean([d[:, 0] - d[:, 1] for d in ds], axis=0))
            state = "kept" if ci[0] >= -PROMISE_LOSS else "broken" if diff < -PROMISE_LOSS else "not shown"
            out["loss"][base][x] = {"change": diff, "ci": ci, "state": state}
    langs = list(out["loss"][Q4].values())
    if out["size_ok"] is False or any(c and c["state"] == "broken" for c in langs):
        out["state"] = "broken"
    elif out["size_ok"] is None or None in langs:
        out["state"] = MISSING
    else:
        out["state"] = "kept" if all(c["state"] == "kept" for c in langs) else "not shown"
    return out


def judge(res: Results) -> dict:
    points = {p: judge_point(res, p) for p in POINTS}
    states = [p["state"] for p in points.values()]
    wins, open_ = states.count("win"), states.count("undecided")
    if res.broken:
        verdict = "INCOMPLETE"
    elif wins + open_ < WINS_NEEDED:
        verdict = "STOP"  # certain already, whatever the missing data would say
    elif res.missing or open_:
        verdict = "INCOMPLETE"
    else:
        verdict = "GO ON"
    return {"verdict": verdict, "wins": wins, "undecided": open_, "points": points,
            "promise": judge_promise(res, points[PROMISE_POINT]["pick"])}


# ---------- speed ----------
def speed_vs(res: Results, build, other) -> dict | None:
    """Speed relative to another build, only when both ran on the same CPU model with the same threads."""
    a, b = res.speed[build], res.speed[other]
    if not a or not b or (a["cpu"], a["threads"]) != (b["cpu"], b["threads"]):
        return None
    out = {}
    for k in ("prompt", "gen"):
        x, y = a[f"{k}_tps"], b[f"{k}_tps"]
        gap = 2 * math.hypot(a[f"{k}_tps_sd"], b[f"{k}_tps_sd"])
        out[k] = {"ratio": x / y, "state": "same" if abs(x - y) <= gap else "faster" if x > y else "slower"}
    return out


def speed_note(res: Results, build) -> str:
    """One plain sentence about size and speed next to Q4_K_M."""
    if build == Q4:
        return ""
    if not res.speed[build] or not res.speed[Q4]:
        return "Speed next to Q4_K_M: missing."
    v = speed_vs(res, build, Q4)
    if v is None:
        return "Speed next to Q4_K_M: not comparable, the CPU model or the threads differ."
    slow = [f"{name} {100 * (1 - v[k]['ratio']):.0f}% slower" for k, name in (("prompt", "reading the prompt"), ("gen", "writing"))
            if v[k]["state"] == "slower"]
    a, b = res.bytes(build), res.bytes(Q4)
    if not slow:
        return "Not slower than Q4_K_M."
    if a and b and a < b:
        return f"**Smaller but slower than Q4_K_M**: {', '.join(slow)}."
    return f"Slower than Q4_K_M: {', '.join(slow)}."


# ---------- text ----------
def num(v, digits=1) -> str:
    return MISSING if v is None else f"{v:.{digits}f}"


def cell(res, build, task, lang) -> str:
    v = res.mean(build, task, lang)
    if v is not None:
        return f"{v:.4f}" if task == "kld" else f"{v:.1f}"
    want = len(res.expected[(task, lang, "test")])
    have = want - len(res.holes(build, task, lang, "test"))
    return f"{MISSING} ({have} of {want})" if have else MISSING


def ci(c, digits=1, scale=1.0) -> str:
    return f"[{c[0] * scale:+.{digits}f}, {c[1] * scale:+.{digits}f}]"


def table(head, rows) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows), ""]


def mb(res, build) -> str:
    b = res.bytes(build)
    return MISSING if b is None else f"{b / 1e6:.1f}"


def speed_cells(res, build) -> list[str]:
    s = res.speed[build]
    if not s:
        return [MISSING] * 4
    return [f"{s['prompt_tps']:.1f} ± {s['prompt_tps_sd']:.1f}", f"{s['gen_tps']:.1f} ± {s['gen_tps_sd']:.1f}",
            f"{s['peak_rss_mb']:.0f}", f"{s['cpu']}, {s['threads']} threads"]


def card(res: Results, build: str) -> str:
    p = point_of(build)
    unsloth = POINTS[p][1] if p else None
    cols = list(dict.fromkeys(x for x in (build, unsloth, REF) if x))
    fast = list(dict.fromkeys(x for x in (build, unsloth, Q4) if x))
    lines = [f"# {build}", ""]
    if build.startswith("s"):
        m = build.split("-")[1]
        lines += [f"Our build at {POINTS[p][0]} MB with the importance matrix `{m}`"
                  + (" (Unsloth's published matrix, our recipe: a control)." if m == CONTROL else "."), ""]
    rows = [["Size, MB", *(mb(res, b) for b in cols)]]
    for x in ("vi", "en"):
        rows.append([f"{LANG[x]}: KLD to BF16 (lower is better)", *(cell(res, b, "kld", x) for b in cols)])
        rows += [[f"{LANG[x]}: {t}", *(cell(res, b, t, x) for b in cols)] for t in E.TASKS]
    lines += ["## Quality", "", "Test items only. Task scores are points from 0 to 100; translation is chrF++.", ""]
    lines += table(["", *cols], rows)
    lines += ["## Speed on CPU only", ""]
    cells = {b: speed_cells(res, b) for b in fast}
    lines += table(["", *fast], [[name, *(cells[b][i] for b in fast)] for i, name in enumerate(
        ("Prompt, tokens/s", "Writing, tokens/s", "Peak memory, MB", "CPU"))])
    if unsloth not in (None, build) and res.speed[build] and res.speed[unsloth] and not speed_vs(res, build, unsloth):
        lines += [f"The speeds of {build} and {unsloth} are not comparable, the CPU model or the threads differ.", ""]
    lines += [x for x in (speed_note(res, build),) if x]
    bad = [f for f in res.failed if f["build"] == build]
    if bad:
        lines += ["", "## Failed", "", f"{len(bad)} items or steps failed. First: {bad[0]}"]
    return "\n".join(lines).rstrip() + "\n"


def report(res: Results, j: dict) -> str:
    say = {"GO ON": f"**Go on.** {j['wins']} of 4 points are a win with the guard; the rule asks for {WINS_NEEDED}.",
           "STOP": f"**Stop.** The rule failed: {j['wins']} of 4 points are a win with the guard, it asks for {WINS_NEEDED}.",
           "INCOMPLETE": f"**No verdict.** Data is missing or does not fit together, so \"go on\" is blocked. So far {j['wins']} "
                         f"of 4 points are a win and {j['undecided']} are undecided."}
    out = ["# Noospress step 1: results", "", say[j["verdict"]], ""]
    pr = j["promise"]
    text = {"kept": "**The promise is kept**", "broken": "**The promise is broken**",
            "not shown": "**The promise is not shown to hold**: the loss may be larger than 1 point",
            MISSING: "**The promise could not be checked**: data is missing"}[pr["state"]]
    out += [f"{text} (at least 20% lighter than Q4_K_M and at most 1 point lost per language, at {PROMISE_POINT}"
            + (f", build `{pr['build']}`)." if pr["build"] else ")."), ""]
    if pr["build"]:
        lighter = MISSING if pr["size_ratio"] is None else f"{100 * (1 - pr['size_ratio']):.2f}% lighter than Q4_K_M"
        out += [f"Size: {lighter}. Change in points, the mean of the four tasks, with its 95% interval:", ""]
        rows = [[LANG[x], *((f"{c['change']:+.2f} {ci(c['ci'], 2)}" if (c := pr["loss"][b][x]) else MISSING) for b in (Q4, REF))]
                for x in ("vi", "en")]
        out += table(["", "next to Q4_K_M (decides)", "next to BF16"], rows)

    out += ["## The four points", "", "The matrix is picked on dev: the lowest Vietnamese KLD among those with English KLD at most 2% above "
            "Unsloth's, or the lowest Vietnamese KLD if none has that. Everything else in this table is "
            "measured on test, next to Unsloth's file. Negative KLD is better.", ""]
    rows = []
    for p, d in j["points"].items():
        k = d.get("kld") or {}
        vi, en = k.get("vi"), k.get("en")
        rows.append([p, f"`{d['pick']}`" if d["pick"] else MISSING, f"`{d['unsloth']}`",
                     f"{vi['diff']:+.4f} {ci(vi['ci'], 4)}" if vi else MISSING,
                     f"{100 * (en['ratio'] - 1):+.1f}% {ci([r - 1 for r in en['ratio_ci']], 1, 100)}" if en and en["ratio_ci"] else MISSING,
                     f"**{d['state']}**", "; ".join(d["why"]) or "all conditions met"])
    out += table(["point", "pick", "Unsloth's file", "Vietnamese KLD, difference", "English KLD, relative", "result", "why"], rows)
    out += ["Dev KLD, used for the pick only:", ""]
    out += table(["point", "language", *MATRICES, "Unsloth's file"],
                 [row for p, d in j["points"].items() for row in (
                     [p, LANG["vi"], *(num(d["dev_kld_vi"][m], 4) for m in MATRICES), ""],
                     [p, LANG["en"], *(num(d["dev_kld_en"][m], 4) for m in (*MATRICES, "unsloth"))])])
    out += ["Points gained or lost next to Unsloth's file, on test:", ""]
    rows = []
    for p, d in j["points"].items():
        for x in ("vi", "en"):
            cs = [(d.get("tasks") or {}).get(t, {}).get(x) for t in E.TASKS]
            rows.append([p, LANG[x], *(f"{c['diff']:+.1f} {ci(c['ci'])}" if c else MISSING for c in cs)])
    out += table(["point", "language", *E.TASKS], rows)

    out += ["## All builds, on test", "", "KLD is the distance to BF16 in nats, lower is better. Tasks are points from 0 to 100, "
            "translation is chrF++. `-unsloth` builds use Unsloth's matrix with our recipe.", ""]
    for x in ("vi", "en"):
        out += [f"### {LANG[x]}", ""]
        out += table(["build", "MB", "KLD", *E.TASKS],
                     [[f"`{b}`", mb(res, b), *(cell(res, b, t, x) for t in ("kld", *E.TASKS))] for b in BUILDS])

    out += ["## Speed on machines without a GPU", "", "This does not change the verdict. Speeds are compared only between runs "
            "with the same CPU model and the same number of threads.", ""]
    rows = []
    for b in BUILDS:
        p = point_of(b)
        v = speed_vs(res, b, POINTS[p][1]) if p and POINTS[p][1] != b else None
        near = "" if not p or POINTS[p][1] == b else MISSING if not v else \
            f"prompt {v['prompt']['ratio']:.2f}x, writing {v['gen']['ratio']:.2f}x"
        rows.append([f"`{b}`", mb(res, b), *speed_cells(res, b), near, speed_note(res, b) if b != REF else ""])
    out += table(["build", "MB", "prompt, tokens/s", "writing, tokens/s", "peak memory, MB", "CPU", "next to Unsloth's file",
                  "next to Q4_K_M"], rows)

    out += ["## Missing, failed or inconsistent", ""]
    notes = [f"- Inconsistent: {x}" for x in res.broken[:50]] + [f"- Missing: {x}" for x in res.missing]
    slow = [b for b in BUILDS if b != REF and not res.speed[b]]
    notes += [f"- Missing, does not block the verdict: speed of {', '.join(slow)}"] if slow else []
    notes += [f"- Failed: {json.dumps(f, ensure_ascii=False)}" for f in res.failed[:50]]
    out += notes or ["Nothing."]
    out += ["", "## Method", "",
            f"- Intervals: paired bootstrap, {DRAWS} draws, seed {SEED}, 95% percentile interval. KLD is resampled by block of "
            f"{E.KLD_CTX} tokens, tasks by item, items about the same passage or document together.",
            f"- Win: the interval of the Vietnamese KLD difference is fully below 0. Guard: the upper end of the English KLD ratio "
            f"is at most {GUARD_KLD}, and no task in a language has an interval fully below 0.",
            "- The guard makes 8 task comparisons at each point without a correction, as the rule is written.",
            f"- KLD blocks in each language: {E.KLD_BLOCKS['dev']} dev and {E.KLD_BLOCKS['test']} test."]
    return "\n".join(out) + "\n"


def write(results, data) -> dict:
    res = Results(results, data)
    j = judge(res)
    scores = {b: {"bytes": res.bytes(b), "speed": res.speed[b],
                  **{s: {x: {t: res.mean(b, t, x, s) for t in ("kld", *E.TASKS)} for x in E.LANGS} for s in E.SPLITS}}
              for b in BUILDS}
    out = Path(results)
    (out / "cards").mkdir(parents=True, exist_ok=True)
    E.write_json(out / "summary.json", {**j, "missing": res.missing, "inconsistent": res.broken, "failed": res.failed,
                                        "bootstrap": {"seed": SEED, "draws": DRAWS}, "builds": scores})
    (out / "REPORT.md").write_text(report(res, j))
    for b in BUILDS:
        (out / "cards" / f"{b}.md").write_text(card(res, b))
    return j


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", default="results")
    p.add_argument("--data", default="data")
    a = p.parse_args(argv)
    j = write(a.results, a.data)
    print(f"{j['verdict']}: {j['wins']} wins, {j['undecided']} undecided; promise {j['promise']['state']}; see {a.results}/REPORT.md")


if __name__ == "__main__":
    main()
