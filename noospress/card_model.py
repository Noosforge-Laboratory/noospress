"""Writes the Hugging Face page and files.json of a model from its measured results. Only files that met the rule are on it.

    python -m noospress.card_model qwen4b --repo noosforge/Qwen3.5-4B-Noospress-GGUF --out .work/hf-4b
"""
import argparse
import json
from pathlib import Path

from . import evaluate as E
from . import recipe as R
from . import report_model as M

GITHUB = "https://github.com/Noosforge-Laboratory/noospress/blob/main/"
HEAD = """---
license: {license}
base_model: {base}
base_model_relation: quantized
library_name: gguf
pipeline_tag: text-generation
language:
- en
- vi
tags:
- gguf
- llama.cpp
- ollama
- noospress
- quantized
---
"""


def rows(cfg, root):
    """(build, entry, scores, speed, check, published) for every file, largest first."""
    folder = Path(root) / cfg["results"]
    judged = json.loads((folder / "summary.json").read_text())
    speed = {f["file"]: f for f in json.loads((folder / "speed.json").read_text())["files"]}
    out = []
    for b, f in cfg["files"].items():
        check = json.loads((folder / "checks" / f"{b}.json").read_text())
        mean = {x: sum(t["small"] for t in check["langs"][x]["tasks"].values()) / 4 for x in ("vi", "en")}
        size = json.loads((folder / "raw" / f"{b}.meta.json").read_text())["model_bytes"]
        out.append((b, f, mean, speed[f["file"]], check, b in judged and judged[b]["publish"], size))
    return judged, sorted(out, key=lambda r: -r[-1])


def page(cfg, repo, root=R.ROOT) -> tuple[str, list[str]]:
    judged, table = rows(cfg, root)
    ours = [r for r in table if r[5]]
    if not ours:
        raise SystemExit("no file met the rule, so there is no page")
    first = ours[0][1]["file"]
    speed = json.loads((Path(root) / cfg["results"] / "speed.json").read_text())
    line = lambda name, size, s, m, v: f"| {name} | {size / 1e6:.0f} MB | {s['peak_rss_mb']:.0f} MB | {s['gen_tps']:.1f} | {m['vi']:.1f} | {m['en']:.1f} | {v} |"
    original = next(iter(table))[4]["langs"]
    top = {x: sum(t["original"] for t in original[x]["tasks"].values()) / 4 for x in ("vi", "en")}
    stand_in = f"{cfg['answers'].removesuffix('.gguf')}, in place of the original, which was too large to answer all questions" if cfg.get("answers") else "Original, BF16"
    out = [HEAD.format(license="apache-2.0", base=f"Qwen/{cfg['model']}"), f"# {cfg['model']}, Noospress GGUF", "",
           f"Smaller files of [{cfg['model']}](https://huggingface.co/Qwen/{cfg['model']}) for computers without a graphics card, with their measured loss in English and "
           "Vietnamese. Text only, without the vision part. Made with the open command [`noospress press`](https://github.com/Noosforge-Laboratory/noospress), nothing adjusted by hand.",
           "", "## Which file", "",
           "| File | Size | Peak memory on a CPU | Writing on a CPU, tokens/s | Four tasks, Vietnamese | Four tasks, English | Our check says |", "|---|---|---|---|---|---|---|"]
    out += [line(f"`{f['file']}`", size, s, m, f"**{c['verdict']}**") for _, f, m, s, c, _, size in ours]
    out += [line(f"*Unsloth `{b.removeprefix('unsloth-')}`, for comparison*", size, s, m, c["verdict"]) for b, f, m, s, c, _, size in table if b.startswith("unsloth")]
    out += [f"| *{stand_in}* | | | | {top['vi']:.1f} | {top['en']:.1f} | |", "",
            "*Four tasks* is the mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. *Our check* is the verdict of "
            f"`noospress check`, by [limits fixed beforehand]({GITHUB}CONTRACT-3-check.md). Speed and memory: {speed['cpu']}, {speed['threads']} threads, a short text; "
            "a longer context needs more memory.", "",
            "```bash", f"ollama run hf.co/{repo}:{first}", "```", "", "```bash", f"llama-server -hf {repo} --hf-file {first}", "```", "", "## What to know before you use it", ""]
    for b, f, *_ in ours:
        loss = judged[b]["loss"]
        out.append(f"- **{f['target_mb']} MB**, against the usual 4-bit (Q4_K_M): " + ", ".join(
            f"{n} {loss[x]['change']:+.2f} points [{loss[x]['ci'][0]:+.2f}, {loss[x]['ci'][1]:+.2f}]" for x, n in (("vi", "Vietnamese"), ("en", "English"))) + ".")
    held = [f"{cfg['files'][b]['target_mb']} MB ({'; '.join(d['why'])})" for b, d in judged.items() if not d["publish"]]
    if held:
        out.append("- **Not published, because it did not meet our rule:** " + ", ".join(held) + ".")
    out += [f"- {n}" for n in cfg.get("notes", [])]
    out += ["- In brackets: 95% interval. Only English and Vietnamese were measured; other languages may have lost more.",
            f"- Compared with [Unsloth's files](https://huggingface.co/unsloth/{cfg['model']}-GGUF) of {cfg.get('unsloth_date', '2 March 2026')}.",
            "- It is a small model: it can state wrong facts with confidence.", "",
            f"All results and the rule fixed before the first one: [the report]({GITHUB}{cfg['results']}/REPORT.md).", "",
            "## Tiếng Việt", "", f"Các file nhỏ hơn của {cfg['model']} cho máy không có card đồ họa, kèm điểm đo được bằng tiếng Việt và tiếng Anh. Chỉ dùng cho văn bản.", ""]
    words = {"good": "dùng tốt", "careful": "cần cẩn thận"}
    vn = lambda v, n=1: f"{v:.{n}f}".replace(".", ",")
    for b, f, m, s, c, _, size in ours:
        out.append(f"- **{f['target_mb']} MB:** {vn(m['vi'])} điểm tiếng Việt, {vn(m['en'])} điểm tiếng Anh, viết {vn(s['gen_tps'])} token mỗi giây, RAM tối đa {s['peak_rss_mb']:.0f} MB. "
                   f"Kết luận của phép kiểm tra: {words[c['verdict']]}.")
    q = next(r for r in table if r[0] == cfg["usual"])
    out += [f"- Bản 4-bit thông dụng để so sánh: {q[6] / 1e6:.0f} MB, {vn(q[2]['vi'])} và {vn(q[2]['en'])} điểm, {vn(q[3]['gen_tps'])} token mỗi giây, RAM tối đa {q[3]['peak_rss_mb']:.0f} MB.",
            "- Đây là model nhỏ, có thể nói sai mà vẫn rất tự tin.", "", f"Kết quả đầy đủ và cách tự nén: [Noospress trên GitHub]({GITHUB}README.vi.md)."]
    return "\n".join(out) + "\n", [f["file"] for _, f, *_ in ours]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--repo", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    cfg, out = M.config(a.name), Path(a.out)
    text, files = page(cfg, a.repo)
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text(text)
    cards = {json.loads(c.read_text())["file"]: json.loads(c.read_text()) for c in (R.ROOT / cfg["results"] / "cards").glob("*.json")}
    E.write_json(out / "files.json", [{k: cards[f][k] for k in ("file", "bytes", "sha256", "weights_sha256", "type", "llama_cpp", "noospress", "source")} for f in files])
    print("\n".join(files))


if __name__ == "__main__":
    main()
