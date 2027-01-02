import json
import os
import subprocess
import sys
import time

import pytest

from noospress import evaluate as E

FAKE_SERVER = '''#!%s
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
arg = lambda k: sys.argv[sys.argv.index(k) + 1]
conf = json.load(open(arg("-m")))
count = [0]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self.reply({"status": "ok"} if self.path == "/health" else {"model_path": conf.get("path", arg("-m"))})
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            return self.reply({"tokens": [ord(c) for c in q["content"]]})
        if self.path == "/apply-template":
            assert q["chat_template_kwargs"] == {"enable_thinking": False}
            return self.reply({"prompt": "<user>" + q["messages"][-1]["content"]})
        p = q["prompt"]
        open(arg("-m") + ".asked", "a").write(json.dumps(q) + "\\n")
        count[0] += 1
        if conf.get("die_at") == count[0]: os._exit(3)
        for word, code in conf.get("errors", {}).items():
            if word in p: return self.reply({"error": {"message": "boom"}}, code)
        if q.get("n_probs"):
            probs = {65: -9.0, 66: -1.5, 67: -9.5, 68: -12.0}
            top = [{"id": i, "logprob": v} for i, v in probs.items() if q["n_probs"] > 100 or i == 66]
            if conf.get("nan"): top = [{"id": i, "logprob": None} for i in probs]
            return self.reply({"completion_probabilities": [{"top_logprobs": top}], "content": "x", "stop_type": "limit"})
        text = next((a for w, a in conf["answers"].items() if w in p), "")
        self.reply({"content": text, "stop_type": conf.get("stop", "eos"), "tokens_predicted": 3, "truncated": False})
ThreadingHTTPServer(("127.0.0.1", int(arg("--port"))), H).serve_forever()
''' % sys.executable

FAKE_PERPLEXITY = '''#!%s
import json, struct, sys
arg = lambda k: sys.argv[sys.argv.index(k) + 1]
conf, base = json.load(open(arg("-m"))), arg("--kl-divergence-base")
if "--kl-divergence" not in sys.argv:
    n, vocab = int(arg("--chunks")), 10
    n = min(n, conf.get("chunks", n))
    with open(base, "wb") as f:
        f.write(b"_logits_" + struct.pack("<3i", 512, vocab, n) + bytes(4 * 512 * n) + bytes(n * 255 * 14 * 2 - conf.get("cut", 0)))
    print("[1]5.0,")
else:
    n = struct.unpack("<3i", open(base, "rb").read(20)[8:])[2]
    total = 0
    for i in range(1, conf.get("rows", n) + 1):
        total += conf["kld"] * i
        print("%%4d    %%9.4lf \\u00b1 %%9.4lf    %%10.5lf \\u00b1 %%10.5lf    %%10.5lf \\u00b1 %%10.5lf    %%6.3lf \\u00b1 %%6.3lf %%%%    %%6.3lf \\u00b1 %%6.3lf %%%%"
              %% (i, 5, .1, .2, .01, total / i, .01, 12, 1, 70, 2))
    print("Mean    KLD: %%10.6lf \\u00b1 %%10.6lf" %% (total / i, .01))
''' % sys.executable

TOOL = {"type": "function", "function": {"name": "book", "parameters": {"type": "object", "properties": {
    "city": {"type": "string"}, "nights": {"type": "integer"}, "breakfast": {"type": "boolean", "default": False}}}}}
CALL = "<tool_call>\n<function=book>\n<parameter=city>\nhà nội\n</parameter>\n<parameter=nights>\n3\n</parameter>\n</function>\n</tool_call>"


@pytest.fixture
def setup(tmp_path):
    bins, data = tmp_path / "bin", tmp_path / "data"
    bins.mkdir()
    (data / "eval" / "kld").mkdir(parents=True)
    for name, code in (("llama-server", FAKE_SERVER), ("llama-perplexity", FAKE_PERPLEXITY)):
        (bins / name).write_text(code)
        (bins / name).chmod(0o755)
    rows = {t: [] for t in E.TASKS}
    for x in E.LANGS:
        for i, s in enumerate(("dev", "test", "test")):
            k = {"id": f"i{i}", "lang": x, "split": s}
            rows["reading"].append({**k, "passage": f"P{i // 2}", "question": f"q{i}", "choices": list("wxyz"), "answer": i})
            rows["translation"].append({**k, "source_lang": "en" if x == "vi" else "vi", "source": f"src{i}", "reference": "xin chào bạn"})
            rows["tools"].append({**k, "messages": [{"role": "user", "content": f"tool{i}"}], "tools": [TOOL],
                                  "expected": {"name": "book", "arguments": {"city": "Hà Nội", "nights": 3}}})
            rows["longdoc"].append({**k, "document": f"doc{i}", "question": "?", "answers": ["Hồ Gươm"]})
        for s in E.SPLITS:
            (data / "eval" / "kld" / f"{x}.{s}.txt").write_text(f"{x} {s}")
    for t, r in rows.items():
        (data / "eval" / f"{t}.jsonl").write_text("".join(json.dumps(d) + "\n" for d in r))

    def run(build="b", *, out=None, **conf):
        model = tmp_path / f"{build}.gguf"
        conf = {"answers": {"src": "xin chào bạn", "tool": CALL, "doc": "Đó là hồ Gươm."}, "kld": 0.01, **conf}
        model.write_text(json.dumps(conf))
        kw = {k: conf[k] for k in ("tasks", "langs", "parallel") if k in conf}
        return E.evaluate(build, model, data, bins, out or tmp_path / "raw" / f"{build}.jsonl", tmp_path / "work", reference=model,
                          kld_blocks={"dev": 2, "test": 3}, **kw)

    run.dir = tmp_path
    run.lines = lambda b="b": [json.loads(x) for x in (tmp_path / "raw" / f"{b}.jsonl").read_text().splitlines()]
    return run


def test_chrf_equals_sacrebleu():
    # numbers from sacrebleu 2.6.0, CHRF(word_order=2).sentence_score; also checked live when it is installed
    pairs = [("Tôi đang đi học ở Hà Nội.", "Tôi đang đi học tại Hà Nội."), ("the cat", "The cat sat on the mat."),
             ("", "xin chào"), ("a", "a"), ("(Xin chào) bạn!", "Xin chào, bạn"), ("hoàn toàn khác", "nothing shared 123")]
    known = [72.893505, 20.046954, 0.0, 100.0, 55.795918, 4.934211]
    assert [E.chrf(*p) for p in pairs] == pytest.approx(known, abs=1e-5)
    sb = pytest.importorskip("sacrebleu.metrics")
    m = sb.CHRF(word_order=2)
    for h, r in pairs:
        assert E.chrf(h, r) == pytest.approx(m.sentence_score(h, [r]).score, abs=1e-9)


def test_longdoc_match_keeps_accents_and_whole_words():
    assert E.contains_answer("Đáp án: HỒ GƯƠM.", ["hồ Gươm"])
    assert not E.contains_answer("ho guom", ["hồ Gươm"])
    assert not E.contains_answer("in 1998", ["199"])
    assert not E.contains_answer("3.5 km", ["3"])
    assert E.contains_answer("It has 3,500 seats", ["3,500"])


@pytest.mark.parametrize("text,ok", [
    (CALL, True),
    (CALL.replace("hà nội", "ha noi"), False),
    (CALL.replace("\n3\n", "\n4\n"), False),
    (CALL.replace("=book", "=Book"), False),
    (CALL + CALL, False),
    (CALL.replace("</function>", "<parameter=breakfast>\nfalse\n</parameter>\n</function>"), True),
    (CALL.replace("</function>", "<parameter=breakfast>\ntrue\n</parameter>\n</function>"), False),
    ("Sure!\n" + CALL, True),
    ('<tool_call>\n{"name": "book", "arguments": {"city": "Hà  Nội ", "nights": 3.0}}\n</tool_call>', True),
    ('<tool_call>\n{"name": "book", "arguments": "{\\"city\\": \\"Hà Nội\\", \\"nights\\": \\"3\\"}"}\n</tool_call>', True),
    ('<tool_call>\nnot json\n</tool_call>', False),
    ('{"name": "book"}', False),
    ("", False),
])
def test_tool_calls(text, ok):
    want = {"name": "book", "arguments": {"city": "Hà Nội", "nights": 3}}
    assert E.tool_match(E.parse_calls(text, [TOOL]), want, [TOOL]) is ok


def test_no_call_expected():
    assert E.tool_match([], {"name": None}, [TOOL]) and not E.tool_match(E.parse_calls(CALL, [TOOL]), None, [TOOL])


def test_numbers_and_phone_numbers():
    assert E._norm("5") == E._norm(5.0) and E._norm("0901") != E._norm(901) and E._norm(True) == E._norm("True")


def test_full_run_scores_and_format(setup):
    meta = setup()
    assert meta["status"] == "complete" and meta["failed"] == []
    lines = setup.lines()
    assert len(lines) == 4 * 6 + 2 * 5
    assert all(set(d) == {"build", "task", "lang", "split", "id", "score", "output"} for d in lines)
    # the fake server always prefers B, which is outside its first 100 tokens for the other letters
    assert {d["id"]: d["score"] for d in lines if d["task"] == "reading"} == {"i0": 0, "i1": 100, "i2": 0}
    assert {d["score"] for d in lines if d["task"] in ("translation", "tools", "longdoc")} == {100}
    kld = [d["score"] for d in lines if d["task"] == "kld" and (d["lang"], d["split"]) == ("vi", "test")]
    assert kld == pytest.approx([0.01, 0.02, 0.03], abs=3e-5)
    asked = [json.loads(x) for x in (setup.dir / "b.gguf.asked").read_text().splitlines()]
    assert all(q["temperature"] == 0 and q["repeat_penalty"] == 1.0 and q["cache_prompt"] is False for q in asked)


def test_same_prompt_and_context_for_every_build(setup):
    setup("a")
    setup("b", kld=0.5)
    key = lambda d: (d["task"], d["lang"], d["id"], d["output"].get("prompt"), d["output"].get("base"))
    a, b = ({key(d) for d in setup.lines(x)} for x in "ab")
    assert {k[:4] for k in a} == {k[:4] for k in b}


def test_server_error_is_a_failure_and_not_a_wrong_answer(setup):
    meta = setup(errors={"src1": 400, "doc2": 500})
    assert meta["status"] == "failed"
    assert {(f["task"], f["id"]) for f in meta["failed"]} == {("translation", "i1"), ("longdoc", "i2")} and len(meta["failed"]) == 4
    assert not [d for d in setup.lines() if (d["task"], d["id"]) in {("translation", "i1"), ("longdoc", "i2")}]


def test_unusable_answers_are_failures(setup):
    assert {f["task"] for f in setup("n", nan=True, tasks=["reading"])["failed"]} == {"reading"}
    assert len(setup("s", stop="none", tasks=["tools"])["failed"]) == 6


def test_dead_server_then_resume_without_duplicates(setup):
    meta = setup(die_at=5, parallel=1, tasks=["reading", "tools"])
    assert meta["status"] == "failed" and any("stopped with code 3" in f["error"] for f in meta["failed"])
    n = len(setup.lines())
    assert 0 < n < 12 and n + len(meta["failed"]) == 12
    path = setup.dir / "raw" / "b.jsonl"
    path.write_text(path.read_text() + '{"build": "b", "task": "to')  # a write that was cut
    meta = setup(die_at=5, parallel=1, tasks=["reading", "tools"])  # the same file; it dies again, further on
    assert len(setup.lines()) > n and len({(d["task"], d["lang"], d["id"]) for d in setup.lines()}) == len(setup.lines())
    with pytest.raises(E.EvalError, match="model_sha256"):  # another file under the same build id is refused
        setup(parallel=1, tasks=["reading", "tools"])


def test_resume_finishes_the_rest(setup):
    setup()
    path = setup.dir / "raw" / "b.jsonl"
    full = path.read_text()
    lines = full.splitlines(True)
    path.write_text("".join(lines[:7]) + lines[7][:30])
    meta = setup()
    assert meta["status"] == "complete"
    key = lambda d: (d["task"], d["lang"], d["id"], d["score"])
    assert sorted(map(key, setup.lines())) == sorted(key(json.loads(x)) for x in lines)
    before = path.read_text()
    setup()
    assert path.read_text() == before


def test_changed_data_is_refused(setup):
    setup()
    p = setup.dir / "data" / "eval" / "tools.jsonl"
    p.write_text(p.read_text().replace("tool1", "tool9"))
    with pytest.raises(E.EvalError, match="tools.jsonl"):
        setup()


def test_another_program_on_the_port_is_noticed(setup):
    meta = setup(path="/other.gguf", tasks=["tools"])
    assert len(meta["failed"]) == 6 and "another model" in meta["failed"][0]["error"]


def test_only_the_own_server_is_stopped(setup, tmp_path):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "llama-server"])
    try:
        model = tmp_path / "m.gguf"
        model.write_text(json.dumps({"answers": {}}))
        with E.Server(tmp_path / "bin", model, tmp_path / "log") as srv:
            assert srv.proc.poll() is None
        assert srv.proc.poll() is not None and other.poll() is None
    finally:
        other.kill()
        other.wait()


def test_server_dies_with_a_killed_parent(setup, tmp_path):
    model = tmp_path / "m.gguf"
    model.write_text(json.dumps({"answers": {}}))
    code = (f"import sys,time; from noospress import evaluate as E\n"
            f"s = E.Server({str(tmp_path / 'bin')!r}, {str(model)!r}, {str(tmp_path / 'log')!r}).__enter__()\n"
            f"print(s.proc.pid, flush=True); time.sleep(60)")
    p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True,
                         env={**os.environ, "PYTHONPATH": str(E.Path(E.__file__).parent.parent)})
    pid = int(p.stdout.readline())
    p.kill()
    p.wait()
    for _ in range(50):
        try:
            if open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0] == "Z":
                break
        except OSError:
            break
        time.sleep(0.1)
    else:
        pytest.fail("the server is still there")


def test_tool_that_stops_half_way_with_code_0_is_a_failure(setup):
    assert all("expected 2" in f["error"] or "expected 3" in f["error"] for f in setup("r", rows=1, tasks=["kld"])["failed"])
    assert len(setup("r2", rows=1, tasks=["kld"])["failed"]) == 10


@pytest.mark.parametrize("conf", [{"chunks": 1}, {"cut": 100}])
def test_short_text_or_full_disk_is_noticed(setup, conf):
    meta = setup("c", tasks=["kld"], **conf)
    assert len(meta["failed"]) == 10 and "bad base file" in meta["failed"][0]["error"] and setup.lines("c") == []


def test_nan_kld_is_a_failure(setup):
    assert "not a number" in setup("x", kld=float("nan"), tasks=["kld"])["failed"][0]["error"]


def test_base_file_is_reused_and_checked(setup):
    setup("a", tasks=["kld"])
    base = setup.dir / "work" / "kld-vi.test.base"
    t = base.stat().st_mtime_ns
    k = E.Kld(setup.dir / "bin", setup.dir / "a.gguf", setup.dir / "data", setup.dir / "work", blocks={"dev": 2, "test": 3})
    k.base("vi", "test")
    assert base.stat().st_mtime_ns == t
    base.write_bytes(base.read_bytes()[:-1])
    k.base("vi", "test")
    assert base.stat().st_size == E.base_size(10, 3)


def test_block_means_real_output():
    # rows printed by llama-perplexity b13846 for SmolLM2-135M-Instruct Q2_K against F16; blocks 1, 2, 8 were also
    # measured alone: 0.362093, 0.369937, 0.053532
    avg = [0.36209, 0.36602, 0.26805, 0.21251, 0.18019, 0.15894, 0.14602, 0.13446]
    text = "chunk  PPL\n" + "\n".join(
        f"{i:4d}      20.4747 ±    3.2165       0.29632 ±    0.05904    {a:10.5f} ±    0.02875    17.976 ±  1.849 %    69.412 ±  2.891 %"
        for i, a in enumerate(avg, 1)) + "\n\nMean    KLD:   0.134460 ±   0.006090\n"
    got = E.block_means(text, 8)
    for i, alone in ((0, 0.362093), (1, 0.369937), (7, 0.053532)):
        assert abs(got[i] - alone) <= (2 * i + 1) * 0.5e-5 + 0.5e-6
    with pytest.raises(E.EvalError):
        E.block_means(text, 9)
    with pytest.raises(E.EvalError):
        E.block_means(text.split("Mean")[0], 8)


def test_the_original_may_go_once_its_base_file_is_there(setup):
    new = lambda: E.Kld(setup.dir / "bin", setup.dir / "a.gguf", setup.dir / "data", setup.dir / "work", blocks={"dev": 2, "test": 3})
    (setup.dir / "work").mkdir()
    (setup.dir / "a.gguf").write_text("{\"kld\": 0.01}")
    assert not new().ready("vi", "test")
    path, key = new().base("vi", "test")
    (setup.dir / "a.gguf").unlink()
    assert new().ready("vi", "test") and new().base("vi", "test") == (path, key)
    (setup.dir / "work" / "reference.json").unlink()
    with pytest.raises(E.EvalError, match="is not there"):
        new().base("vi", "test")


def test_base_size_matches_the_real_file():
    assert E.base_size(49152, 30) == 752148260
    assert E.base_size(248320, 80) == 10131783060


def test_bad_data_stops_the_run(setup):
    p = setup.dir / "data" / "eval" / "reading.jsonl"
    p.write_text(p.read_text() + p.read_text().splitlines()[0] + "\n")
    with pytest.raises(E.EvalError, match="twice"):
        setup()


def test_letters_when_the_first_token_is_half_a_letter():
    """Then the server gives no probabilities, until an answer letter is forced."""
    asked = []

    class Half(E.Server):
        def __init__(self): pass

        def post(self, path, body, **_):
            asked.append(body.get("logit_bias"))
            return {"completion_probabilities": [{"top_logprobs": [{"id": i, "logprob": -i} for i in (1, 2, 3, 4)]}] if body.get("logit_bias") else []}

    assert Half().letter_logprobs("p", [1, 2, 3, 4]) == [-1, -2, -3, -4] and asked == [None, [[1, 1000.0]]]
