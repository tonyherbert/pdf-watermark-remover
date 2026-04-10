"""
Low-level PDF stream helpers and watermark detection primitives.
Not meant to be used directly — import from watermark.api instead.
"""
import re

try:
    import pikepdf
except ImportError:
    raise ImportError("Missing dependency: pip install pikepdf")


# ── Constants ─────────────────────────────────────────────────────────────────

# Watermark block ends with a fill + double-close: f\nQ\nQ\n
WATERMARK_END_MARKER = b"f\nQ\nQ\n"

# Safety guard: only treat a block as a watermark if it contains a gray RGB value
# (e.g. ".7529 .7529 .7529 rg") to avoid stripping unrelated content.
WATERMARK_COLOR_PATTERN = re.compile(rb"\.\d+ \.\d+ \.\d+ rg")

# Map key for watermarks that contain no embedded text (pure vector drawings)
NO_TEXT_KEY = "(filigrane visuel)"


# ── Stream decoding ───────────────────────────────────────────────────────────

def decode_stream(obj) -> bytes:
    """Return the decompressed bytes of a content stream or array of streams."""
    if isinstance(obj, pikepdf.Array):
        return b"".join(s.read_bytes() for s in obj)
    return obj.read_bytes()


# ── Watermark stripping ───────────────────────────────────────────────────────

def strip_watermarks(raw: bytes) -> tuple[bytes, bool]:
    """
    Remove ALL watermark blocks from a content stream.
    A block is identified by starting with 'q\\n', containing a gray RGB value,
    and ending with the WATERMARK_END_MARKER.
    Returns (cleaned_bytes, was_modified).
    """
    changed = False
    while raw.startswith(b"q\n"):
        marker_pos = raw.find(WATERMARK_END_MARKER)
        if marker_pos == -1:
            break
        if not WATERMARK_COLOR_PATTERN.search(raw[:marker_pos]):
            break
        raw = raw[marker_pos + len(WATERMARK_END_MARKER):]
        changed = True
    return raw, changed


# ── Text extraction ───────────────────────────────────────────────────────────

def _extract_texts_from_block(header: bytes, out: list) -> None:
    """
    Append non-empty, non-duplicate text strings from a single watermark
    block header into `out`. Handles three PDF text encodings:
      - Literal:  (text) Tj/TJ
      - Hex:      <hexdata> Tj/TJ
      - TJ array: [(part1)(part2)...] TJ
    """
    for t in re.findall(rb'\(([^)]*)\)\s*T[Jj]', header):
        decoded = t.decode("latin-1", errors="replace").strip()
        if decoded and decoded not in out:
            out.append(decoded)

    for hex_str in re.findall(rb'<([0-9a-fA-F]+)>\s*T[Jj]', header):
        try:
            decoded = bytes.fromhex(hex_str.decode()).decode("latin-1").strip()
            if decoded and decoded not in out:
                out.append(decoded)
        except Exception:
            pass

    for m in re.finditer(rb'\[([^\]]+)\]\s*TJ', header):
        parts = re.findall(rb'\(([^)]*)\)', m.group(1))
        if parts:
            text = b"".join(parts).decode("latin-1", errors="replace").strip()
            if text and text not in out:
                out.append(text)


def get_watermark_texts(raw: bytes) -> list[str]:
    """Extract non-empty text strings from all watermark blocks in a stream."""
    texts: list[str] = []
    while raw.startswith(b"q\n"):
        marker_pos = raw.find(WATERMARK_END_MARKER)
        if marker_pos == -1:
            break
        header = raw[:marker_pos]
        if not WATERMARK_COLOR_PATTERN.search(header):
            break
        _extract_texts_from_block(header, texts)
        raw = raw[marker_pos + len(WATERMARK_END_MARKER):]
    return texts
