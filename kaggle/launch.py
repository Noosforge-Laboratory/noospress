"""Sends the job to Kaggle and brings the results back. Notebook and dataset are private.

    PY=.work/venv-kaggle/bin/python          # has the kaggle CLI; the login is the one from `kaggle auth login`
    $PY kaggle/launch.py push                # the whole of step 1: references, 16 builds, evaluation
    $PY kaggle/launch.py push --builds s860-vi,s860-en
    $PY kaggle/launch.py push --release s1024-mix   # the measured file again, to publish it
    $PY kaggle/launch.py push --smoke        # the short path test on a small Wikipedia text
    $PY kaggle/launch.py status [--smoke]
    $PY kaggle/launch.py pull [--smoke]      # then `push` again to go on with what is left
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from noospress import recipe as R  # noqa: E402

WORK = ROOT / ".work" / "kaggle"
GGUF = "0.19.0"
TYPES = ["Q4_K_S", "Q4_0", "Q4_1", "IQ4_XS", "IQ4_NL", "Q3_K_S", "IQ3_S", "IQ3_XXS", "Q2_K", "IQ2_S", "Q5_K_S", "Q5_0", "Q6_K",
         "Q8_0", "unsloth-Q4_K_M", "unsloth-Q3_K_S"]
SMOKE_PAGES = {"vi": ["Việt Nam", "Hà Nội", "Phở", "Sông Mê Kông"], "en": ["Vietnam", "Hanoi", "Pho", "Mekong"]}
SMOKE_PROMPT = "Hãy giới thiệu ngắn gọn về Hà Nội trong ba câu."


def kaggle(*args, check=True) -> str:
    r = subprocess.run([str(Path(sys.executable).parent / "kaggle"), *args], capture_output=True, text=True)
    text = (r.stdout + r.stderr).strip()
    if check and r.returncode:
        raise SystemExit(f"kaggle {args[0]} {args[1]} failed:\n{text}")
    return text


def username() -> str:
    return json.loads((Path.home() / ".kaggle" / "credentials.json").read_text())["username"]


def personal_words() -> list[str]:
    git = [subprocess.run(["git", "config", k], capture_output=True, text=True, cwd=ROOT).stdout.strip()
           for k in ("user.name", "user.email")]
    return [w for w in {Path.home().name, str(Path.home()), username(), *git} if len(w) > 3]


def check_private(folder: Path) -> None:
    """Nothing personal may be in what is uploaded."""
    words = [w.lower().encode() for w in personal_words()]
    for f in folder.rglob("*"):
        if f.is_file() and any(w in f.read_bytes().lower() for w in words):
            raise SystemExit(f"stopped: {f.relative_to(folder)} has personal data in it")


def smoke_data(dst: Path) -> None:
    calib = dst / "calib"
    calib.mkdir(parents=True)
    text = {}
    for lang, pages in SMOKE_PAGES.items():
        parts = []
        for title in pages:
            q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "format": "json",
                                        "redirects": 1, "titles": title})
            req = urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?{q}", headers={"User-Agent": "noospress"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = next(iter(json.load(r)["query"]["pages"].values()))["extract"]
            parts += [p.strip() for p in body.split("\n") if len(p.strip()) > 80]
        text[lang] = parts
        (calib / f"{lang}.txt").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    mix = [p for pair in zip(text["en"], text["vi"]) for p in pair]
    (calib / "mix.txt").write_text("\n\n".join(mix)[:60000] + "\n", encoding="utf-8")


def stage(slug: str, smoke: bool) -> Path:
    folder = WORK / slug / "dataset"
    shutil.rmtree(folder, ignore_errors=True)
    skip = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "noospress", folder / "noospress", ignore=skip)
    shutil.copytree(ROOT / "recipes", folder / "recipes", ignore=skip)
    if smoke:
        smoke_data(folder / "data")
    else:
        for part in ("calib", "eval"):
            shutil.copytree(ROOT / "data" / part, folder / "data" / part, ignore=skip)
    pulled = WORK / slug / "output" / "out"
    if (pulled / "results").exists():
        for part in ("results", "imatrix"):
            if (pulled / part).exists():
                shutil.copytree(pulled / part, folder / "prior" / part)
        shutil.rmtree(folder / "prior" / "results" / "failed", ignore_errors=True)
    check_private(folder)
    (folder / "dataset-metadata.json").write_text(json.dumps(
        {"title": slug, "id": f"{username()}/{slug}", "licenses": [{"name": "other"}]}))
    return folder


def push(a, slug: str) -> None:
    rec = R.load(a.recipe)
    keep = a.release.split(",") if a.release else []
    todo = a.builds.split(",") if a.builds else [] if keep else ["s860-mix"] if a.smoke else R.plan(rec)
    unknown = [b for b in todo if b not in R.plan(rec) and not R.split_id(rec, b)] + [b for b in keep if not R.split_id(rec, b)]
    if unknown:
        raise SystemExit(f"unknown builds: {unknown}")
    job = {"recipe": a.recipe, "data": "data", "gguf": GGUF, "builds": todo, "hours": a.hours, "speed": True,
           "evaluate": not a.smoke, "prompt": SMOKE_PROMPT if a.smoke or keep else "", "release": keep,
           "matrices": ["unsloth"] if a.smoke else [], "memory": "mix"}
    send(slug, stage(slug, a.smoke), "runner.py", job, gpu=True)


def send(slug: str, folder: Path, script: str, job: dict, gpu: bool, kernels=()) -> None:
    ref = f"{username()}/{slug}"
    if slug in kaggle("datasets", "list", "--mine", "--csv"):
        print(kaggle("datasets", "version", "-p", str(folder), "-m", "update", "--dir-mode", "zip").splitlines()[-1])
    else:
        print(kaggle("datasets", "create", "-p", str(folder), "--dir-mode", "zip").splitlines()[-1])
    for _ in range(60):
        time.sleep(10)
        state = kaggle("datasets", "status", ref, check=False)
        if "ready" in state:
            break
    else:
        raise SystemExit(f"the dataset is not ready: {state}")
    kernel = WORK / slug / "kernel"
    shutil.rmtree(kernel, ignore_errors=True)
    kernel.mkdir(parents=True)
    code = (ROOT / "kaggle" / script).read_text(encoding="utf-8")
    code, n = re.subn(r"^JOB = \{\}$", lambda _: f"JOB = {job!r}", code, flags=re.M)
    assert n == 1
    (kernel / "runner.py").write_text(code, encoding="utf-8")
    check_private(kernel)
    (kernel / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{ref}-run", "title": f"{slug}-run", "code_file": "runner.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": gpu, "enable_internet": True,
        **({"machine_shape": "NvidiaTeslaT4"} if gpu else {}), "dataset_sources": [ref], "competition_sources": [],
        "kernel_sources": [f"{username()}/{k}" for k in kernels], "model_sources": []}))
    print(kaggle("kernels", "push", "-p", str(kernel)))


def push_types(a) -> None:
    """The speed of each type on a CPU. Needs no GPU, so it costs no GPU quota."""
    slug = "noospress-types"
    folder = stage(slug, False)
    shutil.copytree(WORK / "noospress-step1" / "output" / "out" / "imatrix", folder / "prior" / "imatrix", dirs_exist_ok=True)
    send(slug, folder, "type_speed.py", {"recipe": a.recipe, "gguf": GGUF, "types": a.builds.split(",") if a.builds else TYPES, "rounds": a.rounds}, gpu=False)


def push_tool(a) -> None:
    """Runs the noospress command itself, as a user would: the built package is installed from scratch.
    The job file: {"phases": [...], "keep": [files to bring home], "models_of": [finished sessions whose kept files are used]}.
    A phase is a list of lanes that run at the same time, a lane is {"gpu": "0", "run": [[args], ...]}."""
    slug = a.slug or ("noospress-cpu" if a.cpu else "noospress-tool")
    folder = WORK / slug / "dataset"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    subprocess.run(["uv", "build", "-q", "--wheel", "-o", str(WORK / slug / "dist"), "--clear"], cwd=ROOT, check=True)
    [wheel] = (WORK / slug / "dist").glob("*.whl")
    shutil.copy(wheel, folder / (wheel.name + ".bin"))      # Kaggle unpacks archives that it knows by name
    cache = WORK / slug / "output" / "out" / "cache"
    if a.go_on and cache.exists():
        shutil.copytree(cache, folder / "cache")
    check_private(folder)
    (folder / "dataset-metadata.json").write_text(json.dumps(
        {"title": slug, "id": f"{username()}/{slug}", "licenses": [{"name": "other"}]}))
    job = json.loads(Path(a.tool).read_text())
    send(slug, folder, "tool_job.py", job, gpu=not a.cpu, kernels=job.get("models_of", []))


def pull(slug: str, smoke: bool, models=False) -> None:
    out = WORK / slug / "output"
    out.mkdir(parents=True, exist_ok=True)
    print(kaggle("kernels", "output", f"{username()}/{slug}-run", "-p", str(out), "-o",
                 *([] if models or not slug.startswith(("noospress-tool", "noospress-cpu")) else ["--file-pattern", r"^(?!.*\.gguf$).*|.*imatrix-.*\.gguf$"])).splitlines()[-1])
    if not smoke and (out / "out" / "results").exists():
        shutil.copytree(out / "out" / "results", ROOT / "results", dirs_exist_ok=True)
    summary = out / "out" / "summary.json"
    print(summary.read_text() if summary.exists() else "no summary: the session did not reach its end")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("do", choices=["push", "status", "pull"])
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--builds", default="")
    ap.add_argument("--release", default="", help="build these finished ones again and keep the files, in out/models")
    ap.add_argument("--hours", type=float, default=9.0, help="start no new build after this time (Kaggle stops at 12)")
    ap.add_argument("--recipe", default="step1")
    ap.add_argument("--rounds", type=int, default=2, help="for --types: how often each file is timed")
    ap.add_argument("--types", action="store_true", help="the CPU speed job: each type, or the items of --builds")
    ap.add_argument("--tool", help="job file with noospress commands, see push_tool; for status and pull any value")
    ap.add_argument("--cpu", action="store_true", help="for --tool: a session without a GPU, which costs no GPU quota")
    ap.add_argument("--models", action="store_true", help="for pull --tool: also bring the model files")
    ap.add_argument("--go-on", action="store_true", help="for --tool: take along what the last session measured")
    ap.add_argument("--slug", help="for --tool: another name, so that two sessions can run at the same time")
    a = ap.parse_args()
    slug = a.slug or ("noospress-cpu" if a.cpu else "noospress-tool") if a.tool else "noospress-types" if a.types else "noospress-smoke" if a.smoke else "noospress-step1"
    if a.do == "push" and a.tool:
        push_tool(a)
    elif a.do == "push" and a.types:
        push_types(a)
    elif a.do == "push":
        push(a, slug)
    elif a.do == "status":
        print(kaggle("kernels", "status", f"{username()}/{slug}-run", check=False).replace(username(), "me"))
    else:
        pull(slug, bool(a.smoke or a.types or a.tool), a.models)


if __name__ == "__main__":
    main()
