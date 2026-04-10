"""
Public API for watermark detection and removal.
"""
import os
import tempfile
from pathlib import Path

import pikepdf

from .core import (
    NO_TEXT_KEY,
    decode_stream,
    strip_watermarks,
    get_watermark_texts,
)


def detect_all_watermarks(input_path: Path, password: str = "") -> dict:
    """
    Detect all unique watermarks in the PDF.

    Returns {watermark_text: [pages]} sorted by page number.
    Watermarks with no embedded text are grouped under NO_TEXT_KEY.
    Raises pikepdf.PasswordError if the PDF requires a password.
    """
    watermark_map: dict[str, list[int]] = {}
    with pikepdf.open(input_path, password=password) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            if "/Contents" not in page.obj:
                continue
            raw = decode_stream(page.obj["/Contents"])
            _, changed = strip_watermarks(raw)
            if not changed:
                continue
            texts = get_watermark_texts(raw)
            for key in (texts or [NO_TEXT_KEY]):
                watermark_map.setdefault(key, [])
                if page_num not in watermark_map[key]:
                    watermark_map[key].append(page_num)

    return {k: sorted(v) for k, v in watermark_map.items()}


def remove_watermarks(
    input_path: Path,
    output_path: Path,
    texts_to_remove=None,
    pages_filter=None,
    password: str = "",
    verbose: bool = True,
    progress_callback=None,
) -> int:
    """
    Remove watermarks from a PDF and save the result.

    Args:
        texts_to_remove: set of watermark text keys to remove, or None for all.
        pages_filter:    set of 1-based page numbers to process, or None for all.
        password:        PDF password if the file is protected.
        progress_callback: optional callable(current_page, total_pages).

    Returns the number of pages modified.
    """
    modified = 0
    with pikepdf.open(input_path, password=password) as pdf:
        total = len(pdf.pages)
        for page_num, page in enumerate(pdf.pages, start=1):
            if progress_callback:
                progress_callback(page_num, total)
            if pages_filter is not None and page_num not in pages_filter:
                continue
            if "/Contents" not in page.obj:
                continue

            raw = decode_stream(page.obj["/Contents"])
            cleaned, changed = strip_watermarks(raw)
            if not changed:
                if verbose:
                    print(f"  Page {page_num:>3}: no watermark")
                continue

            if texts_to_remove is not None:
                keys = get_watermark_texts(raw) or [NO_TEXT_KEY]
                if not any(k in texts_to_remove for k in keys):
                    if verbose:
                        print(f"  Page {page_num:>3}: skipped (not selected)")
                    continue

            page.obj["/Contents"] = pikepdf.Stream(pdf, cleaned)
            modified += 1
            if verbose:
                print(f"  Page {page_num:>3}: removed ({len(raw) - len(cleaned):,} bytes)")

        pdf.save(output_path)
    return modified


def render_page_comparison(
    input_path: Path,
    page_num: int,
    width: int = 320,
    password: str = "",
) -> tuple[bytes, bytes]:
    """
    Render page_num before and after watermark removal.
    Returns (before_png_bytes, after_png_bytes).
    Requires PyMuPDF (pip install pymupdf).
    """
    try:
        import fitz
    except ImportError:
        raise RuntimeError("L'aperçu nécessite PyMuPDF : pip install pymupdf")

    # Before
    doc = fitz.open(str(input_path))
    page = doc[page_num - 1]
    zoom = width / page.rect.width
    before_bytes = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).tobytes("png")
    doc.close()

    # After: extract and clean just that one page, save to temp file
    tmp_path = None
    try:
        with pikepdf.open(input_path, password=password) as src:
            single = pikepdf.Pdf.new()
            single.pages.append(src.pages[page_num - 1])
            p = single.pages[0]
            if "/Contents" in p.obj:
                raw = decode_stream(p.obj["/Contents"])
                cleaned, _ = strip_watermarks(raw)
                p.obj["/Contents"] = pikepdf.Stream(single, cleaned)
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
                tmp_path = f.name
            single.save(tmp_path)

        doc = fitz.open(tmp_path)
        page = doc[0]
        zoom = width / page.rect.width
        after_bytes = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).tobytes("png")
        doc.close()
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return before_bytes, after_bytes


def dump_watermark_block(input_path: Path, page_num: int = 1) -> None:
    """Debug: print the raw watermark block of a page to inspect its encoding."""
    from .core import WATERMARK_END_MARKER
    with pikepdf.open(input_path) as pdf:
        page = pdf.pages[page_num - 1]
        if "/Contents" not in page.obj:
            print("No /Contents on this page.")
            return
        raw = decode_stream(page.obj["/Contents"])
        _, changed = strip_watermarks(raw)
        if not changed:
            print("No watermark detected on this page.")
            return
        marker_pos = raw.find(WATERMARK_END_MARKER)
        block = raw[:marker_pos + len(WATERMARK_END_MARKER)]
        print(f"=== Watermark block ({len(block)} bytes) ===")
        print(block.decode("latin-1", errors="replace"))
        print("=== Extracted texts ===")
        print(get_watermark_texts(raw))
