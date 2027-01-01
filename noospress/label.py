"""Write who made a GGUF file into it. The files we start from say `quantized_by = Unsloth`, which is not true for ours.

    python -m noospress.label in.gguf out.gguf      # new header, the same tensors; stops when a tensor differs
"""
import sys

import gguf

REPO = "https://github.com/Noosforge-Laboratory/noospress"
OURS = {"general.quantized_by": "Noospress (Noosforge)", "general.repo_url": REPO}
TAGS = ["noospress", "text-generation"]


def relabel(src: str, dst: str, by: str | None = None) -> None:
    """`by` is who made the file. Without it, it is one of ours."""
    ours = {**OURS, "general.quantized_by": by} if by else OURS
    r = gguf.GGUFReader(src)
    arch = r.fields["general.architecture"].contents()
    w = gguf.GGUFWriter(dst, arch)
    for key, f in r.fields.items():
        if key.startswith("GGUF.") or key == "general.architecture" or key in ours or key == "general.tags":
            continue
        kind = f.types[0]
        w.add_key_value(key, f.contents(), kind, f.types[-1] if kind == gguf.GGUFValueType.ARRAY else None)
    for key, value in ours.items():
        w.add_string(key, value)
    w.add_array("general.tags", TAGS)
    for t in r.tensors:
        w.add_tensor_info(t.name, t.data.shape, t.data.dtype, t.data.nbytes, t.tensor_type)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_ti_data_to_file()
    for t in r.tensors:
        w.write_tensor_data(t.data)
    w.close()
    check(src, dst)


def check(src: str, dst: str) -> None:
    a, b = gguf.GGUFReader(src), gguf.GGUFReader(dst)
    assert [(t.name, t.tensor_type, list(t.shape)) for t in a.tensors] == [(t.name, t.tensor_type, list(t.shape)) for t in b.tensors]
    for x, y in zip(a.tensors, b.tensors):
        assert (x.data == y.data).all(), f"{x.name} changed"
    skip = {*OURS, "general.tags", "GGUF.kv_count"}
    old = {k: f.contents() for k, f in a.fields.items() if k not in skip}
    new = {k: f.contents() for k, f in b.fields.items() if k not in skip}
    assert old == new, "other metadata changed"


if __name__ == "__main__":
    relabel(*sys.argv[1:3])
