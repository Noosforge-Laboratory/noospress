"""The `noospress` command."""
from __future__ import annotations

import argparse
import sys

from . import __version__


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="noospress", description="Make a local AI model smaller, and measure what it lost. Built on llama.cpp.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("press", help="make a smaller GGUF file", description="Make a smaller GGUF file for Ollama, LM Studio and llama.cpp.")
    p.add_argument("model", help="a BF16 or F16 GGUF file, or org/repo on Hugging Face")
    p.add_argument("--size", required=True, help="how large the new file may be, for example 2.1GB")
    p.add_argument("--for", dest="goal", choices=("cpu", "quality"), default="cpu",
                   help="cpu: only types that a CPU computes fast (default); quality: all types, often slower on a CPU")
    p.add_argument("--mode", choices=("auto", "measured", "estimated"), default="auto",
                   help="measured: tries each tensor, needs a GPU; estimated: much faster, for a computer without one")
    p.add_argument("--lang", default="en,vi", help="built-in text to measure with: en,vi (default), en or vi")
    p.add_argument("--text", help="your own text file instead, in the languages you need")
    p.add_argument("--chunks", type=int, help="how many blocks of 512 tokens of the text to read")
    p.add_argument("--by", help="your name, written into the file")
    p.add_argument("--out", help="name of the new file")
    p.add_argument("--dry-run", action="store_true", help="only say what would happen")
    c = sub.add_parser("check", help="measure a smaller file against its original", description="Measure a smaller GGUF file, made by anyone, against its original.")
    c.add_argument("original", help="the BF16 or F16 file, or org/repo")
    c.add_argument("small", help="the smaller file, or org/repo:file.gguf")
    c.add_argument("--quick", action="store_true", help="a small part of the questions: finds a broken file, cannot prove a good one")
    c.add_argument("--lang", default="en,vi", help="en,vi (default), en, vi or none")
    c.add_argument("--small-only", action="store_true", help="measure the smaller file now and the original later")
    c.add_argument("--answers", help="a nearly lossless file, such as Q6_K or Q8_0, that answers the questions in place of an original that is too large")
    c.add_argument("--save-disk", action="store_true", help="with --answers: delete a downloaded original as soon as it is no longer needed")
    c.add_argument("--text", help="also measure the distance on your own text, for any language")
    c.add_argument("--out", help="folder for the results")
    v = sub.add_parser("speed", help="compare how fast files write on this CPU", description="Time GGUF files on this CPU, in turn and several times.")
    v.add_argument("files", nargs="+", help="files to compare; the first one is 100%%")
    v.add_argument("--threads", type=int, default=4)
    v.add_argument("--rounds", type=int, default=4, help="every second round goes backwards, so a busy computer hits all files alike")
    v.add_argument("--out", help="write the numbers to this JSON file")
    for x in (p, c, v):
        x.add_argument("--work", help="folder for downloads and scratch files (default ~/.cache/noospress)")
    a = ap.parse_args(argv)

    from .engine import EngineError
    from .evaluate import EvalError
    say = lambda *t: print(*t, flush=True)
    try:
        if a.do == "press":
            from .press import press
            press(a.model, a.size, a.goal, a.mode, a.out, a.by, a.lang, a.text, a.work, a.chunks, a.dry_run, say)
            return 0
        if a.do == "speed":
            from .speed import speed
            speed(a.files, a.threads, a.rounds, a.out, a.work, say)
            return 0
        from .check import check
        langs = () if a.lang == "none" else tuple(a.lang.split(","))
        if set(langs) - {"en", "vi"} or not langs and not a.text:
            raise EngineError("--lang can be en, vi, or none together with --text")
        got = check(a.original, a.small, langs=langs, quick=a.quick, text=a.text, out=a.out, work=a.work, say=say, small_only=a.small_only,
                    answers=a.answers, save_disk=a.save_disk)
        return 1 if got and got["verdict"] == "do not use" else 0
    except (EngineError, EvalError) as e:
        print(f"noospress: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nstopped; start the same command again to go on", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
