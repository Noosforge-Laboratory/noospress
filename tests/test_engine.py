import hashlib
import http.server
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from noospress import engine as E
from noospress import recipe as R

REC = R.load()


def script(path: Path, body: str) -> Path:
    path.write_text(f"#!{sys.executable}\nimport sys\n{body}")
    path.chmod(0o755)
    return path


def test_plan_has_all_builds_of_the_contract():
    plan = R.plan(REC)
    assert plan[0] == "bf16" and len(plan) == len(set(plan)) == 1 + 5 + 16
    assert {"s860-vi", "s1024-unsloth", "unsloth-UD-IQ2_M", "unsloth-Q4_K_M"} <= set(plan)
    assert R.split_id(REC, "s860-vi") == ("s860", "vi")
    assert R.split_id(REC, "unsloth-UD-IQ2_M") is None and R.split_id(REC, "bf16") is None
    files = R.pins()["files"]
    assert all(b in files for b in R.reference_builds(REC))
    assert all(len(f["sha256"]) == 64 and f["size"] > 0 and "latest" not in f["url"] for f in files.values())


def test_the_matrix_is_the_only_difference_between_builds_of_a_point():
    cmds = [R.quantize_cmd(REC, "b", "m.gguf", "MATRIX", "o", "STATE", 5, threads=4) for _ in REC["matrices"]]
    assert all(c == cmds[0] for c in cmds)
    assert cmds[0][-4:] == ["m.gguf", "o", "F16", "4"] and "5b" in cmds[0]
    # a state file is not written while types are excluded, and it is what the four sizes share
    assert "--target-exclude" not in cmds[0]


class Range(http.server.BaseHTTPRequestHandler):
    body = os.urandom(300_000)
    seen: list = []

    def do_GET(self):
        r = self.headers.get("Range")
        self.seen.append(r)
        start = int(r[6:-1]) if r else 0
        self.send_response(206 if r else 200)
        part = self.body[start:]
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part[:100_000] if len(self.seen) == 1 else part)  # the first answer is cut

    def log_message(self, *a):
        pass


def test_download_goes_on_after_a_cut_and_checks_the_hash(tmp_path, monkeypatch):
    monkeypatch.setattr(E.time, "sleep", lambda s: None)
    Range.seen = []
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Range)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/f"
    try:
        good = hashlib.sha256(Range.body).hexdigest()
        f = E.download(url, tmp_path / "f", len(Range.body), good)
        assert f.read_bytes() == Range.body and Range.seen == [None, "bytes=100000-"]
        E.download(url, tmp_path / "f", len(Range.body), good)
        assert len(Range.seen) == 2
        with pytest.raises(E.EngineError, match="SHA-256"):
            E.download(url, tmp_path / "g", len(Range.body), "0" * 64, tries=2)
        assert not (tmp_path / "g").exists()
    finally:
        srv.shutdown()


def test_run_meters_memory_and_reports_failure(tmp_path):
    ours = b"x" * 300_000_000  # a large caller must not be counted
    big = script(tmp_path / "big", "import time; x = b'x' * 80_000_000; time.sleep(1); print('ok')")
    m = E.run([str(big)], tmp_path / "log", stdout=tmp_path / "out")
    del ours
    assert m["code"] == 0 and 80 < m["peak_rss_mb"] < 200 and 40 < m["peak_anon_mb"] <= m["peak_rss_mb"]
    assert (tmp_path / "out").read_text() == "ok\n"
    with pytest.raises(E.EngineError, match="(?s)ended with 3.*broken"):
        E.run([str(script(tmp_path / "bad", "print('broken', file=sys.stderr); sys.exit(3)"))], tmp_path / "log")


def test_quantize_never_ends_above_the_target(tmp_path, monkeypatch):
    # a stand-in that writes 100 kB more than asked, like metadata the tool does not count
    script(tmp_path / "llama-quantize",
           "a = sys.argv; n = int(a[a.index('--target-size') + 1][:-1]); open(a[-3], 'wb').truncate(n + 100_000)")
    out = tmp_path / "o.gguf"
    r = E.quantize(REC, "s768", tmp_path, "m", "i", out, "s", tmp_path / "log")
    assert r["bytes"] == out.stat().st_size <= 768_000_000 and r["bytes"] > 767_800_000


def test_normalized_matrices_have_the_same_kind_of_data(tmp_path):
    gguf = pytest.importorskip("gguf")
    import numpy as np
    w = gguf.GGUFWriter(str(tmp_path / "raw"), arch="")
    w.kv_data[0].pop("general.architecture", None)
    w.add_type("imatrix")
    w.add_array("imatrix.datasets", ["/some/path/en.txt"])
    w.add_uint32("imatrix.chunk_count", 7)
    w.add_uint32("imatrix.chunk_size", 11264)
    sums = np.arange(8, dtype=np.float32).reshape(2, 4)
    for kind, v in (("in_sum2", sums), ("in_sum", sums), ("counts", np.ones((2, 1), np.float32)), ("stats", sums)):
        w.add_tensor(f"blk.0.ffn_up.weight.{kind}", v)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    E.normalize_matrix(tmp_path / "raw", tmp_path / "n.gguf", 512, "en.txt")
    i = E.matrix_info(tmp_path / "n.gguf")
    assert i["kinds"] == {"in_sum2": 1, "counts": 1}
    assert i["meta"]["imatrix.chunk_size"] == 512 and i["meta"]["imatrix.datasets"] == ["en.txt"]
    t = {t.name: t.data for t in gguf.GGUFReader(str(tmp_path / "n.gguf")).tensors}
    assert (t["blk.0.ffn_up.weight.in_sum2"] == sums).all()


def test_probe_text_is_balanced_from_the_start():
    en = "\n\n".join("e" * 400 for _ in range(50))
    vi = "\n\n".join("v" * 400 for _ in range(50))
    text, used = E.interleave(en, vi, 0.25, 0.5, 3000)
    assert abs(used["en"] - used["vi"]) <= 200 and sum(used.values()) >= 3000
    half = text[:len(text) // 2]
    assert "e" in half and "v" in half
    with pytest.raises(E.EngineError, match="not enough"):
        E.interleave("short", vi, 0.25, 0.5, 3000)


def test_bench_rows():
    rows = [{"n_prompt": 512, "n_gen": 0, "avg_ts": 50.123, "stddev_ts": 1.0},
            {"n_prompt": 0, "n_gen": 64, "avg_ts": 9.0, "stddev_ts": 0.255}]
    assert E.parse_bench(rows) == {"prompt_tps": 50.12, "prompt_tps_sd": 1.0, "gen_tps": 9.0, "gen_tps_sd": 0.26}


def runner_session(tmp_path, monkeypatch, n, prior, broken, job):
    """One Kaggle session with the real runner and stand-ins for everything that needs a GPU or the network."""
    spec = importlib.util.spec_from_file_location("runner", R.ROOT / "kaggle" / "runner.py")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    here = tmp_path / f"session{n}"
    project = here / "input" / "datasets" / "x" / "project"
    for part in ("noospress", "recipes"):
        shutil.copytree(R.ROOT / part, project / part, ignore=shutil.ignore_patterns("__pycache__"))
    if prior:
        shutil.copytree(prior, project / "prior")
    runner.INPUT, runner.OUT, runner.BIG = here / "input", here / "out", here / "big"
    runner.JOB = {"recipe": "step1", "data": "data", "gguf": "0", "hours": 9, "speed": True, "evaluate": True,
                  "prompt": "", "matrices": [], "memory": "", **job}
    calls = []

    def fake_file(path, size=10):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(b"x" * size)
        return Path(path)

    def quantize(rec, point, bins, model, matrix, out, state, log, **k):
        calls.append(("quantize", out.stem))
        if out.stem in broken:
            raise E.EngineError("no luck")
        fake_file(out)
        return {}

    def make_matrix(rec, name, *a):
        calls.append(("matrix", name))
        fake_file(a[5])
        return {"matrix": name}

    def run(cmd, log, **k):
        if "noospress.evaluate" in cmd:
            calls.append(("evaluate", cmd[cmd.index("--build") + 1]))
            fake_file(cmd[cmd.index("--out") + 1])
        return {}

    monkeypatch.setattr(runner.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    for name, fn in {"fetch_bins": lambda into, cuda: into, "fetch": lambda name, into: fake_file(into / name),
                     "quantize": quantize, "make_matrix": make_matrix, "run": run, "tensor_types": lambda p: {},
                     "speed": lambda *a: {}}.items():
        monkeypatch.setattr(E, name, fn)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))
    runner.main()
    assert [p.name for p in (runner.BIG / "models").glob("s*.gguf")] == []  # big files are gone
    return calls, json.loads((runner.OUT / "summary.json").read_text()), runner.OUT


def test_a_new_session_does_only_what_is_left(tmp_path, monkeypatch):
    job = {"builds": ["bf16", "s768-vi", "s860-vi"]}
    calls, summary, out = runner_session(tmp_path, monkeypatch, 1, None, {"s860-vi"}, job)
    assert calls == [("evaluate", "bf16"), ("matrix", "vi"), ("quantize", "s768-vi"), ("evaluate", "s768-vi"),
                     ("quantize", "s860-vi")]
    assert list(summary["failed"]) == ["s860-vi"] and (out / "results" / "failed" / "s860-vi.json").exists()
    calls, summary, out = runner_session(tmp_path, monkeypatch, 2, out, set(), job)
    assert calls == [("quantize", "s860-vi"), ("evaluate", "s860-vi")]
    assert summary["failed"] == {} and not (out / "results" / "failed" / "s860-vi.json").exists()
    calls, summary, _ = runner_session(tmp_path, monkeypatch, 3, None, set(), {**job, "hours": -1})
    assert calls == [] and summary["not_started"] == job["builds"]


def test_upload_is_stopped_when_it_has_personal_data(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("launch", R.ROOT / "kaggle" / "launch.py")
    launch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launch)
    monkeypatch.setattr(launch, "personal_words", lambda: ["some-user"])
    (tmp_path / "a.txt").write_text("nothing here")
    launch.check_private(tmp_path)
    (tmp_path / "b.json").write_text('{"path": "/home/Some-User/x"}')
    with pytest.raises(SystemExit, match="b.json"):
        launch.check_private(tmp_path)
    assert (R.ROOT / "kaggle" / "runner.py").read_text().count("\nJOB = {}\n") == 1


def test_file_type_label(tmp_path):
    import gguf
    import numpy as np
    from noospress import engine as E
    f = tmp_path / "m.gguf"
    w = gguf.GGUFWriter(str(f), "llama")
    w.add_file_type(int(gguf.LlamaFileType.MOSTLY_F16))
    w.add_tensor("token_embd.weight", np.ones((64, 256), dtype=np.float32))
    w.add_tensor("blk.0.a.weight", np.ones((8, 256), dtype=np.float16))
    q = gguf.quants.quantize(np.ones((8, 256), dtype=np.float32), gguf.GGMLQuantizationType.Q8_0)
    w.add_tensor("blk.1.a.weight", q, raw_dtype=gguf.GGMLQuantizationType.Q8_0)
    w.add_tensor("blk.2.a.weight", np.concatenate([q] * 4), raw_dtype=gguf.GGMLQuantizationType.Q8_0)
    w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close()
    before = [t.data.tobytes() for t in gguf.GGUFReader(str(f)).tensors]
    assert E.set_file_type(f) == "Q8_0"
    r = gguf.GGUFReader(str(f))
    assert int(r.fields["general.file_type"].parts[r.fields["general.file_type"].data[0]][0]) == int(gguf.LlamaFileType.MOSTLY_Q8_0)
    assert [t.data.tobytes() for t in r.tensors] == before


def test_relabel_keeps_everything_else(tmp_path):
    import gguf
    import numpy as np
    from noospress import label
    src, dst = tmp_path / "a.gguf", tmp_path / "b.gguf"
    w = gguf.GGUFWriter(str(src), "llama")
    w.add_string("general.quantized_by", "Somebody")
    w.add_array("general.tags", ["other"])
    w.add_array("tokenizer.ggml.tokens", ["a", "ệ"])
    w.add_uint32("llama.block_count", 3)
    w.add_tensor("x.weight", gguf.quants.quantize(np.arange(512, dtype=np.float32).reshape(2, 256), gguf.GGMLQuantizationType.Q8_0),
                 raw_dtype=gguf.GGMLQuantizationType.Q8_0)
    w.add_tensor("y.weight", np.arange(6, dtype=np.float32).reshape(2, 3))
    w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close()
    label.relabel(str(src), str(dst))  # checks tensors and metadata itself
    f = gguf.GGUFReader(str(dst)).fields
    assert f["general.quantized_by"].contents() == "Noospress (Noosforge)" and f["general.tags"].contents() == label.TAGS
    assert f["tokenizer.ggml.tokens"].contents() == ["a", "ệ"]


def test_variant_leaves_types_out():
    rec = {**REC, "variants": {"fast": {"matrix": "mix", "exclude": ["IQ3_S", "IQ2_S"]}}}
    assert R.split_id(rec, "s860-fast") == ("s860", "mix") and R.split_id(REC, "s860-fast") is None
    assert R.exclude(rec, "s860-fast") == ["IQ3_S", "IQ2_S"] and R.exclude(rec, "s860-mix") == R.exclude(REC, "s860-mix") == []
    cmd = R.quantize_cmd(rec, "b", "m", "i", "o", "s", 5, exclude=R.exclude(rec, "s860-fast"))
    assert cmd[cmd.index("--target-exclude") + 1] == "IQ3_S,IQ2_S" and cmd[-4:-1] == ["m", "o", "F16"]
    assert "--target-exclude" not in R.quantize_cmd(REC, "b", "m", "i", "o", "s", 5)
