"""Is a smaller file still stable? Counts the flaws of CONTRACT-3-check.md and applies its limits."""
from __future__ import annotations

import functools
import json
import math
import re
import unicodedata
from pathlib import Path

import numpy as np

from . import evaluate as E

LEVELS = ("good", "careful", "do not use")
OPEN = "no problem found, but not everything was measured"
LIMITS = {"broken": (1.0, 5.0), "kld": (0.06, 0.25), "lost": (3.0, 10.0)}
GENERATED = ("translation", "tools", "longdoc")
WEAK_ORIGINAL = 30.0
DRAWS, SEED = 2000, 20270101


# ---------- flaws of one answer ----------

@functools.lru_cache(4096)
def loops(text: str) -> bool:
    """The end is the same piece at least 3 times in a row, over at least 60 characters. Digits count as equal."""
    t = re.sub(r"\d", "0", " ".join(text.split()))[-1200:]
    for p in range(1, len(t) // 3 + 1):
        k = max(3, math.ceil(60 / p))
        if p * k > len(t):
            continue
        tail = t[-p * k:]
        if tail == t[-p:] * k:
            return True
    return False


def _vietnamese(text: str) -> float:
    """Share of words with a letter that Vietnamese has and English does not."""
    ws = [w for w in E.words(text) if w[0].isalpha()]
    marked = sum(any(c in "ăâđêôơư" or unicodedata.decomposition(c) for c in w) for w in ws)
    return marked / len(ws) if ws else 0.0


def scripts(text: str) -> set[str]:
    """First word of the Unicode name of each letter, for example LATIN, CJK, CYRILLIC."""
    return {unicodedata.name(c, "?").split()[0] for c in set(text) if c.isalpha()}


def flaws(task: str, item: dict, output: dict) -> list[str]:
    text, out = output["text"], []
    if not any(c.isalnum() for c in text):
        return ["empty"]
    if loops(text):
        out.append("loop")
    elif output.get("stop") == "limit":
        out.append("endless")
    asked = json.dumps({k: v for k, v in item.items() if k not in ("reference", "answers", "expected")}, ensure_ascii=False)
    wrong = bool(scripts(text) - scripts(asked) - {"LATIN"})
    if task == "translation" and len(E.words(text)) >= 4:
        target = item.get("target_lang") or next(x for x in E.LANGS if x != item["source_lang"])
        share = _vietnamese(text)
        wrong |= share < 0.3 if target == "vi" else share > 0.3 if target == "en" else False
    if wrong:
        out.append("language")
    if task == "tools":
        names = {t.get("function", t).get("name") for t in item["tools"]}
        calls = E.parse_calls(text, item["tools"])
        torn = not calls and re.search(r"<(tool_call|function=|parameter=)", text)
        if torn or any(c["name"] not in names or not isinstance(c["arguments"], dict) for c in calls):
            out.append("format")
    return out


# ---------- one file against its original ----------

def read(path, split="test") -> dict:
    """{(task, lang): {id: line}} of a raw result file."""
    got: dict = {}
    for line in Path(path).read_text().splitlines():
        d = json.loads(line)
        if d["split"] == split:
            got.setdefault((d["task"], d["lang"]), {})[d["id"]] = d
    return got


def level(signal: str, value: float) -> str:
    low, high = LIMITS[signal]
    value = round(value, 6)  # 1.0000000001 is 1
    return LEVELS[0] if value <= low else LEVELS[1] if value <= high else LEVELS[2]


def _interval(values: list[np.ndarray]) -> list[float]:
    """95% bootstrap interval for the mean of the means of some groups of items."""
    rng = np.random.default_rng(SEED)
    means = [v[rng.integers(0, len(v), (DRAWS, len(v)))].mean(axis=1) for v in values]
    return [float(x) for x in np.percentile(np.mean(means, axis=0), (2.5, 97.5))]


def judge(original: dict, small: dict, items: dict, langs=E.LANGS) -> dict:
    """`original` and `small` from read(), `items` as {(task, lang, id): item}. Only items that both have are compared."""
    out = {"langs": {}, "notes": [], "answers": 0}
    for x in langs:
        r: dict = {"signals": {}, "flaws": {}, "tasks": {}}
        extra, lost = [], []
        for t in E.TASKS:
            a, b = original.get((t, x), {}), small.get((t, x), {})
            ids = sorted(a.keys() & b.keys())
            if a.keys() ^ b.keys():
                out["notes"].append(f"{t} {x}: {len(a.keys() ^ b.keys())} items were measured for one file only and are left out")
            if not ids:
                continue
            if t in GENERATED:
                for i in ids:
                    fa, fb = (flaws(t, items[(t, x, i)], d[i]["output"]) for d in (a, b))
                    extra.append(100.0 * (bool(fb) - bool(fa)))
                    for who, fl in (("original", fa), ("small", fb)):
                        for f in fl:
                            n = r["flaws"].setdefault(f, {"original": 0, "small": 0})
                            n[who] += 1
            sa, sb = (np.array([d[i]["score"] for i in ids]) for d in (a, b))
            r["tasks"][t] = {"original": float(sa.mean()), "small": float(sb.mean()), "items": len(ids)}
            if sa.mean() < WEAK_ORIGINAL:
                out["notes"].append(f"{t} {x}: the original itself scores {sa.mean():.0f}, so this task is left out")
            else:
                lost.append(sa - sb)
        if extra:
            r["signals"]["broken"] = {"value": float(np.mean(extra)), "ci": _interval([np.array(extra)]), "items": len(extra)}
            out["answers"] += len(extra)
        if k := small.get(("kld", x)):
            v = np.array([d["score"] for d in k.values()])
            r["signals"]["kld"] = {"value": float(v.mean()), "ci": _interval([v]), "items": len(v)}
        if lost:
            r["signals"]["lost"] = {"value": float(np.mean([d.mean() for d in lost])), "ci": _interval(lost), "items": sum(map(len, lost))}
        for s, d in r["signals"].items():
            d["level"] = level(s, d["value"])
        out["notes"] += [f"{x}: {NAMES[s]} was not measured" for s in LIMITS if s not in r["signals"]]
        out["langs"][x] = r
    seen = [(LEVELS.index(d["level"]), s, x) for x, r in out["langs"].items() for s, d in r["signals"].items()]
    worst = max((n for n, _, _ in seen), default=None)
    complete = all(s in r["signals"] for r in out["langs"].values() for s in LIMITS)
    out["verdict"] = None if worst is None else OPEN if worst == 0 and not complete else LEVELS[worst]
    out["because"] = [f"{NAMES[s]} ({x})" for n, s, x in seen if n == worst] if worst else []
    return out


NAMES = {"broken": "broken answers", "kld": "distance", "lost": "points lost"}
UNIT = {"broken": ("{:+.1f} points", 1), "kld": ("{:.3f}", 3), "lost": ("{:+.1f} points", 1)}


def show(signal: str, d: dict) -> str:
    f, n = UNIT[signal]
    return f"{f.format(d['value'])} [{d['ci'][0]:.{n}f}, {d['ci'][1]:.{n}f}]"


def load_items(data) -> dict:
    return {(t, i["lang"], i["id"]): i for t in E.TASKS for i in E.load_items(data, t)}
