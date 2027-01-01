import json

import pytest

from noospress import evaluate as E
from noospress import report_model as M
from tests.test_report import World

CFG = M.config("qwen4b")
GOOD = {"broken": {"value": 0.0, "ci": [0, 0], "level": "good"}, "kld": {"value": 0.05, "ci": [0, 0], "level": "good"}, "lost": {"value": 1.0, "ci": [0, 2], "level": "good"}}


class Model(World):
    def __init__(self, root):
        super().__init__(root)
        self.kld = {"bf16": {"vi": 0, "en": 0}, **{b: {"vi": 0.05, "en": 0.05} if "against" in f else {"vi": 0.15, "en": 0.15} for b, f in CFG["files"].items()}}
        self.bytes = {"bf16": 8 * 10**9, **{b: f.get("target_mb", 2000) * 10**6 - 50_000 for b, f in CFG["files"].items()}}
        self.verdict, self.gen = {}, {}

    def run(self):
        """Lays the files out as the Kaggle session leaves them, then collects and judges."""
        out = self.root / "out"
        for b in self.kld:
            self.write(b)
            f = CFG["files"].get(b)
            to = out / "results" / f"{f['file'][:-5]}-check" if f else out / "cache" / "Qwen3.5-4B-8" / "check"
            to.mkdir(parents=True)
            name = "small" if f else "original"
            (to / f"{name}.jsonl").write_text("".join(json.dumps({**d, "build": name}) + "\n" for d in self.lines(b) if d["split"] == "test"))
            E.write_json(to / f"{name}.meta.json", {"model_bytes": self.bytes[b], "failed": []})
            if f:
                E.write_json(to / "check.json", {"verdict": self.verdict.get(b, "good"), "langs": {x: {"signals": GOOD} for x in E.LANGS}})
                (to / "check.md").write_text("x")
                E.write_json(out / "results" / f"{f['file'][:-5]}.json", {})
        E.write_json(out / "results" / "speed.json", {"cpu": "Xeon", "threads": 4, "rounds": 4, "files": [
            {"file": f["file"], "gen_tps": self.gen.get(b, 5.0), "prompt_tps": 20, "peak_rss_mb": 3000} for b, f in CFG["files"].items()]})
        M.collect(CFG, out, self.root)
        return M.write(CFG, self.root, self.data)


@pytest.fixture
def w(tmp_path):
    return Model(tmp_path)


def test_all_conditions_met(w):
    j = w.run()
    assert all(d["publish"] for d in j.values()) and list(j) == ["A", "B", "C"]
    text = (w.root / CFG["results"] / "REPORT.md").read_text()
    assert "Nothing." in text and "12 of 12 cases" in text


def test_each_condition_stops_only_its_file(w):
    w.verdict["A"] = "do not use"
    w.gen["B"] = 4.4                                     # 88%
    w.wrong[("C", "tools", "vi")] = 25                   # clearly worse than Unsloth's 10 of 40
    j = w.run()
    assert [d["publish"] for d in j.values()] == [False] * 3
    assert j["A"]["why"] == ["the check says: do not use"] and "88%" in j["B"]["why"][0] and len(j["B"]["why"]) == 1
    assert len(j["C"]["why"]) == 1 and "tools in Vietnamese is significantly worse" in j["C"]["why"][0]


def test_same_distance_is_enough_for_a_but_not_for_b(w):
    for b in "AB":
        w.kld[b] = {"vi": 0.15, "en": 0.05}
    j = w.run()
    assert j["A"]["publish"] and not j["B"]["publish"] and "not clearly lower" in j["B"]["why"][0]


def test_the_page_holds_only_what_met_the_rule(w):
    from noospress import card_model as C
    w.verdict["C"] = "do not use"
    tasks = {t: {"original": 90.0, "small": 80.0} for t in E.TASKS}
    w.run()
    for p in (w.root / CFG["results"] / "checks").glob("*.json"):
        d = json.loads(p.read_text())
        for x in d["langs"].values():
            x["tasks"] = tasks
        p.write_text(json.dumps(d))
    text, files = C.page(CFG, "a/b", w.root)
    assert files == [CFG["files"][b]["file"] for b in "AB"] and f"`{CFG['files']['C']['file']}`" not in text
    assert "Not published, because it did not meet our rule:** 1760 MB (the check says: do not use)" in text
    assert "| 80.0 | 80.0 | **good** |" in text and "80,0 điểm tiếng Việt" in text and f"a/b:{files[0]}" in text
