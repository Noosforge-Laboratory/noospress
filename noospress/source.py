"""Finds the model to press: a GGUF file on this computer, or one on Hugging Face (`org/repo` or `org/repo:file.gguf`)."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

from . import engine as E

UNITS = {"": 1, "b": 1, "kb": 10**3, "mb": 10**6, "gb": 10**9, "kib": 2**10, "mib": 2**20, "gib": 2**30}
FULL = ("BF16", "F16")  # the best to start from, in this order


def parse_size(text: str) -> int:
    """'2.1GB' -> 2100000000. GB is 1000 x 1000 x 1000, as on Hugging Face; GiB is the larger one."""
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*([a-zA-Z]*)\s*", text)
    if not m or m[2].lower() not in UNITS or not m[2]:
        raise E.EngineError(f"cannot read the size {text!r}: write for example 2.1GB or 900MB")
    return round(float(m[1].replace(",", ".")) * UNITS[m[2].lower()])


@dataclass
class Source:
    name: str                 # for file names, without the type
    size: int
    path: str | None = None   # when it is already here
    url: str | None = None
    sha256: str | None = None
    repo: str | None = None
    revision: str | None = None
    license: str | None = None
    parts: list[dict] | None = None   # a large file that is split on Hugging Face: url, size and sha256 of each part

    def get(self, folder) -> Path:
        if self.path:
            return Path(self.path)
        if self.parts:
            return self._join(Path(folder))
        return E.download(self.url, Path(folder) / Path(urllib.parse.unquote(self.url)).name, self.size, self.sha256)

    def _join(self, folder: Path) -> Path:
        """llama.cpp puts the parts together, and then they are deleted."""
        whole = folder / self.record()["file"]
        if whole.exists():
            return whole
        parts = [E.download(p["url"], folder / Path(urllib.parse.unquote(p["url"])).name, p["size"], p["sha256"]) for p in self.parts]
        tool, tmp = E.fetch_bins(folder.parent / "bin", False), whole.with_name(whole.name + ".part")
        tmp.unlink(missing_ok=True)
        E.run([str(tool / "llama-gguf-split"), "--merge", str(parts[0]), str(tmp)], folder / "join.log", env=E.bin_env(tool))
        if not tmp.exists() or tmp.stat().st_size < 0.99 * self.size:
            raise E.EngineError(f"the parts of {whole.name} could not be put together, see {folder / 'join.log'}")
        tmp.replace(whole)
        for p in parts:
            p.unlink()
        return whole

    def record(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if v is not None and k != "path"}
        return {**d, "file": Path(self.path or urllib.parse.unquote(self.url)).name}


PART = re.compile(r"-(\d{5})-of-(\d{5})(?=\.gguf$)")


def _whole(files: list[dict]) -> list[dict]:
    """The parts of a split file become one entry with the name of the whole. Incomplete ones are left out."""
    out, groups = [], {}
    for f in files:
        if m := PART.search(f["rfilename"]):
            groups.setdefault((PART.sub("", f["rfilename"]), int(m[2])), []).append(f)
        else:
            out.append(f)
    for (name, n), parts in groups.items():
        if len(parts) == n:
            parts = sorted(parts, key=lambda f: f["rfilename"])
            out.append({"rfilename": name, "size": sum(f["size"] for f in parts), "lfs": {"sha256": None}, "parts": parts})
    return out


def _stem(file: str) -> str:
    return re.sub(r"[-._](BF16|F16|F32)$", "", Path(file).stem, flags=re.I)


def choose(files: list[dict], wanted: str | None) -> dict:
    """One file of a repository: the one asked for, otherwise BF16, then F16. Never the vision part."""
    ggufs = _whole([f for f in files if f["rfilename"].endswith(".gguf") and f.get("lfs")])
    if wanted:
        wanted = PART.sub("", wanted)
        hit = [f for f in ggufs if f["rfilename"] == wanted]
        if not hit:
            raise E.EngineError(f"{wanted} is not there. GGUF files: {', '.join(f['rfilename'] for f in ggufs) or 'none'}")
        return hit[0]
    if not ggufs:
        raise E.EngineError("this repository has no GGUF file. Look for one that ends with -GGUF and has a BF16 or F16 file")
    for kind in FULL:
        hit = [f for f in ggufs if re.search(rf"(^|[-._/]){kind}([-._]|$)", Path(f["rfilename"]).stem, re.I)
               and "mmproj" not in f["rfilename"].lower()]
        if len(hit) == 1:
            return hit[0]
        if hit:
            raise E.EngineError(f"the {kind} file is there more than once, name one as org/repo:file.gguf: {', '.join(f['rfilename'] for f in hit)}")
    raise E.EngineError("this repository has no BF16 or F16 file. A file that is already small should not be pressed again")


def find(ref: str) -> Source:
    p = Path(ref).expanduser()
    if p.is_file():
        return Source(name=_stem(p.name), size=p.stat().st_size, path=str(p.resolve()))
    m = re.fullmatch(r"([\w.-]+/[\w.-]+)(?::(.+\.gguf))?", ref)
    if not m or ref.endswith(".gguf") and not m[2]:
        raise E.EngineError(f"{ref} is neither a file here nor a name like org/repo on Hugging Face")
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://huggingface.co/api/models/{m[1]}?blobs=true", headers=E.AGENT),
                                    timeout=60) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        why = {401: "does not exist, or it is private", 403: "asks you to accept its terms first", 404: "does not exist"}.get(e.code, f"gave error {e.code}")
        raise E.EngineError(f"{m[1]} on Hugging Face {why}") from None
    if d.get("gated"):
        raise E.EngineError(f"{m[1]} asks you to accept its terms first. Download the file yourself, then give its path")
    f = choose(d["siblings"], m[2])
    url = lambda name: f"https://huggingface.co/{m[1]}/resolve/{d['sha']}/{urllib.parse.quote(name)}"
    return Source(name=_stem(f["rfilename"]), size=f["size"], sha256=f["lfs"]["sha256"], repo=m[1], revision=d["sha"],
                  license=(d.get("cardData") or {}).get("license"),
                  url=url(f["rfilename"]), parts=[{"url": url(p["rfilename"]), "size": p["size"], "sha256": p["lfs"]["sha256"]} for p in f.get("parts", [])] or None)
