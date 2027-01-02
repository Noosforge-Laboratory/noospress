import json

import gguf
import numpy as np
import pytest

from noospress import check as C
from noospress import cli
from noospress import engine as E
from noospress import press as P
from noospress import recipe as R
from noospress import source as S
from noospress import stability as T

GB = 10**9


def model(path, kind=gguf.GGMLQuantizationType.F16, seed=0):
    w = gguf.GGUFWriter(str(path), "llama")
    w.add_file_type(1)
    w.add_string("general.license", "apache-2.0")
    w.add_string("general.quantized_by", "Someone")
    rng = np.random.default_rng(seed)
    for name in ("token_embd.weight", "blk.0.ffn_up.weight"):
        w.add_tensor(name, gguf.quants.quantize(rng.random((32, 256), np.float32), kind), raw_dtype=kind)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    return path


def test_sizes():
    assert S.parse_size("2.1GB") == 2_100_000_000 and S.parse_size("900 mb") == 900_000_000 and S.parse_size("1,5GB") == 1_500_000_000
    assert S.parse_size("1GiB") == 2**30
    for bad in ("2", "big", "-1GB", "2XB", ""):
        with pytest.raises(E.EngineError):
            S.parse_size(bad)


def entry(name):
    return {"rfilename": name, "size": 1, "lfs": {"sha256": "x"}}


def test_the_right_file_of_a_repository():
    files = [entry(n) for n in ("m-Q4_K_M.gguf", "mmproj-BF16.gguf", "m-F16.gguf", "m-BF16.gguf", "a.safetensors")]
    assert S.choose(files, None)["rfilename"] == "m-BF16.gguf"
    assert S.choose(files[:3], None)["rfilename"] == "m-F16.gguf"
    assert S.choose(files, "m-Q4_K_M.gguf")["rfilename"] == "m-Q4_K_M.gguf"
    for left, words in ((files[:2], "no BF16 or F16"), (files[4:], "no GGUF"), ([entry("m-BF16-00001-of-00002.gguf")], "no GGUF"), ([entry("a/m-BF16.gguf"), entry("b/m-BF16.gguf")], "more than once")):
        with pytest.raises(E.EngineError, match=words):
            S.choose(left, None)


def test_a_split_file_is_used_as_it_is(tmp_path, monkeypatch):
    names = [f"BF16/m-BF16-0000{i}-of-00002.gguf" for i in (2, 1)]
    for wanted in (None, names[0]):
        f = S.choose([*map(entry, names), entry("m-Q4_0.gguf")], wanted)
        assert f["rfilename"] == "BF16/m-BF16.gguf" and f["size"] == 2 and [p["rfilename"] for p in f["parts"]] == names[::-1]

    monkeypatch.setattr(E, "download", lambda url, dest, size, digest: (dest.parent.mkdir(exist_ok=True), dest.write_text(digest), dest)[2])
    src = S.Source(name="m", size=5, url="https://x/BF16/m-BF16.gguf", parts=[{"url": f"https://x/{n}", "size": 1, "sha256": n} for n in names[::-1]])
    assert not src.have(tmp_path / "models")
    got = src.get(tmp_path / "models")
    assert got.name == "m-BF16-00001-of-00002.gguf" and got.read_text() == names[1] and src.have(tmp_path / "models")
    assert sorted(p.name for p in got.parent.iterdir()) == [n[5:] for n in names[::-1]] and src.record()["file"] == "m-BF16.gguf"
    got.unlink()
    assert not src.have(tmp_path / "models")


def here(gpus=(), ram=8, disk=100):
    return {"gpus": [g * GB for g in gpus], "ram": ram * GB, "ram_free": ram * GB, "disk_free": disk * GB}


def test_plan():
    p = P.plan(int(8.4 * GB), int(2.1 * GB), here([16]))
    assert p["mode"] == "measured" and not p["problems"] and not p["warnings"] and p["bits_per_weight"] == 4.0
    p = P.plan(int(8.4 * GB), int(1.7 * GB), here())
    assert p["mode"] == "estimated" and len(p["warnings"]) == 2
    assert P.plan(18 * GB, 5 * GB, here([16, 16]))["mode"] == "measured"
    part = P.plan(18 * GB, 5 * GB, here([16]))
    assert part["mode"] == "estimated" and part["gpu"] == "part" and not part["warnings"] and P.plan(18 * GB, 5 * GB, here([2]))["gpu"] is False
    assert R.imatrix_cmd(R.load("step2"), "b", "m", "t", "o", gpu="part")[-1] == "auto" and R.imatrix_cmd(R.load("step2"), "b", "m", "t", "o")[-1] == "99"
    assert "bits" in P.plan(8 * GB, GB // 2, here())["problems"][0]
    assert "smaller" in P.plan(8 * GB, 8 * GB, here())["problems"][0]
    assert "disk" in P.plan(8 * GB, 2 * GB, here(disk=5))["problems"][0]


@pytest.fixture
def fake(tmp_path, monkeypatch):
    """llama.cpp replaced: the matrix is an empty file, the quantizer writes a Q8_0 file."""
    seen = {}

    def quantize(rec, point, bins, src, matrix, out, state, log, *, target, exclude, max_buffer_mib):
        seen.update(target=target, exclude=exclude, scoring=rec["quantize"]["scoring"])
        model(out, gguf.GGMLQuantizationType.Q8_0)
        return {}

    def matrix(rec, mode, bins, cpu, gpu, m, text, calib, work, chunks, logs):
        seen.update(text=text.name, chunks=chunks)
        (work / "m.gguf").touch()
        return work / "m.gguf", {}

    monkeypatch.setattr(P, "machine", lambda f: here())
    monkeypatch.setattr(E, "fetch_bins", lambda into, cuda: tmp_path)
    monkeypatch.setattr(E, "quantize", quantize)
    monkeypatch.setattr(P, "matrix", matrix)
    return seen


def test_press(fake, tmp_path, monkeypatch, capsys):
    src = model(tmp_path / "My-Model-F16.gguf")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["press", str(src), "--size", "20KB", "--by", "An", "--work", "w"]) == 0
    assert fake == {"target": 20_000, "exclude": P.SLOW_TYPES, "scoring": "estimated", "text": "mix.txt", "chunks": 40}
    [new] = tmp_path.glob("My-Model-*-Fast.gguf")
    f = gguf.GGUFReader(str(new)).fields
    assert f["general.quantized_by"].contents() == "An" and f["general.license"].contents() == "apache-2.0"
    card = json.loads(new.with_suffix(".json").read_text())
    assert card["type"] == "Q8_0" and card["weights_sha256"] == E.weights_sha256(new) and card["sha256"] == E.sha256(new)
    assert not list(tmp_path.glob("*.part")) and str(tmp_path) not in json.dumps(card["source"])
    assert cli.main(["press", str(src), "--size", "20KB", "--work", "w"]) == 2 and "already there" in capsys.readouterr().err
    assert cli.main(["press", str(src), "--size", "20KB", "--for", "quality", "--lang", "vi", "--work", "w", "--out", "b.gguf"]) == 0
    assert fake["exclude"] == () and fake["text"] == "vi.txt"
    assert "made with Noospress" in gguf.GGUFReader("b.gguf").fields["general.quantized_by"].contents()


def test_press_refuses(fake, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    small = model(tmp_path / "a.gguf", gguf.GGMLQuantizationType.Q8_0)
    assert cli.main(["press", str(small), "--size", "8KB", "--work", "w"]) == 2 and "already compressed" in capsys.readouterr().err
    src = str(model(tmp_path / "b.gguf"))
    assert cli.main(["press", src, "--size", "20KB", "--lang", "id", "--work", "w"]) == 2 and "--text" in capsys.readouterr().err
    assert cli.main(["press", "nothing.gguf", "--size", "1GB"]) == 2
    assert cli.main(["press", src, "--size", "20KB", "--work", "w", "--out", "c.gguf", "--dry-run"]) == 0 and not (tmp_path / "c.gguf").exists()


def test_weights_hash_ignores_empty_dimensions(tmp_path):
    for name, shape in (("a", (8,)), ("b", (1, 1, 1, 8))):
        w = gguf.GGUFWriter(str(tmp_path / name), "llama")
        w.add_tensor("x", np.ones(shape, np.float32))
        w.write_header_to_file()
        w.write_kv_data_to_file()
        w.write_tensors_to_file()
        w.close()
    assert E.weights_sha256(tmp_path / "a") == E.weights_sha256(tmp_path / "b")


def test_weights_hash_sees_only_the_weights(tmp_path):
    from noospress.label import relabel
    a = model(tmp_path / "a.gguf")
    relabel(str(a), str(tmp_path / "b.gguf"), "An")
    assert E.sha256(a) != E.sha256(tmp_path / "b.gguf") and E.weights_sha256(a) == E.weights_sha256(tmp_path / "b.gguf")
    assert E.weights_sha256(model(tmp_path / "c.gguf", seed=1)) != E.weights_sha256(a)


def test_check(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(P, "machine", lambda f: here())
    monkeypatch.setattr(E, "fetch_bins", lambda into, cuda: tmp_path)
    a, b = str(model(tmp_path / "a-F16.gguf")), str(model(tmp_path / "b.gguf", gguf.GGMLQuantizationType.Q8_0))
    runs, kld, failed = [], [0.02], []

    def evaluate(build, m, data, bins, out, work, ref, *, langs, tasks, limit, kld_blocks, **_):
        runs.append((build, tasks[0], bool(limit)))
        items = [i for (t, x, _), i in T.load_items(data).items() if t == "longdoc" and i["split"] == "test"][:30]
        lines = [{"task": "longdoc", "lang": i["lang"], "id": i["id"], "split": "test", "score": 100, "output": {"text": "yes", "stop": "eos"}} for i in items]
        if "kld" in tasks:
            lines += [{"task": "kld", "lang": x, "id": f"test-{n}", "split": "test", "score": kld[0]} for x in langs for n in range(5)]
        out.write_text("\n".join(map(json.dumps, lines)))
        return {"failed": failed}

    monkeypatch.setattr(C.V, "evaluate", evaluate)
    assert cli.main(["check", a, b, "--quick", "--work", "w", "--out", "r"]) == 0
    assert runs == [("small-quick", "kld", True), ("original-quick", "reading", True)]
    assert "no problem found" in capsys.readouterr().out and "a-F16.gguf" in (tmp_path / "r/check-quick.md").read_text()
    del runs[:]
    assert cli.main(["check", a, b, "--small-only", "--work", "w", "--out", "r0"]) == 0 and [r[0] for r in runs] == ["small"]
    kld[0] = 0.9
    assert cli.main(["check", a, b, "--work", "w", "--out", "r"]) == 1                     # do not use
    assert "**Verdict: do not use, because of distance" in (tmp_path / "r/check.md").read_text()
    assert "0.020" in (tmp_path / "r/check-quick.md").read_text()
    assert cli.main(["check", a, b, "--lang", "none"]) == 2 and cli.main(["check", a, b, "--lang", "fr"]) == 2
    del runs[:]
    kld[0] = 0.02
    c = str(model(tmp_path / "c-Q6_K.gguf", gguf.GGMLQuantizationType.Q8_0))
    assert cli.main(["check", a, b, "--answers", c, "--work", "w", "--out", "r4"]) == 0
    assert runs == [("small", "kld", False), ("answers-c-Q6_K", "kld", False)]
    text = (tmp_path / "r4/check.md").read_text()
    assert "`c-Q6_K.gguf` answered the questions in place of the original" in text and "0.0200 (en), 0.0200 (vi)" in text
    kld[0] = 0.9
    failed.append({"task": "longdoc", "lang": "vi", "id": "x", "error": "request (9000 tokens) exceeds the available context size (8192)"})
    assert cli.main(["check", a, b, "--work", "w", "--out", "r2"]) == 1 and "1 questions are too long" in (tmp_path / "r2/check.md").read_text()
    failed.append({"task": "tools", "lang": "vi", "id": "x", "error": "no answer"})
    capsys.readouterr()
    assert cli.main(["check", a, b, "--work", "w", "--out", "r3"]) == 2 and "1 questions could not be measured, first tools" in capsys.readouterr().err


def test_a_small_disk_loses_the_original_early(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(P, "machine", lambda f: here())
    monkeypatch.setattr(E, "fetch_bins", lambda into, cuda: tmp_path)
    monkeypatch.setattr(E, "download", lambda url, dest, size, digest: (dest.parent.mkdir(parents=True, exist_ok=True), dest.write_text("x"), log.append(dest.name), dest)[3])
    b, c = (str(model(tmp_path / f"{n}.gguf", gguf.GGMLQuantizationType.Q8_0)) for n in "bc")
    real, log, made = C.S.find, [], set()
    names = [f"m-BF16-0000{i}-of-00002.gguf" for i in (1, 2)]
    big = S.Source(name="m", size=5, url="https://x/m-BF16.gguf", repo="o/m", parts=[{"url": f"https://x/{n}", "size": 1, "sha256": n} for n in names])
    monkeypatch.setattr(C.S, "find", lambda ref: big if ref == "o/m" else real(ref))

    class Kld:
        def __init__(self, bins, ref, *a, **k):
            self.ref = ref

        def ready(self, x, split):
            return x in made

        def base(self, x, split):
            assert self.ref.exists()
            made.add(x)
            log.append(f"base {x}")

    def evaluate(build, m, data, bins, out, work, ref, **_):
        log.append(build)
        assert not list((tmp_path / "w/models").glob("*"))
        out.write_text("")
        return {"failed": []}

    monkeypatch.setattr(C.V, "Kld", Kld)
    monkeypatch.setattr(C.V, "evaluate", evaluate)
    args = ["check", "o/m", b, "--answers", c, "--small-only", "--save-disk", "--work", "w", "--out"]
    assert cli.main([*args, "r"]) == 0 and log == [*names, "base en", "base vi", "small"]
    assert cli.main([*args, "r2"]) == 0 and log[5:] == ["small"]                          # the original is not fetched again
    assert cli.main(["check", "o/m", b, "--save-disk", "--work", "w"]) == 2 and "needs --answers" in capsys.readouterr().err


def test_a_small_gpu_measures_the_smaller_file(tmp_path, monkeypatch):
    """Only a part of the original goes to a GPU that it does not fit."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(P, "machine", lambda f: {**here(), "gpus": [8 * 2**30]})
    monkeypatch.setattr(E, "fetch_bins", lambda into, cuda: tmp_path / ("cuda" if cuda else "cpu"))
    a, b = model(tmp_path / "a-F16.gguf"), model(tmp_path / "b.gguf", gguf.GGMLQuantizationType.Q8_0)
    real, seen = C.S.find, {}

    def find(ref):
        f = real(ref)
        f.size = 18 * 10**9 if "F16" in str(ref) else 4 * 10**9
        return f

    def evaluate(build, m, data, bins, out, work, ref, *, ngl, parallel, ref_bins, ref_ngl, **_):
        seen[build] = (bins.name, ngl, parallel, ref_bins.name, ref_ngl)
        raise StopIteration

    monkeypatch.setattr(C.S, "find", find)
    monkeypatch.setattr(C.V, "evaluate", evaluate)
    with pytest.raises(StopIteration):
        C.check(str(a), str(b), work="w", out="r", small_only=True)
    assert seen == {"small": ("cuda", 999, 4, "cuda", "auto")}


def test_speed_goes_back_and_forth(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(E, "fetch_bins", lambda into, cuda: tmp_path)
    for n in "ab":
        model(tmp_path / f"{n}.gguf")
    seen = []

    def run(cmd, log, env=None, stdout=None, cwd=None):
        name = cmd[cmd.index("-m") + 1][-6]
        seen.append(name)
        tps = {"a": 10.0, "b": 8.0}[name] + len(seen)
        stdout.write_text(json.dumps([{"n_prompt": 128, "n_gen": 0, "avg_ts": 40.0, "stddev_ts": 0}, {"n_prompt": 0, "n_gen": 32, "avg_ts": tps, "stddev_ts": 0}]))
        return {"peak_rss_mb": 100.0}

    monkeypatch.setattr(E, "run", run)
    assert cli.main(["speed", "a.gguf", "b.gguf", "--work", "w", "--rounds", "2", "--out", "s.json"]) == 0
    assert seen == ["a", "b", "b", "a"]
    d = json.loads((tmp_path / "s.json").read_text())
    assert [round(f["gen_tps"], 1) for f in d["files"]] == [12.5, 10.5] and "84%" in capsys.readouterr().out
