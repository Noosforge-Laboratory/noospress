"""`noospress check`: measures a smaller file against its original and applies CONTRACT-3-check.md."""
from __future__ import annotations

import contextlib
import time
from pathlib import Path

from . import engine as E
from . import evaluate as V
from . import press as P
from . import recipe as R
from . import source as S
from . import stability as T

QUICK = {"reading": 24, "translation": 12, "tools": 16, "longdoc": 4}
QUICK_BLOCKS = {"dev": 10, "test": 10}
MIN_BLOCKS = 10
TOO_LONG = "exceeds the available context size"


def _own_text(cpu, bins, a, b, text: Path, work: Path, quick: bool, ngl: int, ref_bins, ref_ngl: int) -> list[float]:
    """Distance on a text that the user gives, in blocks of 512 tokens."""
    n = E.token_count(cpu, a, text, work / "tokenize.log") // V.KLD_CTX
    if n < MIN_BLOCKS:
        raise P.PressError(f"{text} has {n} blocks of 512 tokens, at least {MIN_BLOCKS} are needed")
    blocks = min(n, QUICK_BLOCKS["test"] if quick else V.KLD_BLOCKS["test"])
    data = work / "own"
    (data / "eval" / "kld").mkdir(parents=True, exist_ok=True)
    (data / "eval" / "kld" / "own.test.txt").write_bytes(text.read_bytes())
    k = V.Kld(bins, a, data, work, ngl=ngl, blocks={"dev": blocks, "test": blocks}, ref_bins=ref_bins, ref_ngl=ref_ngl)
    return k.measure(b, "own", "test", work / "kld-own.log")[0]


def check(original: str, small: str, *, langs=("en", "vi"), quick=False, text=None, out=None, work=None, say=print,
          small_only=False, answers=None, save_disk=False) -> dict | None:
    """Results stay in `out`, so a check that was stopped goes on where it was. `answers`: a nearly lossless file that answers the
    questions in place of an original that is too large for this computer. The distance is always measured to the original.
    `save_disk`: a downloaded original is deleted as soon as its predictions are written down."""
    work = Path(work or "~/.cache/noospress").expanduser()
    if save_disk and (text or not answers):
        raise P.PressError("--save-disk needs --answers and cannot be used with --text: both need the original until the end")
    a, b, c = S.find(original), S.find(small), S.find(answers) if answers else None
    here = P.machine(work)
    vram = sum(here["gpus"])
    place = lambda f: 999 if vram >= 1.1 * f.size + 3 * P.GB else "auto" if vram >= P.PART else 0    # layers on the GPU; "auto": as many as fit
    ngl = {"original": place(a), "small": place(b), **({"answers": place(c)} if c else {})}
    out = Path(out or f"{Path(b.record()['file']).stem}-check")
    out.mkdir(parents=True, exist_ok=True)
    blocks = QUICK_BLOCKS if quick else V.KLD_BLOCKS
    need = max(V.base_size(250_000, n) for n in blocks.values()) * (len(langs) + bool(text))
    if need > here["disk_free"]:
        raise P.PressError(f"about {need / P.GB:.0f} GB of free disk space is needed in {work}, there is {here['disk_free'] / P.GB:.0f} GB")
    if ngl["original"] != 999:
        say("warning: no GPU that holds the original, so this is slow" + ("" if quick else ". Use --quick for a first look"))
    if ngl["original"] != 999 and a.size + P.GB > here["ram_free"] + (vram if ngl["original"] else 0):
        say(f"warning: the original ({a.size / P.GB:.1f} GB) does not fit in the free memory ({here['ram_free'] / P.GB:.1f} GB)")
    cpu = E.fetch_bins(work / "bin", False)
    bins = {who: E.fetch_bins(work / "bin", True) if n else cpu for who, n in ngl.items()}
    # the scratch files hold the distances to one original, so each original has its own folder
    scratch = work / f"{a.name}-{a.size}" / ("check-quick" if quick else "check")
    scratch.mkdir(parents=True, exist_ok=True)
    data, got, too_long = R.ROOT / "data", {}, set()
    models = work / "models"
    files = {"original": a.places(models)[0]}
    if save_disk:
        k = V.Kld(bins["original"], files["original"], data, scratch, ngl=ngl["original"], blocks=blocks)
        if not all(k.ready(x, "test") for x in langs):
            a.get(models)
            say("writing down the predictions of the original")
            for x in langs:
                k.base(x, "test")
        if not a.path:
            for f in a.places(models):
                f.unlink(missing_ok=True)
    else:
        a.get(models)
    files["small"] = b.get(models)
    if c and not small_only:
        files["answers"] = c.get(models)
    say("measuring", "a small part of the questions" if quick else "all questions")
    for who in ("small", "answers" if c else "original"):
        if who != "small" and small_only:
            say("the smaller file is measured; start again without --small-only for the verdict")
            return None
        build = (f"answers-{files[who].stem}" if who == "answers" else who) + ("-quick" if quick else "")
        if langs:
            t0 = time.monotonic()
            raw = (out if who == "small" else scratch) / f"{build}.jsonl"   # the original is measured once for all its smaller files
            with V.locked(scratch / "original.lock") if who != "small" else contextlib.nullcontext():
                meta = V.evaluate(build, files[who], data, bins[who], raw, scratch, files["original"], langs=langs,
                                  tasks=(V.TASKS if who == "original" else ("kld", *V.TASKS)), parallel=4 if ngl[who] else 1, ngl=ngl[who],
                                  ref_bins=bins["original"], ref_ngl=ngl["original"],
                                  splits=("test",), limit=QUICK if quick else None, kld_blocks=blocks)
            long = [f for f in meta["failed"] if TOO_LONG in f["error"]]
            too_long |= {(f["task"], f["lang"], f["id"]) for f in long}
            if len(long) < len(meta["failed"]):
                f = next(f for f in meta["failed"] if f not in long)
                raise P.PressError(f"{len(meta['failed']) - len(long)} questions could not be measured, first {f['task']} {f['id']}: {f['error']}")
            say(f"{who}: done in {(time.monotonic() - t0) / 60:.0f} minutes")
            got[who] = T.read(raw)
        else:
            got[who] = {}
    if text:
        langs = (*langs, "own")
        means = _own_text(cpu, bins["small"], files["original"], files["small"], Path(text), scratch, quick, ngl["small"], bins["original"], ngl["original"])
        got["small"][("kld", "own")] = {f"test-{i:03d}": {"score": v} for i, v in enumerate(means)}
    return conclude(got["answers" if c else "original"], got["small"], langs, out, original=a.record(), small_file=b.record(), sizes=(a.size, b.size),
                    answers=c.record() if c else None, too_long=too_long, quick=quick, say=say)


def conclude(full: dict, small: dict, langs, out: Path, *, original: dict, small_file: dict, sizes, answers=None, too_long=(), quick=False, say=print) -> dict:
    """The verdict and its two files from answers that are already measured."""
    j = T.judge(full, small, T.load_items(R.ROOT / "data"), langs)
    if answers:
        j["answers_from"] = {"file": answers["file"], "distance": {x: sum(d["score"] for d in full["kld", x].values()) / len(full["kld", x])
                                                                   for x in langs if ("kld", x) in full}}
        j["notes"].insert(0, f"`{answers['file']}` answered the questions in place of the original, which is too large for this computer. "
                          f"Its own distance to the original: {', '.join(f'{v:.4f} ({x})' for x, v in j['answers_from']['distance'].items())}")
    if too_long:
        j["notes"].insert(0, f"{len(too_long)} questions are too long for this model ({V.SLOT_CTX} tokens) and were left out: "
                          + ", ".join(sorted({f"{t} {x}" for t, x, _ in too_long})))
    j |= {"quick": quick, "original": original, "small": small_file, "smaller_by": 1 - sizes[1] / sizes[0]}
    name = "check-quick" if quick else "check"
    E.write_json(out / f"{name}.json", j)
    (out / f"{name}.md").write_text(report(j))
    say(headline(j))
    say(f"details: {out / name}.md")
    return j


def headline(j: dict) -> str:
    verdict = j["verdict"]
    if j["quick"] and verdict == T.LEVELS[0]:
        verdict = "no problem found in a quick look"
    return f"verdict: {verdict}" + (f", because of {', '.join(j['because'])}" if j["because"] else "") + \
        (" (quick check: uncertain)" if j["quick"] else "")


def report(j: dict) -> str:
    names = {"en": "English", "vi": "Vietnamese", "own": "your text"}
    out = [f"# {j['small']['file']}", "", f"**{headline(j)[0].upper()}{headline(j)[1:]}**", "",
           f"Compared with `{j['original']['file']}`, {100 * j['smaller_by']:.0f}% smaller. Rule: "
           "[CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).", "",
           "| | language | measured [95% interval] | level | good up to | do not use above |", "|---|---|---|---|---|---|"]
    for x, r in j["langs"].items():
        for s, d in r["signals"].items():
            lo, hi = T.LIMITS[s]
            out.append(f"| {T.NAMES[s]} | {names[x]} | {T.show(s, d)} | {d['level']} | {lo} | {hi} |")
    out += ["", "Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next "
            "word moves away from the original (KLD). Points lost: mean of the tasks below.", "",
            "| task | language | original | this file | questions |", "|---|---|---|---|---|"]
    for x, r in j["langs"].items():
        out += [f"| {t} | {names[x]} | {d['original']:.1f} | {d['small']:.1f} | {d['items']} |" for t, d in r["tasks"].items()]
    flaws = [f"- {k}, {names[x]}: {n['small']} ({n['original']} in the original)" for x, r in j["langs"].items() for k, n in r["flaws"].items()]
    out += ["", "Flaws found:", "", *(flaws or ["- none"])]
    if j["notes"]:
        out += ["", "To know:", "", *(f"- {n}" for n in j["notes"])]
    return "\n".join(out) + "\n"
