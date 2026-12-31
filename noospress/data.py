"""Rebuild every data file of step 1 from pinned sources (see data/SOURCES.md).

    python -m noospress.data eval     # test sets
    python -m noospress.data calib    # calibration text (needs the test sets, to exclude overlap)
    python -m noospress.data check    # all checks, prints a report
    python -m noospress.data all

Needs `pyarrow` and `tokenizers>=1.0` (which brings huggingface_hub). Stays below 400 MB of memory.
"""
import collections, hashlib, inspect, json, pathlib, random, re, sys, tarfile, time, unicodedata, urllib.error, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, SRC, CACHE = ROOT / "data", ROOT / "data/src", ROOT / ".work/data-src"
SEED = 20261231
LANGS = ("en", "vi")
HF = "https://huggingface.co/datasets/"
BB, XQ = "c8e56b6fb6e58e7000e648ffb8828375ac7c059b", "51adfef1c1287aab1d2d91b5bead9bcfb9c68583"
WIKI, TOK = "b04c8d1ceb2f5cd4588862100d08de323dccfbaa", "15852e8c16360a2fea060d615a32b45270f8a8fc"

# local name -> (url, sha256)
PINS = {
    "tokenizer.json": (f"https://huggingface.co/Qwen/Qwen3.5-2B/resolve/{TOK}/tokenizer.json", "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"),
    "belebele.en.jsonl": (f"{HF}facebook/belebele/resolve/{BB}/data/eng_Latn.jsonl", "15af884c2b5994fdc71199e79d553a1864b08ce1b31894aa87f6be925a064a31"),
    "belebele.vi.jsonl": (f"{HF}facebook/belebele/resolve/{BB}/data/vie_Latn.jsonl", "7c93436c0551a0a66f38e2c7ab7386accb23cced283f77300e50164105dbf88c"),
    "xquad.en.parquet": (f"{HF}google/xquad/resolve/{XQ}/xquad.en/validation-00000-of-00001.parquet", "e769714c0b750622a2a70e3b5250f6040ef8578e859dff0b9faf4612287e0083"),
    "xquad.vi.parquet": (f"{HF}google/xquad/resolve/{XQ}/xquad.vi/validation-00000-of-00001.parquet", "52442ff8696ea0efa6595c67f2cdbd1a366e12cdb0dcaabbe0855bc4b5724ced"),
    "alt.zip": ("https://www2.nict.go.jp/astrec-att/member/mutiyama/ALT/ALT-Parallel-Corpus-20191206.zip", "05f7b31b517d4c4e074bb7fb57277758c0e3e15d1ad9cfc5727e9bce79b07bbd"),
    "massive.tar.gz": ("https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz", "4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577"),
}
CALIB_TOKENS = 250_000
EXCERPT_TOKENS = 1_200          # at most this much from one article
KLD_TOKENS = {"dev": 21_500, "test": 42_500}   # English; Vietnamese is the same articles, so it is longer
LONGDOC = {"min_en": 4_000, "max_vi": 6_000}


# ---------- small helpers ----------
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def fetch(name):
    url, want = PINS[name]
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        with urllib.request.urlopen(url) as r, open(part, "wb") as f:
            while b := r.read(1 << 20):
                f.write(b)
        part.rename(path)
    if sha256(path) != want:
        raise SystemExit(f"SHA-256 of {name} is not the pinned one: {sha256(path)}")
    return path


def clean(s):
    s = unicodedata.normalize("NFC", s).replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"[ \t]+", " ", s.replace("Â°", "°")).strip()


def unquote(s):
    """Some Belebele passages still carry their CSV quoting: "... ""word"" ..." """
    if len(s) > 1 and s[0] == s[-1] == '"' and '"' not in s[1:-1].replace('""', ""):
        s = s[1:-1].replace('""', '"')
    return s


_tok = None
def tokens(s):
    global _tok
    if _tok is None:
        from tokenizers import Tokenizer
        _tok = Tokenizer.from_file(str(fetch("tokenizer.json"))).compile()
    return len(_tok.encode(s, add_special_tokens=False).ids)


def words(s):
    return re.findall(r"\w+", unicodedata.normalize("NFC", s).lower())


def shingles(s, k=13):
    w = words(s)
    return {hash(" ".join(w[i:i + k])) for i in range(len(w) - k + 1)}


def write_jsonl(name, rows):
    with open(DATA / "eval" / name, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(name):
    return [json.loads(x) for x in open(DATA / "eval" / name, encoding="utf-8")]


def pick_dev(keys, tag, share=1 / 3):
    """Choose the dev part of a list of keys: same answer on every run."""
    keys = sorted(keys)
    random.Random(f"{SEED}-{tag}").shuffle(keys)
    return set(keys[:round(len(keys) * share)])


# ---------- Belebele: reading and translation ----------
def belebele():
    rows = {l: {(r["link"], r["question_number"]): r for r in map(json.loads, open(fetch(f"belebele.{l}.jsonl"), encoding="utf-8"))}
            for l in LANGS}
    assert rows["en"].keys() == rows["vi"].keys()
    links = sorted({k[0] for k in rows["en"]})
    return rows, links, pick_dev(links, "belebele")


def build_reading_translation():
    rows, links, dev = belebele()
    num = {u: i for i, u in enumerate(links)}
    order = links[:]
    random.Random(f"{SEED}-order").shuffle(order)   # any prefix of a file is a fair sample
    rank = {u: i for i, u in enumerate(order)}
    keys = sorted(rows["en"], key=lambda k: (rank[k[0]], k[1]))
    reading = []
    passage = {(l, k[0]): clean(unquote(r["flores_passage"].strip())) for l in LANGS for k, r in rows[l].items()}
    for lang in LANGS:
        for k in keys:
            r = rows[lang][k]
            if len({clean(rows["en"][k][f"mc_answer{i}"]) for i in range(1, 5)}) < 4:
                continue        # 2 questions list the same choice twice
            assert r["correct_answer_num"] == rows["en"][k]["correct_answer_num"]
            reading.append(dict(id=f"bb-{num[k[0]]:03d}-q{k[1]}", lang=lang, split="dev" if k[0] in dev else "test",
                                passage=passage[lang, k[0]], question=clean(r["question"]),
                                choices=[clean(r[f"mc_answer{i}"]) for i in range(1, 5)],
                                answer=int(r["correct_answer_num"]) - 1, domain=k[0].split("/")[2].split(".")[1]))
    write_jsonl("reading.jsonl", reading)
    # `lang` is the language the model has to write
    write_jsonl("translation.jsonl", [
        dict(id=f"bb-{num[u]:03d}-{s}2{t}", lang=t, split="dev" if u in dev else "test", source_lang=s,
             source=passage[s, u], reference=passage[t, u])
        for s, t in (("en", "vi"), ("vi", "en")) for u in order])


# ---------- ALT (Wikinews) and Belebele: text for KLD ----------
def alt_articles():
    out = {}
    with zipfile.ZipFile(fetch("alt.zip")) as z:
        for lang in LANGS:
            d = out[lang] = collections.defaultdict(dict)
            for line in z.read(f"ALT-Parallel-Corpus-20191206/data_{lang}.txt").decode("utf-8").splitlines():
                key, _, text = line.partition("\t")
                _, article, sent = key.split(".")
                a, _, b = sent.partition("-")
                d[article][int(a), int(b or 0)] = clean(text)
    return out


def alt_text(sents):
    """One article as running text. Sentences `n-1` that repeat a part of sentence `n` are dropped."""
    keep = [t for (a, b), t in sorted(sents.items()) if t and not (b and t in sents.get((a, 0), ""))]
    text = " ".join(keep)
    text = re.sub(r"\bNew(Zealand|York)\b", r"New \1", text)
    return re.sub(r'([,.?!]) "(?=\s|$)', r'\1"', text)     # `, "` before a space is a closing quote


def build_kld():
    """Half ALT news articles, half Belebele passages (by English tokens), shuffled. Both languages get the same units."""
    arts = alt_articles()
    rows, links, dev = belebele()
    passage = {l: {k[0]: clean(unquote(r["flores_passage"].strip())) for k, r in rows[l].items()} for l in LANGS}
    seen = {l: set().union(*map(shingles, passage[l].values())) for l in LANGS}
    news = []
    for a in sorted(arts["en"]):
        t = {l: alt_text(arts[l][a]) for l in LANGS}
        if arts["en"][a].keys() != arts["vi"][a].keys() or len(arts["en"][a]) < 6:
            continue
        if any(shingles(t[l]) & seen[l] for l in LANGS):   # FLORES also took text from Wikinews
            continue
        news.append((f"alt-{a}", t))
    rnd = random.Random(f"{SEED}-kld")
    rnd.shuffle(news)
    news, used = iter(news), {}
    for split, budget in KLD_TOKENS.items():
        short = [(f"bb-{i:03d}", {l: passage[l][u] for l in LANGS}) for i, u in enumerate(links) if (u in dev) == (split == "dev")]
        rnd.shuffle(short)
        units = []
        for source in (iter(short), news):
            n = 0
            while n < budget / 2:
                units.append(next(source))
                n += tokens(units[-1][1]["en"])
        rnd.shuffle(units)
        used[split] = [i for i, _ in units]
        for l in LANGS:
            # one paragraph for each unit, so that both files have the same number of them
            text = "\n\n".join(re.sub(r"\s*\n\s*", " ", t[l]) for _, t in units)
            (DATA / f"eval/kld/{l}.{split}.txt").write_text(text + "\n", encoding="utf-8")
    (DATA / "eval/kld/units.json").write_text(json.dumps(used, indent=0) + "\n")


# ---------- function calling ----------
CONFLICTS = [{"play_audiobook", "play_song", "play_artist", "play_game"}, {"get_weather", "get_current_time"},
             {"set_alarm", "set_timer"}, {"get_exchange_rate", "convert_currency"}, {"order_food", "find_recipe"},
             {"get_traffic", "get_route"}, {"order_food", "book_table"}, {"delete_list", "remove_from_list"}, {"create_meeting", "book_appointment"}, {"book_flight", "book_train_ticket"}]


def tool_schema(name, spec, lang):
    props = {}
    for arg, (typ, en, vi, *enum) in spec["p"].items():
        props[arg] = {"type": typ, "description": en if lang == "en" else vi} | ({"enum": enum[0]} if enum else {})
    return {"type": "function", "function": {"name": name, "description": spec[lang],
            "parameters": {"type": "object", "properties": props, "required": list(props)}}}


def build_tools():
    cat = json.loads((SRC / "tools_catalog.json").read_text(encoding="utf-8"))
    raw = {}
    with tarfile.open(fetch("massive.tar.gz")) as t:
        for lang, name in (("en", "en-US"), ("vi", "vi-VN")):
            raw[lang] = {r["id"]: r["utt"] for r in map(json.loads, t.extractfile(f"1.1/data/{name}.jsonl"))}
    items = []
    for r in map(json.loads, open(SRC / "tools_massive.jsonl", encoding="utf-8")):
        for l in LANGS:     # we only restored capitals and punctuation
            assert "".join(words(r[l][0])) == "".join(words(raw[l][r["m"]])), (r["m"], l, raw[l][r["m"]])
        items.append((f"massive-{r['m']}", r["tool"], {l: r[l] for l in LANGS}))
    for r in map(json.loads, open(SRC / "tools_written.jsonl", encoding="utf-8")):
        both = {l: [r[l], {k: v.split("|")[i if "|" in v else 0] if isinstance(v, str) else v for k, v in r["args"].items()}]
                for i, l in enumerate(LANGS)}
        items.append((f"written-{r['w']}", r["tool"], both))
    random.Random(f"{SEED}-tools").shuffle(items)
    dev = set()
    for kind in ("massive", "written"):
        dev |= pick_dev([i for i, _, _ in items if i.startswith(kind)], "tools-" + kind)
    rows = []
    for lang in LANGS:
        for id_, tool, both in items:
            rnd = random.Random(f"{SEED}-{id_}")
            bad = set().union(*(c for c in CONFLICTS if tool in c))
            names = [tool] + rnd.sample(sorted(set(cat) - bad - {tool}), 3)
            rnd.shuffle(names)
            text, args = both[lang]
            assert args.keys() == cat[tool]["p"].keys(), id_
            rows.append(dict(id=id_, lang=lang, split="dev" if id_ in dev else "test",
                             messages=[{"role": "user", "content": clean(text)}],
                             tools=[tool_schema(n, cat[n], lang) for n in names],
                             expected={"name": tool, "arguments": args}))
    write_jsonl("tools.jsonl", rows)


# ---------- long documents (XQuAD) ----------
def wiki_text(s):
    return clean(re.sub(r" ?\[(cập nhật|update|\d+|citation needed)\]", "", clean(s)))


def build_longdoc():
    import pyarrow.parquet as pq
    picks = json.loads((SRC / "longdoc_picks.json").read_text(encoding="utf-8"))
    rows = {l: pq.read_table(fetch(f"xquad.{l}.parquet")).to_pylist() for l in LANGS}
    assert [r["id"] for r in rows["en"]] == [r["id"] for r in rows["vi"]]
    para = {l: list(dict.fromkeys(r["context"] for r in rows[l])) for l in LANGS}
    index = {r["id"]: para["en"].index(r["context"]) for r in rows["en"]}
    assert all(para["vi"].index(r["context"]) == index[r["id"]] for r in rows["vi"]) and len(para["en"]) == 240
    size = {l: [tokens(wiki_text(p)) + 1 for p in para[l]] for l in LANGS}
    # XQuAD has 48 articles with 5 paragraphs each, in order. Articles are split, so dev and test share no paragraph.
    dev = pick_dev(range(48), "longdoc")
    chosen = {l: {r["id"]: r for r in rows[l] if r["id"][-6:] in picks} for l in LANGS}
    out = {l: [] for l in LANGS}
    for split in ("dev", "test"):
        arts = [a for a in range(48) if (a in dev) == (split == "dev")]
        qs = [q for q in chosen["en"] if index[q] // 5 in arts]
        rnd = random.Random(f"{SEED}-longdoc-{split}")
        rnd.shuffle(qs)
        for n, q in enumerate(qs):
            want, best = (n + 0.5) / len(qs), None
            mine = index[q] // 5
            for _ in range(3000):       # random orders of whole articles; keep the one closest to the wanted depth
                order = [mine] + rnd.sample([a for a in arts if a != mine], rnd.randint(2, 6))
                rnd.shuffle(order)
                ps = [a * 5 + i for a in order for i in range(5)]
                total = {l: sum(size[l][p] for p in ps) for l in LANGS}
                if total["en"] < LONGDOC["min_en"] or total["vi"] > LONGDOC["max_vi"]:
                    continue
                before = ps[:ps.index(index[q])]
                depth = {l: sum(size[l][p] for p in before) / total[l] for l in LANGS}
                if best is None or abs(depth["en"] - want) < abs(best[1]["en"] - want):
                    best = ps, depth
            ps, depth = best
            for l in LANGS:
                r = chosen[l][q]
                first = re.sub(r"^năm (?=\d)", "", clean(r["answers"]["text"][0]).strip(' .,"'), flags=re.I)
                forms = [first] + picks[q[-6:]][l]
                if re.fullmatch(r"\d{1,3}([.,]\d{3})+", first):     # 40,000 and 40.000 are both right
                    forms += [re.sub(r"[.,]", c, first) for c in (",", ".", "")]
                answers = list(dict.fromkeys(forms))
                out[l].append(dict(id=f"xquad-{q}", lang=l, split=split, document="\n\n".join(wiki_text(para[l][p]) for p in ps),
                                   question=clean(r["question"]), answers=answers, depth=round(depth[l], 3)))
    write_jsonl("longdoc.jsonl", out["en"] + out["vi"])


# ---------- Wikipedia: calibration ----------
STOP = {"en": "references|see also|external links|notes|further reading|bibliography|sources|citations|footnotes|gallery|discography|filmography",
        "vi": "tham khảo|xem thêm|liên kết ngoài|chú thích|ghi chú|thư mục|nguồn|đọc thêm|tài liệu tham khảo|nguồn tham khảo|thư viện ảnh|hình ảnh|danh sách đĩa nhạc"}
BAD_TITLE = re.compile(r"^(list of|lists of|timeline|index of|outline of|danh sách|niên biểu|thể loại)|\((disambiguation|định hướng)\)|^\d+$|^(năm |tháng )?\d+|porn|\bsex|khiêu dâm|tình dục|dương vật|âm đạo", re.I)
# first sentences typical of mass-made articles
BOT_LEAD = {"en": re.compile(r"census|is a (species|genus)|is an? (unincorporated|census-designated|village|commune|municipality|minor planet|asteroid)", re.I),
            "vi": re.compile(r"là (một |tên )?(loài|chi |phân loài|họ |xã|thị trấn|thị xã|làng|đô thị|khu tự quản|huyện|hạt|quận|thành phố|tiểu hành tinh|thiên hà|sao |ngôi sao|sông|suối|hồ |núi|hòn đảo|đảo|trấn|hương|ga |hợp chất)|thuộc (tỉnh|bang|vùng|quận|huyện|họ|chi)\b|tiểu hành tinh|điều tra dân số", re.I)}
DAMAGED = re.compile(r"\(\s*[;,.)]|\(\s*(tiếng|chữ|phiên âm|pronounced)[^)]{0,25}[:;]\s*\)|\\displaystyle|\{|\}|\||https?:|<|>|\s,|, ,|=")
VI_LETTERS = set("ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")


def prose(text, lang):
    """The good paragraphs of an article, up to its reference sections."""
    out = []
    for p in text.split("\n"):
        p = clean(p)
        if re.fullmatch(f"({STOP[lang]})", p.strip(" :").lower()):
            break
        letters = [c for c in p.lower() if c.isalpha()]
        if len(p) < 200 or p[-1] not in '.!?"”»)' or DAMAGED.search(p) or not letters:
            continue
        if sum(c.isdigit() for c in p) > 0.05 * len(p) or len(letters) < 0.72 * len(p):
            continue
        share = sum(c in VI_LETTERS for c in letters) / len(letters)
        if lang == "vi" and share < 0.18 or lang == "en" and share > 0.02:
            continue
        out.append(p)
    return out


def wiki_history(lang, page):
    """Who made the article, when and how: from the live API once, then from data/src/wiki_history.json."""
    path = SRC / "wiki_history.json"
    if not hasattr(wiki_history, "seen"):
        wiki_history.seen = json.loads(path.read_text()) if path.exists() else {}
    key = f"{lang}:{page}"
    if key not in wiki_history.seen:
        url = (f"https://{lang}.wikipedia.org/w/api.php?action=query&format=json&prop=revisions&pageids={page}"
               "&rvlimit=1&rvdir=newer&rvprop=user%7Ctimestamp%7Ctags")
        req = urllib.request.Request(url, headers={"User-Agent": "dataset-builder/0.1 (python-urllib)"})
        for attempt in range(6):
            time.sleep(3)       # slow on purpose: this is a shared public service
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    info = json.load(r)["query"]["pages"][str(page)]
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 5:
                    raise
                wait = e.headers.get("Retry-After", "")
                time.sleep(int(wait) + 1 if wait.isdigit() else 60 * (attempt + 1))
        rev = info.get("revisions", [{}])[0]
        wiki_history.seen[key] = [rev.get("user", ""), rev.get("timestamp", ""), rev.get("tags", [])]
        path.write_text(json.dumps(wiki_history.seen, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    return wiki_history.seen[key]


def human_made(lang, page):
    """Not made by a bot, not made with the translation tool (machine translation), and older than ChatGPT."""
    user, when, tags = wiki_history(lang, page)
    if not when:
        return "page is gone"
    if re.search(r"bot\b|bot\d*$|^bot|script", user, re.I):
        return "made by a bot"
    if any("contenttranslation" in t for t in tags):
        return "made with machine translation"
    if when >= "2022-11-30":
        return "newer than ChatGPT"
    return ""


def wiki_articles(lang, per_group=8):
    """Good articles from random row groups, read over HTTP so that no shard is ever held in memory."""
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem
    groups = {"en": 60, "vi": 150}[lang]     # Vietnamese has far more short and mass-made articles to skip
    # the scan takes minutes; its result depends only on what is in the key
    key = hashlib.sha256(repr((WIKI, SEED, lang, groups, per_group, STOP[lang], BAD_TITLE.pattern, BOT_LEAD[lang].pattern, DAMAGED.pattern,
                               inspect.getsource(prose), inspect.getsource(wiki_articles))).encode()).hexdigest()[:12]
    cache = CACHE / f"wiki-{lang}-{key}.json"
    if cache.exists():
        found, stats = json.loads(cache.read_text(encoding="utf-8"))
        wiki_articles.stats = stats
        return found
    fs = HfFileSystem(token=False)
    base = f"datasets/wikimedia/wikipedia@{WIKI}/20231101.{lang}"
    shards = sorted(fs.ls(base, detail=False))
    rnd = random.Random(f"{SEED}-wiki-{lang}")
    stats = wiki_articles.stats = collections.Counter()
    picked = collections.defaultdict(int)
    for _ in range(groups):
        picked[rnd.choice(shards)] += 1
    found = []
    for shard in sorted(picked):
        with fs.open(shard, block_size=1 << 20) as f:
            pf = pq.ParquetFile(f)
            for g in sorted(rnd.sample(range(pf.num_row_groups), picked[shard])):
                rows = pf.read_row_group(g, columns=["id", "title", "text"]).to_pylist()
                rnd.shuffle(rows)
                n = 0
                for r in rows:
                    stats["read"] += 1
                    if BAD_TITLE.search(r["title"]) or len(r["text"]) < 5000:
                        stats["short, list or index"] += 1
                        continue
                    if BOT_LEAD[lang].search(r["text"][:300]):
                        stats["looks mass-made"] += 1
                        continue
                    ps = prose(r["text"], lang)
                    if sum(map(len, ps)) < 3000:
                        stats["too little clean prose"] += 1
                        continue
                    if n < per_group:
                        n += 1
                        found.append((r["id"], r["title"], ps))
    rnd.shuffle(found)
    cache.write_text(json.dumps([found, stats], ensure_ascii=False), encoding="utf-8")
    return found


def build_calib():
    test = set()
    for name in ("reading", "translation", "longdoc", "tools"):
        for r in read_jsonl(name + ".jsonl"):
            for s in ([r.get("passage"), r.get("document"), r.get("source"), r.get("question")] + [m["content"] for m in r.get("messages", [])]):
                test |= shingles(s or "")
    for p in (DATA / "eval/kld").glob("*.txt"):
        test |= shingles(p.read_text(encoding="utf-8"))
    parts, listing = {}, []
    for lang in LANGS:
        parts[lang], total, stats = [], 0, collections.Counter()
        for page, title, ps in wiki_articles(lang):
            if CALIB_TOKENS - total < 60:
                break
            why = human_made(lang, page)
            if not why and any(shingles(p) & test for p in ps):
                why = "overlaps a test file"
            if why:
                stats[why] += 1
                continue
            room, got = min(EXCERPT_TOKENS, CALIB_TOKENS - total), []
            for p in ps:
                n = tokens(p + "\n\n")
                if n > room:
                    if not got or CALIB_TOKENS - total < EXCERPT_TOKENS:    # cut at a sentence instead
                        for s in re.split(r"(?<=[.!?]) ", p):
                            if (m := tokens(s + " ")) > room:
                                break
                            got.append(s); room -= m
                    break
                got.append(p + "\n\n"); room -= n
            text = re.sub(r"(?<=[.!?]) ?(?=\n|$)", "", "".join(g if g.endswith("\n\n") else g + " " for g in got)).strip()
            n = tokens(text + "\n\n")
            if n < 200 and CALIB_TOKENS - total > EXCERPT_TOKENS:
                continue
            parts[lang].append((text, n)); total += n
            listing.append(f"{lang}\t{page}\t{n}\t{title}")
        else:
            raise SystemExit(f"{lang}: only {total} tokens, read more row groups")
        print(lang, total, "tokens", len(parts[lang]), "articles;", dict(wiki_articles.stats), "| dropped after:", dict(stats))
        (DATA / f"calib/{lang}.txt").write_text("\n\n".join(t for t, _ in parts[lang]) + "\n", encoding="utf-8")
    # mix: the first half (by tokens) of each language, one article of each in turn
    halves = []
    for lang in LANGS:
        n, half = 0, []
        for text, size in parts[lang]:
            if n + size / 2 > CALIB_TOKENS / 2:
                break
            half.append(text); n += size
        halves.append(half); print("mix", lang, n)
    order = sorted((i / len(h), j, t) for j, h in enumerate(halves) for i, t in enumerate(h))
    (DATA / "calib/mix.txt").write_text("\n\n".join(t for _, _, t in order) + "\n", encoding="utf-8")
    (DATA / "calib/articles.tsv").write_text("lang\tpage_id\ttokens\ttitle\n" + "\n".join(listing) + "\n", encoding="utf-8")


# ---------- checks ----------
def report():
    """Every check on the files as they are on disk. Raises on a broken rule, returns a summary."""
    out = []
    ev = {n: read_jsonl(n + ".jsonl") for n in ("reading", "translation", "tools", "longdoc")}
    for n, rows in ev.items():
        by = {l: [r for r in rows if r["lang"] == l] for l in LANGS}
        assert len({(r["id"], r["lang"]) for r in rows}) == len(rows), f"{n}: ids repeat"
        split = [{r["id"]: r["split"] for r in by[l]} for l in LANGS]
        if n == "translation":      # ids carry the direction
            split = [{i.rsplit("-", 1)[0]: s for i, s in d.items()} for d in split]
        assert split[0] == split[1], f"{n}: ids or splits differ between languages"
        for l in LANGS:
            c = collections.Counter(r["split"] for r in by[l])
            out.append(f"{n:12} {l}  dev {c['dev']:4}  test {c['test']:4}")
    # no passage in both parts
    pieces = {"dev": collections.defaultdict(set), "test": collections.defaultdict(set)}
    for n in ("reading", "translation", "longdoc"):
        for r in ev[n]:
            for t in (r.get("passage"), r.get("source"), r.get("reference"), r.get("document")):
                pieces[r["split"]][n].update((t or "").split("\n\n"))
    for s in pieces:
        for l in LANGS:
            pieces[s]["kld"].update((DATA / f"eval/kld/{l}.{s}.txt").read_text(encoding="utf-8").strip().split("\n\n"))
    both = {s: set().union(*pieces[s].values()) - {""} for s in pieces}
    assert not both["dev"] & both["test"], "a passage is in dev and in test"
    near = set().union(*map(shingles, both["dev"])) & set().union(*map(shingles, both["test"]))
    assert not near, f"{len(near)} 13-word shingles are in dev and in test"
    out.append("dev and test share 0 passages and 0 shingles of 13 words")
    # calibration against every test text
    test = {n: set() for n in ("reading", "translation", "tools", "longdoc", "kld")}
    for n, rows in ev.items():
        for r in rows:
            for t in [r.get(k) for k in ("passage", "question", "source", "reference", "document")] + r.get("choices", []) + [m["content"] for m in r.get("messages", [])]:
                test[n] |= shingles(t or "")
    for p in (DATA / "eval/kld").glob("*.txt"):
        test["kld"] |= shingles(p.read_text(encoding="utf-8"))
    for c in ("en", "vi", "mix"):
        text = (DATA / f"calib/{c}.txt").read_text(encoding="utf-8")
        have = shingles(text)
        hits = {n: len(have & t) for n, t in test.items()}
        assert not any(hits.values()), f"calib/{c}: overlap {hits}"
        out.append(f"calib/{c}.txt  {sum(tokens(p) + 1 for p in text.strip().split(chr(10) * 2))} tokens, {len(have)} shingles, shared with test files: {hits}")
    for p in sorted((DATA / "eval/kld").glob("*.txt")):
        t = p.read_text(encoding="utf-8")
        n = sum(tokens(x) + 1 for x in t.strip().split("\n\n"))
        out.append(f"eval/kld/{p.name}  {n} tokens = {n // 512} blocks of 512, {t.count(chr(10) * 2) + 1} pieces")
    for l in LANGS:
        n = [tokens(r["document"]) for r in ev["longdoc"] if r["lang"] == l]
        out.append(f"longdoc {l}: documents of {min(n)} to {max(n)} tokens")
    for r in ev["longdoc"]:
        doc = r["document"].lower()
        assert r["answers"][0].lower() in doc, f"longdoc {r['id']} {r['lang']}: answer not in the document"
    for r in ev["tools"]:
        f = {t["function"]["name"]: t["function"]["parameters"]["properties"] for t in r["tools"]}
        assert r["expected"]["name"] in f and len(f) == 4
        for k, v in r["expected"]["arguments"].items():
            assert "enum" not in f[r["expected"]["name"]][k] or v in f[r["expected"]["name"]][k]["enum"]
    for p in DATA.rglob("*"):
        if p.suffix in (".txt", ".jsonl", ".json", ".tsv", ".md"):
            t = p.read_text(encoding="utf-8")
            assert unicodedata.is_normalized("NFC", t) and "\ufffd" not in t, f"{p}: not NFC, or damaged characters"
    out.append("all files are valid UTF-8 and NFC")
    return "\n".join(out)


def write_hashes():
    """Refresh the last section of SOURCES.md."""
    lines = ["| downloaded file | SHA-256 |", "|---|---|"] + [f"| {n} | `{h}` |" for n, (_, h) in PINS.items()]
    lines += ["", "| built or hand-written file | SHA-256 |", "|---|---|"]
    for p in sorted(DATA.rglob("*")):
        if p.is_file() and p.name != "SOURCES.md":
            lines.append(f"| {p.relative_to(DATA)} | `{sha256(p)}` |")
    path = DATA / "SOURCES.md"
    head = path.read_text(encoding="utf-8").split("## SHA-256")[0]
    path.write_text(head + "## SHA-256\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for d in ("calib", "eval/kld"):
        (DATA / d).mkdir(parents=True, exist_ok=True)
    if what in ("eval", "all"):
        build_reading_translation(); build_kld(); build_tools(); build_longdoc()
    if what in ("calib", "all"):
        build_calib()
    if what in ("check", "all"):
        print(report())
        write_hashes()
