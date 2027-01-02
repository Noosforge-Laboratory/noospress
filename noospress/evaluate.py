"""Measures one build: KLD against BF16 by block, reading, translation, tool calls and long documents.

  python -m noospress.evaluate --build s860-vi --model s860-vi.gguf --reference bf16.gguf \
      --data data --bin <llama.cpp folder> --work <large scratch folder> --out results/raw/s860-vi.jsonl

Writes one line per item, {build, task, lang, split, id, score, output}, as soon as it is measured, and
<build>.meta.json next to it. Run the same command again after a cut: finished items are kept, the rest is done.
Task scores are points from 0 to 100, KLD is in nats. An item that could not be measured gets no line: it is
listed under `failed` in the meta file and the exit code is 1.
"""
import argparse
import contextlib
import ctypes
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LANGS = ("en", "vi")
TASKS = ("reading", "translation", "tools", "longdoc")
SPLITS = ("dev", "test")
PROTOCOL = 1  # raise it when a prompt, a limit or a scoring rule changes: old and new lines never mix

# ---------- KLD blocks ----------
# eval/kld/<lang>.<split>.txt, the first 40 (dev) and 80 (test) blocks of 512 tokens. Every file is measured on its own.
KLD_CTX, KLD_BLOCKS = 512, {"dev": 40, "test": 80}

LIMITS = {"translation": 512, "tools": 512, "longdoc": 64}
SLOT_CTX = 8192


class EvalError(RuntimeError):
    pass


class ServerGone(EvalError):
    pass


def fit(ngl) -> str:
    """llama.cpp may choose the number of layers on the GPU only when we ask for that."""
    return "on" if ngl == "auto" else "off"


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def short(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def write_json(path, obj):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")
    tmp.replace(path)


# ---------- data ----------
FIELDS = {"reading": ("passage", "question", "choices", "answer"), "translation": ("source_lang", "source", "reference"),
          "tools": ("messages", "tools", "expected"), "longdoc": ("document", "question", "answers")}
GROUP = {"reading": "passage", "longdoc": "document"}


def load_items(data, task) -> list[dict]:
    """The items of one task, checked. Bad data stops the run: it must not turn into wrong answers."""
    path = Path(data) / "eval" / f"{task}.jsonl"
    items, seen = [], set()
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        it = json.loads(line)
        gone = [k for k in ("id", "lang", "split", *FIELDS[task]) if k not in it]
        if gone:
            raise EvalError(f"{path}:{n} has no {', '.join(gone)}")
        key = (it["lang"], it["id"])
        if it["lang"] not in LANGS or it["split"] not in SPLITS or key in seen:
            raise EvalError(f"{path}:{n} has a bad lang or split, or its id is there twice: {it['id']}")
        if task == "reading" and (len(it["choices"]) != 4 or it["answer"] not in (0, 1, 2, 3)):
            raise EvalError(f"{path}:{n} needs 4 choices and an answer from 0 to 3")
        if task == "longdoc" and not all(words(a) for a in it["answers"] or [""]):
            raise EvalError(f"{path}:{n} has an empty accepted answer")
        seen.add(key)
        items.append(it)
    if not items:
        raise EvalError(f"{path} is empty")
    return items


def pick(items: list[dict], n: int | None) -> list[dict]:
    """n items of each language and split, spread evenly."""
    if not n:
        return items
    groups: dict = {}
    for it in items:
        groups.setdefault((it["lang"], it["split"]), []).append(it)
    return [it for g in groups.values() for it in (g if len(g) <= n else [g[i * len(g) // n] for i in range(n)])]


def kld_ids(split: str, blocks=None) -> list[str]:
    return [f"{split}-{i:03d}" for i in range((blocks or KLD_BLOCKS)[split])]


# ---------- scoring ----------
PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


def _ngrams(text: str) -> list[Counter]:
    """Character 1- to 6-grams without spaces, then word 1- and 2-grams, as sacrebleu does for chrF++."""
    chars = "".join(text.split())
    out = [Counter(chars[i:i + n] for i in range(len(chars) - n + 1)) for n in range(1, 7)]
    toks = []
    for w in text.split():
        if len(w) > 1 and w[-1] in PUNCT:
            toks += [w[:-1], w[-1]]
        elif len(w) > 1 and w[0] in PUNCT:
            toks += [w[0], w[1:]]
        else:
            toks.append(w)
    return out + [Counter(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)) for n in (1, 2)]


def chrf(hyp: str, ref: str) -> float:
    """Sentence chrF++ (character order 6, word order 2, beta 2), 0 to 100, equal to sacrebleu's sentence_score."""
    prec = rec = 0.0
    orders = 0
    for h, r in zip(_ngrams(hyp), _ngrams(ref)):
        nh, nr = h.total(), r.total()
        if nh and nr:
            match = (h & r).total()
            prec, rec, orders = prec + match / nh, rec + match / nr, orders + 1
    if not orders or not prec + rec:
        return 0.0
    prec, rec = prec / orders, rec / orders
    return 100 * 5 * prec * rec / (4 * prec + rec)


def words(text: str) -> list[str]:
    """Lower-case words and numbers without punctuation. Vietnamese accents stay: they carry meaning."""
    return re.findall(r"\d+(?:[.,]\d+)*|[^\W\d_]+", unicodedata.normalize("NFC", str(text)).casefold())


def contains_answer(text: str, answers: list[str]) -> bool:
    hay = f" {' '.join(words(text))} "
    return any(f" {' '.join(words(a))} " in hay for a in answers)


def _schema(tools, name) -> dict:
    for t in tools:
        f = t.get("function", t)
        if f.get("name") == name:
            return (f.get("parameters") or {}).get("properties") or {}
    return {}


def _typed(value: str, spec: dict):
    """A parameter in the XML format is plain text; read it as JSON unless the tool asks for a string."""
    kind = spec.get("type")
    if kind == "string":
        return value
    try:
        return json.loads(value)
    except ValueError:
        return value


def parse_calls(text: str, tools: list[dict]) -> list[dict]:
    """The tool calls in raw model output: Qwen3.5's <function=..> format, or JSON inside <tool_call>."""
    calls = []
    for body in re.findall(r"<tool_call>(.*?)(?:</tool_call>|(?=<tool_call>)|$)", text, re.S):
        if m := re.search(r"<function=([^>\n]+)>(.*?)(?:</function>|$)", body, re.S):
            name = m[1].strip()
            props = _schema(tools, name)
            args = {k.strip(): _typed(re.sub(r"^\n|\n$", "", v), props.get(k.strip()) or {}) for k, v in
                    re.findall(r"<parameter=([^>\n]+)>(.*?)(?:</parameter>|(?=<parameter=)|$)", m[2], re.S)}
            calls.append({"name": name, "arguments": args})
            continue
        try:
            d = json.loads(body)
            args = d.get("arguments", d.get("parameters", {}))
            calls.append({"name": d["name"], "arguments": json.loads(args) if isinstance(args, str) else args})
        except (ValueError, KeyError, AttributeError, TypeError):
            calls.append({"name": None, "arguments": body.strip()})
    return calls


def _norm(v):
    """Same meaning, same value: 5, 5.0 and "5"; true and "True"; case and spaces at the ends or doubled."""
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = " ".join(unicodedata.normalize("NFC", v).casefold().split())
        return float(s) if re.fullmatch(r"[+-]?\d+(\.\d+)?", s) and not re.match(r"[+-]?0\d", s) else s
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    return v


def tool_match(calls: list[dict], expected: dict | None, tools: list[dict]) -> bool:
    """Exactly one call, the exact name, and equal arguments. An extra argument is accepted only when it is
    empty or repeats the default of the tool. With no expected name the right answer is no call at all."""
    if not expected or not expected.get("name"):
        return not calls
    if len(calls) != 1 or calls[0]["name"] != expected["name"] or not isinstance(calls[0]["arguments"], dict):
        return False
    got, want = calls[0]["arguments"], expected.get("arguments") or {}
    props = _schema(tools, expected["name"])
    for k in got.keys() - want.keys():
        spec = props.get(k) or {}
        if got[k] not in (None, "", [], {}) and not ("default" in spec and _norm(got[k]) == _norm(spec["default"])):
            return False
    return all(k in got and _norm(got[k]) == _norm(want[k]) for k in want)


# ---------- prompts ----------
NAMES = {"en": {"en": "English", "vi": "Vietnamese"}, "vi": {"en": "tiếng Anh", "vi": "tiếng Việt"}}
TEXT = {
    "en": {"reading": "Read the passage and answer the question.\n\nPassage:\n{passage}\n\nQuestion: {question}\n{choices}\n\n"
                      "Answer with one letter only: A, B, C or D.",
           "translation": "Translate this text from {src} to {dst}. Reply with the translation only.\n\n{source}",
           "longdoc": "Read the document and answer the question.\n\nDocument:\n{document}\n\nQuestion: {question}\n\n"
                      "Reply with the answer only, in as few words as possible."},
    "vi": {"reading": "Đọc đoạn văn rồi trả lời câu hỏi.\n\nĐoạn văn:\n{passage}\n\nCâu hỏi: {question}\n{choices}\n\n"
                      "Chỉ trả lời bằng một chữ cái: A, B, C hoặc D.",
           "translation": "Dịch văn bản sau từ {src} sang {dst}. Chỉ trả lời bằng bản dịch.\n\n{source}",
           "longdoc": "Đọc tài liệu rồi trả lời câu hỏi.\n\nTài liệu:\n{document}\n\nCâu hỏi: {question}\n\n"
                      "Chỉ trả lời bằng đáp án, càng ngắn càng tốt."},
}


def request_for(task: str, it: dict) -> dict:
    """The chat request of an item. The server renders it with the chat template of the GGUF, thinking off."""
    if task == "tools":
        body = {"messages": it["messages"],
                "tools": [t if "function" in t else {"type": "function", "function": t} for t in it["tools"]]}
    else:
        v = dict(it)
        if task == "reading":
            v["choices"] = "\n".join(f"{c}. {t}" for c, t in zip("ABCD", it["choices"]))
        if task == "translation":
            src = it["source_lang"]
            dst = it.get("target_lang") or next(x for x in LANGS if x != src)
            v.update(src=NAMES[it["lang"]][src], dst=NAMES[it["lang"]][dst])
        body = {"messages": [{"role": "user", "content": TEXT[it["lang"]][task].format(**v)}]}
    return {**body, "chat_template_kwargs": {"enable_thinking": False}}


# ---------- server ----------
def _die_with_parent():
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG: a killed notebook leaves no server behind


def bin_env(bins, gpu=None) -> dict:
    from .engine import bin_env as with_libraries
    env = with_libraries(bins)
    if gpu is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(gpu)
    return env


class Server:
    """One llama-server on 127.0.0.1 for one build. Leaving the `with` block stops that process and no other."""

    # Everything that a GGUF or a default could change between builds is fixed here.
    GREEDY = {"temperature": 0, "samplers": ["top_k"], "top_k": 1, "seed": 0, "repeat_penalty": 1.0,
              "presence_penalty": 0.0, "frequency_penalty": 0.0, "dry_multiplier": 0.0, "cache_prompt": False}

    def __init__(self, bins, model, log, *, parallel=4, slot_ctx=SLOT_CTX, gpu=None, ngl=999, threads=None, start_timeout=600):
        self.model, self.log, self.timeout = str(Path(model).resolve()), Path(log), start_timeout
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.cmd = [str(Path(bins) / "llama-server"), "-m", self.model, "--host", "127.0.0.1", "--port", str(self.port),
                    "-c", str(slot_ctx * parallel), "-np", str(parallel), "--no-kv-unified", "-b", "2048", "-ub", "512",
                    "-ngl", str(ngl), "--fit", fit(ngl), "--cache-ram", "0", "--ctx-checkpoints", "0", "--jinja",
                    "--no-ui", "--offline", *(["-t", str(threads)] if threads else [])]
        self.env = bin_env(bins, gpu)

    def __enter__(self):
        self.out = open(self.log, "ab")
        self.proc = subprocess.Popen(self.cmd, stdout=self.out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     env=self.env, preexec_fn=_die_with_parent)
        try:
            end = time.monotonic() + self.timeout
            while True:
                if self.proc.poll() is not None:
                    raise ServerGone(f"llama-server stopped with code {self.proc.returncode} while loading, see {self.log}")
                try:
                    if self._send("/health", None, 5).get("status") == "ok":
                        break
                except (OSError, ValueError):
                    pass
                if time.monotonic() > end:
                    raise ServerGone(f"llama-server was not ready after {self.timeout} s, see {self.log}")
                time.sleep(0.3)
            path = self._send("/props", None, 30).get("model_path")
            if path != self.model:
                raise ServerGone(f"port {self.port} serves another model: {path}")
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.out.close()

    def _send(self, path, body, timeout):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())

    def post(self, path, body, tries=3, timeout=900) -> dict:
        """The JSON answer. Anything else raises EvalError; it never becomes an empty answer."""
        for i in range(tries):
            try:
                got = self._send(path, body, timeout)
                if not isinstance(got, dict) or "error" in got:
                    raise EvalError(f"{path} answered with an error: {str(got)[:300]}")
                return got
            except urllib.error.HTTPError as e:
                err = f"{path} answered {e.code}: {e.read()[:300].decode(errors='replace')}"
                if e.code < 500:  # the request itself is refused, for example a prompt longer than the context
                    raise EvalError(err) from None
            except (OSError, ValueError) as e:
                err = f"{path} gave no usable answer: {e!r}"
            if self.proc.poll() is not None:
                raise ServerGone(f"llama-server stopped with code {self.proc.returncode}: {err}")
            time.sleep(i + 1)
        raise EvalError(err)

    def letters(self) -> list[int]:
        """Token ids of A, B, C and D as the first token of an answer."""
        ids = [self.post("/tokenize", {"content": c, "add_special": False})["tokens"] for c in "ABCD"]
        if any(len(x) != 1 for x in ids):
            raise EvalError(f"an answer letter is not one token in this model: {ids}")
        return [x[0] for x in ids]

    def render(self, req: dict) -> str:
        return self.post("/apply-template", req)["prompt"]

    def letter_logprobs(self, prompt: str, ids: list[int]) -> list[float]:
        """Log-probability of each answer letter as the next token, from the raw logits. A letter that is not
        among the most likely tokens is looked up in a longer list, at the end in the whole vocabulary."""
        ask = {**self.GREEDY, "prompt": prompt, "n_predict": 1}
        for n in (100, 5000, 10_000_000):
            r = self.post("/completion", {**ask, "n_probs": n})
            if not r.get("completion_probabilities") and "logit_bias" not in ask:
                # The server gives none when the first token is an end token or a part of a letter, like half of a Vietnamese "Đ".
                # Forcing an answer letter brings them back. They come from the raw logits, so the force does not change them.
                ask["logit_bias"] = [[ids[0], 1000.0]]
                r = self.post("/completion", {**ask, "n_probs": n})
            try:
                top = {t["id"]: t["logprob"] for t in r["completion_probabilities"][0]["top_logprobs"]}
            except (KeyError, IndexError, TypeError):
                raise EvalError("no token probabilities in the answer of the server") from None
            if all(i in top for i in ids):
                lp = [top[i] for i in ids]
                if all(isinstance(x, (int, float)) and math.isfinite(x) for x in lp):
                    return lp
                break
        raise EvalError("the server gives no finite probability for the answer letters")

    def complete(self, prompt: str, limit: int) -> dict:
        r = self.post("/completion", {**self.GREEDY, "prompt": prompt, "n_predict": limit})
        if not isinstance(r.get("content"), str) or r.get("stop_type") not in ("eos", "limit", "word") or r.get("truncated"):
            raise EvalError(f"unusable completion: stop_type {r.get('stop_type')}, truncated {r.get('truncated')}")
        return {"text": r["content"], "tokens": r.get("tokens_predicted"), "stop": r["stop_type"]}


def score_item(srv: Server, task: str, it: dict, ids: list[int] | None) -> tuple[float, dict]:
    req = request_for(task, it)
    prompt = srv.render(req)
    out = {"prompt": short(prompt)}  # lets the report check that every build got the same prompt
    if task in GROUP:
        out["group"] = short(it[GROUP[task]])  # items about one passage are resampled together
    if task == "reading":
        lp = srv.letter_logprobs(prompt, ids)
        pick = max(range(4), key=lp.__getitem__)
        return 100.0 * (pick == it["answer"]), {**out, "text": "ABCD"[pick], "logprobs": [round(x, 4) for x in lp]}
    out |= srv.complete(prompt, LIMITS[task])
    if task == "translation":
        nfc = [unicodedata.normalize("NFC", s).strip() for s in (out["text"], it["reference"])]
        return round(chrf(*nfc), 4), out
    if task == "tools":
        out["calls"] = parse_calls(out["text"], req["tools"])
        return 100.0 * tool_match(out["calls"], it["expected"], req["tools"]), out
    return 100.0 * contains_answer(out["text"], it["answers"]), out


# ---------- KLD with llama-perplexity ----------
# With --kl-divergence-base FILE alone, the tool saves the reference: "_logits_", int32 n_ctx, n_vocab, n_blocks,
# the tokens, then for the last 255 predictions of each block the log-probability of every token as uint16
# (plus 8 bytes of scale and offset). With --kl-divergence as well, it reads the tokens and the reference from FILE
# and prints one row per block. It returns 0 even when it stops half way, so file size and row count are checked.
ROW = re.compile(r"^\s*(\d+)((?:\s+\S+ ±\s+\S+(?: %)?){5})\s*$", re.M)


def base_size(n_vocab: int, blocks: int, ctx=KLD_CTX) -> int:
    row = 2 * ((n_vocab + 1) // 2) + 4
    return 20 + 4 * blocks * ctx + blocks * (ctx - 1 - ctx // 2) * row * 2


def block_means(stdout: str, blocks: int) -> list[float]:
    """Mean KLD of each block from the running means A_i that the tool prints: i*A_i - (i-1)*A_(i-1).

    A_i has 5 decimals, so block i (from 1) is known to within (2i-1)*0.5e-5: at worst 0.0008 for block 80. These
    errors cancel between neighbours: the mean over all blocks is known to within 0.5e-5."""
    rows = [(int(n), float(cells.split("±")[2].split()[-1])) for n, cells in ROW.findall(stdout)]
    if [n for n, _ in rows] != list(range(1, blocks + 1)):
        raise EvalError(f"llama-perplexity printed {len(rows)} block rows, expected {blocks}")
    if not all(math.isfinite(a) for _, a in rows):
        raise EvalError("llama-perplexity printed a KLD that is not a number")
    final = re.search(r"^Mean\s+KLD:\s+(\S+)", stdout, re.M)
    if not final or abs(float(final[1]) - rows[-1][1]) > 1.1e-5:
        raise EvalError("llama-perplexity did not print a final mean KLD that fits its last row")
    prev = [0.0] + [a for _, a in rows]
    return [i * prev[i] - (i - 1) * prev[i - 1] for i in range(1, blocks + 1)]


@contextlib.contextmanager
def locked(path):
    """Only one process at a time, so that two checks can share the results of one original."""
    with open(path, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


class Kld:
    """The base file of each language and split is made once from BF16 and reused by every build that shares `work`."""

    def __init__(self, bins, reference, data, work, *, gpu=None, ngl=999, threads=None, blocks=None, ref_bins=None, ref_ngl=None):
        self.bins, self.ref, self.data, self.work = Path(bins), Path(reference), Path(data), Path(work)
        self.env, self.blocks = bin_env(bins, gpu), blocks or KLD_BLOCKS
        self.opts = ["-c", str(KLD_CTX), "-b", str(KLD_CTX), "-ub", str(KLD_CTX),
                     "--offline", *(["-t", str(threads)] if threads else [])]
        # the original may be too large for a GPU that holds the smaller file
        self.ref_bins, self.ref_ngl = Path(ref_bins or bins), ngl if ref_ngl is None else ref_ngl
        self.ref_env, self.ngl = bin_env(self.ref_bins, gpu), ngl
        self._ref_sha = None

    def _run(self, args, log, ref=False) -> str:
        bins, ngl, env = (self.ref_bins, self.ref_ngl, self.ref_env) if ref else (self.bins, self.ngl, self.env)
        with open(log, "ab") as err:
            p = subprocess.run([str(bins / "llama-perplexity"), *args, *self.opts, "-ngl", str(ngl), "--fit", fit(ngl)], stdout=subprocess.PIPE, stderr=err,
                               stdin=subprocess.DEVNULL, env=env, preexec_fn=_die_with_parent)
        with open(log, "ab") as f:
            f.write(p.stdout)
        if p.returncode:
            raise EvalError(f"llama-perplexity stopped with code {p.returncode}, see {log}")
        return p.stdout.decode(errors="replace")

    def _header(self, path):
        with open(path, "rb") as f:
            if f.read(8) != b"_logits_":
                raise EvalError(f"{path} is not a base file")
            ctx, vocab, blocks = struct.unpack("<3i", f.read(12))
            tokens = f.read(4 * ctx * blocks)
        return ctx, vocab, blocks, hashlib.sha256(tokens).hexdigest()[:16]

    def _reference(self) -> str:
        """The hash of the original. It is written down, because the original may be deleted once its base files are there."""
        memo = self.work / "reference.json"
        if self.ref.exists():
            write_json(memo, {"file": self.ref.name, "sha256": (sha := sha256_file(self.ref))})
            return sha
        d = json.loads(memo.read_text()) if memo.exists() else {}
        if d.get("file") != self.ref.name:
            raise EvalError(f"the original {self.ref} is not there")
        return d["sha256"]

    def ready(self, lang: str, split: str) -> bool:
        """Is the base file there, so that the original is not needed?"""
        path, side = self.work / f"kld-{lang}.{split}.base", self.work / f"kld-{lang}.{split}.base.json"
        return path.exists() and side.exists() and json.loads(side.read_text())["bytes"] == path.stat().st_size

    def base(self, lang: str, split: str) -> tuple[Path, str]:
        with locked(self.work / "kld.lock"):
            return self._base(lang, split)

    def _base(self, lang: str, split: str) -> tuple[Path, str]:
        """The base file of one text and its key (reference model, text and tokens)."""
        name, blocks = f"{lang}.{split}", self.blocks[split]
        text = self.data / "eval" / "kld" / f"{name}.txt"
        path, side = self.work / f"kld-{name}.base", self.work / f"kld-{name}.base.json"
        self._ref_sha = self._ref_sha or self._reference()
        want = {"reference": self._ref_sha, "text": sha256_file(text), "blocks": blocks}
        if path.exists() and side.exists():
            info = json.loads(side.read_text())
            if {k: info.get(k) for k in want} == want and path.stat().st_size == info["bytes"]:
                return path, info["key"]
        side.unlink(missing_ok=True)
        path.unlink(missing_ok=True)
        need = 1.05 * base_size(250_000, blocks)
        if shutil.disk_usage(self.work).free < need:  # a small disk keeps one text at a time and makes the others again
            for f in self.work.glob("kld-*.base*"):
                f.unlink()
        free = shutil.disk_usage(self.work).free
        if free < need:
            raise EvalError(f"the base file for {name} may need {need / 1e9:.1f} GB, {self.work} has {free / 1e9:.1f} GB free")
        t = time.monotonic()
        self._run(["-m", str(self.ref), "-f", str(text), "--chunks", str(blocks), "--kl-divergence-base", str(path)],
                  self.work / f"kld-{name}.base.log", ref=True)
        if not path.exists() or path.stat().st_size < 20:
            raise EvalError(f"no base file for {name}: the text may be shorter than {blocks} blocks")
        ctx, vocab, got, tokens = self._header(path)
        size = path.stat().st_size
        if (ctx, got) != (KLD_CTX, blocks) or size != base_size(vocab, got):
            path.unlink()
            raise EvalError(f"bad base file for {name}: {got} of {blocks} blocks, {size} bytes "
                            f"instead of {base_size(vocab, blocks)} (text too short or disk full)")
        key = short(json.dumps([want, tokens]))
        write_json(side, {**want, "key": key, "bytes": size, "n_vocab": vocab, "seconds": round(time.monotonic() - t, 1)})
        return path, key

    def measure(self, model, lang: str, split: str, log) -> tuple[list[float], str]:
        path, key = self.base(lang, split)
        out = self._run(["-m", str(model), "--kl-divergence", "--kl-divergence-base", str(path)], log)
        return block_means(out, self.blocks[split]), key


# ---------- one build ----------
def read_done(path: Path, build: str) -> set:
    """Keys of the finished items. A last line that was cut is dropped from the file."""
    if not path.exists():
        return set()
    raw = path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        raw = raw[:raw.rfind(b"\n") + 1]
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(raw)
        tmp.replace(path)
    done = set()
    for n, line in enumerate(raw.decode().splitlines(), 1):
        d = json.loads(line)
        key = (d["task"], d["lang"], d["id"])
        if d["build"] != build or key in done:
            raise EvalError(f"{path}:{n} belongs to {d['build']} or is there twice")
        done.add(key)
    return done


def evaluate(build, model, data, bins, out, work, reference=None, *, tasks=("kld", *TASKS), langs=LANGS, parallel=4,
             gpu=None, ngl=999, threads=None, kld_blocks=None, splits=SPLITS, limit=None,
             ref_bins=None, ref_ngl=None) -> dict:
    """Measure what is not measured yet and return the meta information. `failed` in it is empty on success.

    `limit` ({task: n}) takes only n items of each language and split, spread evenly over the list."""
    model, out, work = Path(model), Path(out), Path(work)
    if out.name != f"{build}.jsonl":
        raise EvalError(f"the results of {build} belong in {build}.jsonl, not in {out.name}")
    if "kld" in tasks and reference is None:
        raise EvalError("KLD needs the BF16 file (--reference)")
    out.parent.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    meta_path = out.with_name(f"{build}.meta.json")
    items = {t: pick([it for it in load_items(data, t) if it["lang"] in langs and it["split"] in splits], (limit or {}).get(t))
             for t in tasks if t != "kld"}
    same = {"protocol": PROTOCOL, "model_sha256": sha256_file(model), "slot_ctx": SLOT_CTX, "parallel": parallel,
            "kld_blocks": kld_blocks or KLD_BLOCKS, "data": {}}
    for t in tasks:
        for f in [f"kld/{x}.{s}.txt" for x in langs for s in splits] if t == "kld" else [f"{t}.jsonl"]:
            same["data"][f] = sha256_file(Path(data) / "eval" / f)
    done = read_done(out, build)
    old = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if done:
        was = old.get("settings", {})
        diff = [k for k in same if k != "data" and was.get(k) != same[k]]
        diff += [f for f, h in same["data"].items() if was.get("data", {}).get(f, h) != h]
        if diff:
            raise EvalError(f"{out} was measured with other settings ({', '.join(diff)}): move it away to start again")
        same["data"] = {**was.get("data", {}), **same["data"]}
    # what an earlier run could not measure stays listed until it is measured
    fails = {(f["task"], f["lang"], f["id"]): f for f in old.get("failed", []) if (f["task"], f["lang"], f["id"]) not in done}
    meta = {"build": build, "status": "running", "settings": same, "model_bytes": model.stat().st_size,
            "failed": list(fails.values()), "seconds": old.get("seconds", {})}
    write_json(meta_path, meta)
    lock = threading.Lock()

    def fail(task, lang, id_, err):
        with lock:
            fails[(task, lang, id_)] = {"task": task, "lang": lang, "id": id_, "error": str(err)[:500]}

    def spent(task, t0):
        meta["seconds"][task] = round(meta["seconds"].get(task, 0) + time.monotonic() - t0, 1)

    with open(out, "a") as f:
        def put(task, lang, split, id_, score, output):
            line = json.dumps({"build": build, "task": task, "lang": lang, "split": split, "id": id_, "score": score,
                               "output": output}, ensure_ascii=False)
            with lock:
                f.write(line + "\n")
                f.flush()
                done.add((task, lang, id_))
                fails.pop((task, lang, id_), None)

        todo = {t: [it for it in items[t] if (t, it["lang"], it["id"]) not in done] for t in items}
        if any(todo.values()):
            try:
                with Server(bins, model, work / f"server-{build}.log", parallel=parallel, gpu=gpu, ngl=ngl, threads=threads) as srv:
                    ids = srv.letters() if todo.get("reading") else None

                    def one(task, it):
                        try:
                            if srv.proc.poll() is not None:
                                raise ServerGone(f"llama-server stopped with code {srv.proc.returncode}")
                            put(task, it["lang"], it["split"], it["id"], *score_item(srv, task, it, ids))
                        except EvalError as e:
                            fail(task, it["lang"], it["id"], e)

                    for task, its in todo.items():
                        t0 = time.monotonic()
                        with ThreadPoolExecutor(parallel) as pool:
                            list(pool.map(lambda it: one(task, it), its))
                        if its:
                            spent(task, t0)
                            print(f"{build} {task}: {len(its)} items in {time.monotonic() - t0:.0f} s", flush=True)
            except EvalError as e:  # the server did not start, or it cannot answer at all
                for t, its in todo.items():
                    for it in its:
                        if (t, it["lang"], it["id"]) not in done:
                            fail(t, it["lang"], it["id"], e)
        if "kld" in tasks:
            kld = Kld(bins, reference, data, work, gpu=gpu, ngl=ngl, threads=threads, blocks=kld_blocks, ref_bins=ref_bins, ref_ngl=ref_ngl)
            for lang, split in [(x, s) for x in langs for s in splits]:
                ids = kld_ids(split, kld.blocks)
                left = [i for i, b in enumerate(ids) if ("kld", lang, b) not in done]
                if not left:
                    continue
                t0 = time.monotonic()
                try:
                    means, key = kld.measure(model, lang, split, work / f"kld-{build}.log")
                    for i in left:
                        put("kld", lang, split, ids[i], round(means[i], 6),
                            {"base": key, "max_error": round((2 * i + 1) * 0.5e-5, 6)})
                except (EvalError, OSError) as e:
                    for i in left:
                        fail("kld", lang, ids[i], e)
                spent("kld", t0)
                print(f"{build} kld {lang} {split}: {time.monotonic() - t0:.0f} s", flush=True)
        os.fsync(f.fileno())
    meta["failed"] = list(fails.values())
    meta["status"] = "failed" if fails else "complete"
    write_json(meta_path, meta)
    return meta


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--build", required=True)
    p.add_argument("--model", required=True, help="GGUF file of the build")
    p.add_argument("--reference", help="BF16 GGUF file, needed for KLD")
    p.add_argument("--data", default="data")
    p.add_argument("--bin", required=True, help="folder with llama-server and llama-perplexity (b13846)")
    p.add_argument("--work", required=True, help="scratch folder; keeps the KLD base files, 15.2 GB for each language")
    p.add_argument("--out", help="default: results/raw/<build>.jsonl")
    p.add_argument("--tasks", default=",".join(("kld", *TASKS)))
    p.add_argument("--langs", default=",".join(LANGS))
    p.add_argument("--parallel", type=int, default=4, help="requests at the same time; must be equal for every build")
    p.add_argument("--gpu", default="0", help="GPU to use (CUDA_VISIBLE_DEVICES)")
    p.add_argument("--ngl", type=int, default=999)
    p.add_argument("--threads", type=int)
    a = p.parse_args(argv)
    try:
        meta = evaluate(a.build, a.model, a.data, a.bin, a.out or f"results/raw/{a.build}.jsonl", a.work, a.reference,
                        tasks=a.tasks.split(","), langs=a.langs.split(","), parallel=a.parallel, gpu=a.gpu, ngl=a.ngl,
                        threads=a.threads)
    except EvalError as e:
        sys.exit(f"{a.build} was not measured: {e}")
    if meta["failed"]:
        first = meta["failed"][0]
        sys.exit(f"{a.build}: {len(meta['failed'])} items could not be measured, first {first['task']} {first['id']}: {first['error']}")


if __name__ == "__main__":
    main()
