import json

import pytest

from noospress import report as R
from noospress import report_fast as F
from tests.test_report import World


class Fast(World):
    def __init__(self, root):
        super().__init__(root)
        for b in F.FAST:
            self.kld[b] = {"vi": 0.16, "en": 0.18}  # better than Unsloth's 0.20
            self.bytes[b] = R.POINTS[b.split("-")[0]][0] * 10**6 - 50_000
        self.gen = {R.Q4: 12.0, **{b: 11.5 for b in F.FAST}}
        self.timed = {}

    def run(self):
        for b in (*R.BUILDS, *F.FAST):
            self.write(b)
        (self.results / "builds").mkdir(exist_ok=True)
        (self.results / "fast").mkdir(exist_ok=True)
        for b in F.FAST:
            (self.results / "builds" / f"{b}.json").write_text(json.dumps({"build": b, "sha256": b}))
        rows = [{"build": b, "cpu": "Xeon", "threads": 4, "prompt_tps": 50, "gen_tps": g, "peak_rss_mb": 1500,
                 "sha256": self.timed.get(b, b)} for b, g in self.gen.items()]
        (self.results / "fast" / "speed.json").write_text(json.dumps({"rows": rows}))
        return F.write(self.results, self.data)


@pytest.fixture
def w(tmp_path):
    return Fast(tmp_path)


def test_fast_and_better_is_published(w):
    j = w.run()
    assert {d["verdict"] for d in j.values()} == {"publish"}
    assert "both conditions met" in (w.results / "fast" / "REPORT.md").read_text()


def test_each_condition_alone_stops_a_file(w):
    w.gen["s1024-fast"] = 10.7  # 89%
    w.kld["s932-fast"] = {"vi": 0.20, "en": 0.18}  # not better in Vietnamese
    j = w.run()
    assert [j[p]["verdict"] for p in F.POINTS] == ["no", "no", "publish"]
    assert "89% of the speed" in " ".join(j["s1024"]["why"])


def test_speed_that_is_missing_or_of_another_file_blocks(w):
    del w.gen["s1024-fast"]
    w.timed["s860-fast"] = "another"
    j = w.run()
    assert [j[p]["verdict"] for p in F.POINTS] == ["undecided", "publish", "undecided"]
    assert "not the file that was scored" in " ".join(j["s860"]["why"])
