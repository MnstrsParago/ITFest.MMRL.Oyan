"""Read a student's work into numbered parts.

A "part" is a dict: {"ref": "Cell 12", "kind": "code", "text": "..."}.
Questions later point to these refs, so the student knows what to reread.

- .ipynb: only markdown and code cells, outputs are dropped (they hold
  base64 images and make the file > 1 MB). Cells are numbered from 1.
- .py / .md / .txt / pasted text: split into blocks by blank lines,
  small blocks are merged, each block becomes "Part N".
"""
import json

SUPPORTED = ["py", "ipynb", "md", "txt"]
MIN_PART_CHARS = 400  # merge tiny paragraphs so we don't get 200 parts


class LoadError(Exception):
    """User-facing problem with the file (bad format, empty, too long)."""


def decode(data: bytes) -> str:
    """Bytes -> text. Most files are UTF-8; old Windows files may be cp1251."""
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise LoadError("Cannot read the file: unknown text encoding.")


def parts_from_notebook(raw_text: str):
    try:
        nb = json.loads(raw_text)
    except json.JSONDecodeError:
        raise LoadError("This .ipynb file is not valid JSON.")
    parts = []
    n = 0
    for cell in nb.get("cells", []):
        kind = cell.get("cell_type")
        if kind not in ("markdown", "code"):
            continue  # raw cells are skipped
        src = cell.get("source", "")
        text = "".join(src) if isinstance(src, list) else str(src)
        n += 1  # number every md/code cell, even empty, so numbers match the notebook
        if text.strip():
            parts.append({"ref": f"Cell {n}", "kind": kind, "text": text.strip()})
        # NOTE: cell["outputs"] is deliberately ignored.
    return parts


def parts_from_plain(text: str, kind: str):
    blocks = [b.strip() for b in text.replace("\r\n", "\n").split("\n\n") if b.strip()]
    merged = []
    for b in blocks:
        if merged and len(merged[-1]) < MIN_PART_CHARS:
            merged[-1] += "\n\n" + b
        else:
            merged.append(b)
    return [{"ref": f"Part {i}", "kind": kind, "text": t} for i, t in enumerate(merged, 1)]


def load_work(filename: str | None, data: bytes | None, pasted: str | None):
    """Return a list of parts from an uploaded file or pasted text."""
    if data is not None and filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext not in SUPPORTED:
            raise LoadError(f"Unsupported file type .{ext}. Use: " + ", ".join("." + s for s in SUPPORTED))
        text = decode(data)
        if ext == "ipynb":
            parts = parts_from_notebook(text)
        else:
            parts = parts_from_plain(text, "code" if ext == "py" else "text")
    elif pasted and pasted.strip():
        parts = parts_from_plain(pasted, "text")
    else:
        raise LoadError("Nothing to load: upload a file or paste text.")
    if not parts:
        raise LoadError("The work is empty.")
    return parts


def render(parts) -> str:
    """Parts -> one text for the model, with [Cell N | kind] headers."""
    return "\n\n".join(f"[{p['ref']} | {p['kind']}]\n{p['text']}" for p in parts)


def compact(parts, target_chars: int):
    """Shorter version of the work for models with small limits (used ONLY if the student agrees).

    Every part keeps its header (so "Cell 12" refs stay valid) and its beginning;
    long parts are cut to the same maximum length and marked with [...].
    Returns (text, number_of_cut_parts).
    """
    full = render(parts)
    if len(full) <= target_chars:
        return full, 0
    lo, hi = 50, max(len(p["text"]) for p in parts)
    while lo < hi:  # binary search: the biggest per-part limit that still fits
        mid = (lo + hi + 1) // 2
        size = sum(min(len(p["text"]), mid) + 30 for p in parts)
        lo, hi = (mid, hi) if size <= target_chars else (lo, mid - 1)
    cut = [{**p, "text": p["text"][:lo].rstrip() + "\n[...]"} if len(p["text"]) > lo else p for p in parts]
    return render(cut), sum(len(p["text"]) > lo for p in parts)


def check_length(text: str, max_chars: int):
    """Raise a clear error instead of letting the API fail on a huge input."""
    if len(text) > max_chars:
        raise LoadError(
            f"The work is too long for the model: {len(text):,} characters "
            f"(limit {max_chars:,}, about {max_chars // 4:,} tokens). "
            "Upload only the main part (e.g. remove appendices or data dumps)."
        )
