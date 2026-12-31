import json

import numpy as np
import pytest

from noospress import evaluate as E
from noospress import report as R

N = 40  # items for each task, language and split
SIZE = {**{u: t * 10**6 for t, u in R.POINTS.values()}, "bf16": 3_775_709_216, R.Q4: 1_280_835_840}


class World:
    """Synthetic results for all 22 builds, where the right answer is known."""

    def __init__(self, root):
        self.root, self.data, self.results = root, root / "data", root / "results"
        (self.data / "eval").mkdir(parents=True)
        (self.results / "raw").mkdir(parents=True)
        for t in E.TASKS:
            rows = [{"id": f"{s}{i}", "lang": x, "split": s, **{k: self.field(k) for k in E.FIELDS[t]}}
                    for x in E.LANGS for s in E.SPLITS for i in range(N)]
            (self.data / "eval" / f"{t}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        noise = np.random.default_rng(1)
        self.block = {(x, i): abs(noise.normal(1, 0.2)) for x in E.LANGS for s in E.SPLITS for i in E.kld_ids(s)}
        self.kld = {b: {"vi": 0.20, "en": 0.20} for b in R.BUILDS}  # by build, language and, if given, split
        self.kld["bf16"] = {"vi": 0.0, "en": 0.0}
        self.wrong = {}  # (build, task, lang) -> number of test items that are wrong, of 40
        self.bytes = {b: SIZE.get(b) or R.POINTS[b.split("-")[0]][0] * 10**6 - 50_000 for b in R.BUILDS}
        self.extra = np.random.default_rng(2)

    @staticmethod
    def field(k):
        return {"choices": list("abcd"), "answer": 0, "answers": ["x"], "expected": {"name": "f"}, "messages": [], "tools": []}.get(k, "t")

    def write(self, build):
        lines = []
        def put(task, lang, split, i, score, output):
            lines.append({"build": build, "task": task, "lang": lang, "split": split, "id": i, "score": score, "output": output})
        for x in E.LANGS:
            for s in E.SPLITS:
                level = self.kld[build].get(f"{x}.{s}", self.kld[build].get(x))
                for i in E.kld_ids(s):
                    put("kld", x, s, i, level * self.block[(x, i)] * self.extra.normal(1, 0.02), {"base": f"{x}{s}"})
                for t in E.TASKS:
                    bad = self.wrong.get((build, t, x), 10)
                    for i in range(N):
                        put(t, x, s, f"{s}{i}", 0.0 if i < bad else 100.0, {"prompt": f"{t}{x}{i}", "text": ""})
        self.save(build, lines)
        E.write_json(self.results / "raw" / f"{build}.meta.json", {"build": build, "model_bytes": self.bytes[build], "failed": []})

    def save(self, build, lines):
        (self.results / "raw" / f"{build}.jsonl").write_text("".join(json.dumps(d) + "\n" for d in lines))

    def lines(self, build):
        return [json.loads(x) for x in (self.results / "raw" / f"{build}.jsonl").read_text().splitlines()]

    def speed(self, build, prompt, gen, cpu="Xeon", sd=0.1):
        E.write_json(self.results / "raw" / f"{build}.speed.json",
                     {"build": build, "cpu": cpu, "threads": 4, "prompt_tps": prompt, "prompt_tps_sd": sd, "gen_tps": gen,
                      "gen_tps_sd": sd, "peak_rss_mb": 1200, "file_mb": self.bytes[build] / 1e6})

    def judge(self):
        self.j = R.write(self.results, self.data)
        self.text = (self.results / "REPORT.md").read_text()
        self.summary = json.loads((self.results / "summary.json").read_text())
        return self.j

    def card(self, build):
        return (self.results / "cards" / f"{build}.md").read_text()


@pytest.fixture
def w(tmp_path):
    return World(tmp_path)


def ours(w, points=R.POINTS, matrix="mix", **kld):
    for p in points:
        w.kld[f"{p}-{matrix}"] = {"vi": 0.15, "en": 0.20, **kld}


def fill(w):
    for b in R.BUILDS:
        w.write(b)
    return w.judge()


def test_clear_win(w):
    ours(w)
    j = fill(w)
    assert (j["verdict"], j["wins"]) == ("GO ON", 4)
    assert all(p["pick"].endswith("-mix") for p in j["points"].values())
    c = j["points"]["s860"]["kld"]["vi"]
    assert c["diff"] == pytest.approx(-0.05, abs=0.003) and c["ci"][0] < c["diff"] < c["ci"][1] < 0
    assert j["promise"]["state"] == "kept" and "**Go on.** 4 of 4" in w.text and "The promise is kept" in w.text
    assert w.summary["verdict"] == "GO ON" and set(w.summary["builds"]) == set(R.BUILDS)
    assert len(list((w.results / "cards").glob("*.md"))) == len(R.BUILDS) == 22
    assert all(f"`{b}`" in w.text for b in R.BUILDS)


@pytest.mark.parametrize("points,verdict", [(["s768"], "STOP"), (["s768", "s932"], "GO ON")])
def test_two_points_are_needed(w, points, verdict):
    ours(w, points)
    j = fill(w)
    assert (j["verdict"], j["wins"]) == (verdict, len(points))


def test_tie_stops(w):
    j = fill(w)
    assert (j["verdict"], j["wins"]) == ("STOP", 0)
    assert "**Stop.** The rule failed" in w.text and "not clearly lower" in w.text


def test_vietnamese_win_with_english_loss_stops(w):
    for m in R.MATRICES:  # no matrix keeps English, so the best one for Vietnamese is still judged, and fails
        ours(w, matrix=m, en=0.23, vi=0.15 if m == "vi" else 0.18)
    j = fill(w)
    assert all(p["pick"].endswith("-vi") for p in j["points"].values())
    assert (j["verdict"], j["wins"]) == ("STOP", 0)
    p = j["points"]["s768"]
    assert p["kld"]["vi"]["ci"][1] < 0 and p["kld"]["en"]["ratio_ci"][1] > 1.02 and "guard: English KLD" in w.text


def test_pick_keeps_english_on_dev(w):
    ours(w, matrix="vi", vi=0.12, en=0.23)  # best in Vietnamese, but loses English
    ours(w, matrix="mix")
    j = fill(w)
    assert all(p["pick"].endswith("-mix") for p in j["points"].values()) and j["verdict"] == "GO ON"


def test_task_that_is_significantly_worse_stops(w):
    ours(w)
    for p in ("s768", "s860", "s932"):
        w.wrong[(f"{p}-mix", "tools", "en")] = 25
    j = fill(w)
    assert (j["verdict"], j["wins"]) == ("STOP", 1)
    assert "guard: tools in English is significantly worse (-37.5 points)" in w.text


def test_pick_uses_dev_only(w):
    for p in R.POINTS:
        w.kld[f"{p}-en"] = {"vi.dev": 0.10, "vi.test": 0.30, "en": 0.2}  # best on dev, worst on test
        w.kld[f"{p}-vi"] = {"vi.dev": 0.19, "vi.test": 0.05, "en": 0.2}  # best on test
    j = fill(w)
    assert all(p["pick"].endswith("-en") for p in j["points"].values()) and j["verdict"] == "STOP"


def test_one_missing_item_blocks_go_on(w):
    ours(w)
    fill(w)
    w.save("s768-unsloth", w.lines("s768-unsloth")[:-1])  # not even part of a comparison
    j = w.judge()
    assert (j["verdict"], j["wins"]) == ("INCOMPLETE", 4)
    assert "**No verdict.**" in w.text and "s768-unsloth: longdoc vi test 1 of 40" in w.text
    assert "missing (39 of 40)" in w.text


@pytest.mark.parametrize("drop", [("s1024-en", "kld", "dev"), ("s1024-mix", "kld", "test"), ("unsloth-Q3_K_S", "reading", "test")])
def test_missing_comparison_leaves_the_point_open(w, drop):
    ours(w)
    fill(w)
    b, t, s = drop
    w.save(b, [d for d in w.lines(b) if (d["task"], d["split"]) != (t, s)])
    j = w.judge()
    assert (j["verdict"], j["wins"], j["points"]["s1024"]["state"]) == ("INCOMPLETE", 3, "undecided")


def test_nothing_measured(w):
    j = w.judge()
    assert (j["verdict"], j["undecided"]) == ("INCOMPLETE", 4) and j["promise"]["state"] == R.MISSING


def test_stop_is_certain_even_with_missing_data(w):
    ours(w, ["s1024"])
    fill(w)
    (w.results / "raw" / "s860-mix.jsonl").unlink()  # one win and one open point could still reach two
    assert w.judge()["verdict"] == "INCOMPLETE"
    w.kld["s1024-mix"]["vi"] = 0.2
    w.write("s1024-mix")
    assert w.judge()["verdict"] == "STOP"


def test_score_that_is_no_number_counts_as_missing(w):
    ours(w)
    fill(w)
    rows = w.lines("s932-mix")
    rows[5]["score"] = None
    w.save("s932-mix", rows)
    assert w.judge()["verdict"] == "INCOMPLETE"


@pytest.mark.parametrize("break_", ["prompt", "base", "twice", "self"])
def test_inconsistent_measurement_blocks(w, break_):
    ours(w)
    if break_ == "self":
        w.kld["bf16"]["vi"] = 0.01
    fill(w)
    rows = w.lines("s768-mix")
    if break_ == "twice":
        rows.append(rows[0])
    elif break_ != "self":
        next(d for d in rows if break_ in d["output"])["output"][break_] = "other"
    w.save("s768-mix", rows)
    assert w.judge()["verdict"] == "INCOMPLETE" and "- Inconsistent:" in w.text


def test_file_above_the_target_cannot_win(w):
    ours(w)
    w.bytes["s860-mix"] = 860_000_001
    j = fill(w)
    assert j["points"]["s860"]["state"] == "no win" and j["wins"] == 3


def test_promise(w):
    ours(w)
    w.wrong[("s1024-mix", "reading", "vi")] = 20  # 25 points on one of four tasks
    j = fill(w)
    assert j["promise"]["state"] == "broken" and "**The promise is broken**" in w.text
    assert j["promise"]["loss"][R.Q4]["vi"]["change"] == pytest.approx(-6.25)
    w.wrong[("s1024-mix", "reading", "vi")] = 11  # 2.5 points on one task: 0.6 on average, but uncertain
    w.write("s1024-mix")
    assert w.judge()["promise"]["state"] == "not shown" and "not shown to hold" in w.text
    w.wrong.clear()
    w.bytes["s1024-mix"] = 1_030_000_000
    w.write("s1024-mix")
    assert w.judge()["promise"]["state"] == "broken"


def test_speed_is_shown_and_never_blocks(w):
    ours(w)
    assert fill(w)["verdict"] == "GO ON"
    assert "Missing, does not block the verdict: speed of" in w.text
    assert "Speed next to Q4_K_M: missing." in w.card("s768-mix")
    w.speed(R.Q4, 50, 10)
    w.speed("s768-mix", 30, 8)
    w.speed("unsloth-UD-IQ2_XXS", 40, 8)
    w.speed("s860-mix", 60, 12)
    w.speed("s932-mix", 30, 8, cpu="EPYC")
    w.speed("s1024-mix", 49.9, 10)
    assert w.judge()["verdict"] == "GO ON"
    assert "**Smaller but slower than Q4_K_M**: reading the prompt 40% slower, writing 20% slower." in w.text
    c = w.card("s768-mix")
    assert "Smaller but slower" in c and "| Prompt, tokens/s | 30.0 ± 0.1 | 40.0 ± 0.1 | 50.0 ± 0.1 |" in c
    assert "prompt 0.75x, writing 1.00x" in w.text
    assert "Not slower" in w.card("s860-mix") and "Not slower" in w.card("s1024-mix")
    assert "not comparable, the CPU model or the threads differ" in w.card("s932-mix")


def test_broken_speed_file_is_missing(w):
    ours(w)
    fill(w)
    (w.results / "raw" / "s768-mix.speed.json").write_text('{"build": "s768-mix", "gen_tps": 5}')
    assert w.judge()["verdict"] == "GO ON" and w.summary["builds"]["s768-mix"]["speed"] is None


def test_failed_items_are_listed(w):
    ours(w)
    fill(w)
    E.write_json(w.results / "raw" / "s768-mix.meta.json", {"model_bytes": 1, "failed": [{"task": "tools", "lang": "vi", "id": "q", "error": "boom"}]})
    w.judge()
    assert '"error": "boom"' in w.text and "boom" in w.card("s768-mix")


def test_same_input_gives_the_same_numbers(w):
    ours(w)
    fill(w)
    first = w.summary
    w.judge()
    assert w.summary == first


def test_bootstrap_interval_against_the_formula(w):
    """The interval of a paired mean must agree with mean ± 1.96 standard errors."""
    fill(w)
    res = R.Results(w.results, w.data)
    a, b = (res.values(x, "kld", "vi") for x in ("s768-vi", "unsloth-UD-IQ2_XXS"))
    c = R.compare(res, "s768-vi", "unsloth-UD-IQ2_XXS", "kld", "vi")
    se = (a - b).std(ddof=1) / len(a) ** 0.5
    assert c["ci"] == pytest.approx([(a - b).mean() - 1.96 * se, (a - b).mean() + 1.96 * se], abs=0.15 * se)


def test_items_of_one_passage_are_drawn_together(w):
    """Four copies of each answer hold no more information than one: the interval must not shrink."""
    fill(w)
    res = R.Results(w.results, w.data)
    ids = res.expected[("reading", "vi", "test")]
    rng = np.random.default_rng(3)
    per_group = rng.choice([0.0, 100.0], N // 4)
    res.scores[("s768-vi", "reading", "vi", "test")] = {i: per_group[n // 4] for n, i in enumerate(ids)}
    res.scores[("bf16", "reading", "vi", "test")] = {i: 50.0 for i in ids}
    width = lambda: np.subtract(*R.compare(res, "s768-vi", "bf16", "reading", "vi")["ci"][::-1])
    alone = width()
    res.groups = {("reading", "vi", i): n // 4 for n, i in enumerate(ids)}
    assert width() == pytest.approx(2 * alone, rel=0.2)
