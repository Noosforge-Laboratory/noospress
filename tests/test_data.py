"""Checks on the data files as they are on disk. No network and no model.

The token counts need `tokenizers` and the pinned tokenizer; that part is skipped without them.
"""
import collections, json, re, unicodedata

import pytest

from noospress import data as D

pytestmark = pytest.mark.skipif(not (D.DATA / "eval/reading.jsonl").exists(), reason="data is not built")
NAMES = ("reading", "translation", "tools", "longdoc")


@pytest.fixture(scope="module")
def ev():
    return {n: D.read_jsonl(n + ".jsonl") for n in NAMES}


def test_fields_of_the_contract(ev):
    fields = {"reading": {"passage", "question", "choices", "answer"}, "translation": {"source_lang", "source", "reference"},
              "tools": {"messages", "tools", "expected"}, "longdoc": {"document", "question", "answers"}}
    for n, rows in ev.items():
        for r in rows:
            assert {"id", "lang", "split"} | fields[n] <= r.keys()
            assert r["lang"] in D.LANGS and r["split"] in ("dev", "test")
    assert all(len(r["choices"]) == 4 and len(set(r["choices"])) == 4 and r["answer"] in range(4) for r in ev["reading"])
    assert all(r["source_lang"] != r["lang"] and r["source"] and r["reference"] for r in ev["translation"])


def test_sizes_and_split(ev):
    for n, want in {"reading": 898, "translation": 488, "tools": 105, "longdoc": 61}.items():
        for l in D.LANGS:
            c = collections.Counter(r["split"] for r in ev[n] if r["lang"] == l)
            assert sum(c.values()) == want
            assert 0.28 < c["dev"] / want < 0.40


def test_reading_and_translation_use_the_same_split(ev):
    a = {r["id"].rsplit("-", 1)[0]: r["split"] for r in ev["reading"]}
    b = {r["id"].rsplit("-", 1)[0]: r["split"] for r in ev["translation"]}
    assert a == b


def test_answers_are_parallel(ev):
    by = {l: {r["id"]: r for r in ev["reading"] if r["lang"] == l} for l in D.LANGS}
    assert all(by["en"][i]["answer"] == by["vi"][i]["answer"] for i in by["en"])


def test_vietnamese_has_diacritics(ev):
    for r in ev["tools"]:
        if r["lang"] == "vi":
            assert set(r["messages"][0]["content"].lower()) & D.VI_LETTERS, r["id"]


def test_expected_arguments_follow_from_the_message(ev):
    """Free text arguments must be in the message, word for word."""
    for r in ev["tools"]:
        props = next(t["function"]["parameters"]["properties"] for t in r["tools"] if t["function"]["name"] == r["expected"]["name"])
        said = " ".join(D.words(r["messages"][0]["content"]))
        for k, v in r["expected"]["arguments"].items():
            if props[k]["type"] == "string" and "enum" not in props[k] and not re.search("YYYY|HH:MM|ISO", props[k]["description"]):
                assert " ".join(D.words(v)) in said, (r["id"], r["lang"], k, v)
            assert isinstance(v, {"string": str, "integer": int, "number": (int, float)}[props[k]["type"]])


def test_everything_else():
    pytest.importorskip("tokenizers")
    if not (D.DATA / "calib/mix.txt").exists():
        pytest.skip("calibration is not built")
    text = D.report()       # raises when a rule is broken
    counts = [int(x) for x in re.findall(r"calib/\w+\.txt  (\d+) tokens", text)]
    assert len(counts) == 3 and max(counts) - min(counts) < 1000 and all(abs(c - D.CALIB_TOKENS) < 1000 for c in counts)


def test_shingles_find_an_overlap():
    a = "một hai ba bốn năm sáu bảy tám chín mười mười_một mười_hai mười_ba mười_bốn"
    assert D.shingles(a) & D.shingles("x y " + unicodedata.normalize("NFD", a).upper())
    assert not D.shingles(a) & D.shingles(a.replace("bảy", "7"))


def test_closing_quotes_and_repeated_sentences():
    assert D.alt_text({(1, 0): 'Ông nói: "Đi đi. " Rồi ông đi.', (1, 1): "Rồi ông đi.", (2, 0): "Hết."}) == 'Ông nói: "Đi đi." Rồi ông đi. Hết.'
    assert D.unquote('"a ""b"" c"') == 'a "b" c' and D.unquote('"a" và "b"') == '"a" và "b"'


def test_bot_articles_are_recognised():
    vi = D.BOT_LEAD["vi"].search
    assert vi("Abacetus aeneus là một loài bọ cánh cứng trong họ Carabidae.") and vi("Ambon là một xã trong vùng Provence.")
    assert not vi("Chiến tranh Pháp–Thanh là cuộc xung đột giữa Pháp và nhà Thanh.")
