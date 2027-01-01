import pytest

from noospress import evaluate as E
from noospress import stability as S

TOOLS = [{"type": "function", "function": {"name": "play", "parameters": {"type": "object", "properties": {"q": {"type": "string"}}}}}]
EN2VI = {"source_lang": "en", "source": "The cat sleeps on the old chair.", "reference": "x"}
VI2EN = {"source_lang": "vi", "source": "Con mèo ngủ trên chiếc ghế cũ.", "reference": "x"}


def out(text, stop="eos"):
    return {"text": text, "stop": stop}


@pytest.mark.parametrize("text,yes", [
    ("Xin chào. " + "Tôi sẽ giúp bạn tìm bài hát. " * 4, True),
    ("list: " + "".join(f"item {i} is here, " for i in range(9)), True),           # only the numbers change
    ("a" * 80, True),
    ("Ha ha ha!", False),                                                           # too short
    ("The bank raised its rate. The bank then raised its rate again. Nobody was surprised by the bank.", False),
    ("Tôi sẽ giúp bạn tìm bài hát của nghệ sĩ. Tôi sẽ giúp bạn tìm bài hát của nghệ sĩ.", False),  # twice is not 3 times
])
def test_loops(text, yes):
    assert S.loops(text) is yes


def test_each_flaw_and_a_clean_answer():
    f = S.flaws
    assert f("translation", EN2VI, out("Con mèo ngủ trên chiếc ghế cũ.")) == []
    assert f("translation", VI2EN, out("The cat sleeps on the old chair.")) == []
    assert f("translation", EN2VI, out(" \n... ")) == ["empty"]
    assert f("translation", EN2VI, out("The cat sleeps on the old chair.")) == ["language"]
    assert f("translation", VI2EN, out("Con mèo ngủ trên chiếc ghế cũ.")) == ["language"]
    assert f("translation", EN2VI, out("Con mèo ngủ trên 椅子 cũ kỹ.")) == ["language"]
    assert f("longdoc", {"document": "He wrote Ωμέγα.", "question": "What?", "answers": ["Ωμέγα"]}, out("Ωμέγα")) == []
    assert f("longdoc", {"document": "x", "question": "What?", "answers": ["a"]}, out("one two three", "limit")) == ["endless"]
    assert f("longdoc", {"document": "x", "question": "What?", "answers": ["a"]}, out("one two three four. " * 9, "limit")) == ["loop"]


def test_tool_format():
    it = {"messages": [{"role": "user", "content": "play"}], "tools": TOOLS, "expected": None}
    good = "<tool_call>\n<function=play>\n<parameter=q>\nx\n</parameter>\n</function>\n</tool_call>"
    assert S.flaws("tools", it, out(good)) == []
    assert S.flaws("tools", it, out("Which song do you mean?")) == []                # no call is not a broken call
    assert S.flaws("tools", it, out(good.replace("play", "sing"))) == ["format"]
    assert S.flaws("tools", it, out("<tool_call>\n{\"name\": \"pl")) == ["format"]
    assert S.flaws("tools", it, out("<function=play>\n<parameter=q>x")) == ["format"]


def world(kld=0.02, lost=0, broken=0, tools_original=100.0):
    """100 answers in each task and language; `lost` and `broken` are counts in Vietnamese."""
    items, a, b = {}, {}, {}
    for t in E.TASKS:
        for x in E.LANGS:
            for n in range(100):
                i = f"i{n:03d}"
                items[(t, x, i)] = {"id": i, "lang": x, "document": "d", "question": "q", "answers": ["a"], **EN2VI, "tools": TOOLS}
                text = "Con mèo ngủ trên chiếc ghế cũ."
                top = tools_original if t == "tools" else 100.0
                a.setdefault((t, x), {})[i] = {"score": top, "output": out(text)}
                b.setdefault((t, x), {})[i] = {"score": 0.0 if x == "vi" and n < lost else top,
                                              "output": out("" if x == "vi" and t in S.GENERATED and n < broken else text)}
    for x in E.LANGS:
        b[("kld", x)] = {f"k{n}": {"score": kld} for n in range(20)}
    return a, b, items


@pytest.mark.parametrize("change,verdict,why", [
    ({}, "good", []),
    ({"kld": 0.06, "lost": 3, "broken": 1}, "good", []),                             # the limits belong to the better level
    ({"kld": 0.07}, "careful", ["distance (en)", "distance (vi)"]),
    ({"lost": 4}, "careful", ["points lost (vi)"]),
    ({"broken": 2}, "careful", ["broken answers (vi)"]),
    ({"broken": 6, "lost": 4}, "do not use", ["broken answers (vi)"]),
    ({"lost": 11}, "do not use", ["points lost (vi)"]),
])
def test_the_worst_signal_decides(change, verdict, why):
    j = S.judge(*world(**change))
    assert (j["verdict"], j["because"]) == (verdict, why) and not j["notes"]


def test_what_is_missing_is_said():
    a, b, items = world()
    del b[("kld", "vi")]
    j = S.judge(a, b, items)
    assert "vi: distance was not measured" in j["notes"] and j["verdict"] == S.OPEN  # missing is not good
    a, b, items = world(tools_original=10.0)
    j = S.judge(a, b, items)
    assert sum("left out" in n for n in j["notes"]) == 2 and j["langs"]["vi"]["signals"]["lost"]["items"] == 300
    assert S.judge({}, {}, {})["verdict"] is None
