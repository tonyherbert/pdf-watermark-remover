"""Command-line interface for the watermark remover."""
import sys
import argparse
from pathlib import Path

from .api import remove_watermarks, render_page_comparison as _render


def preview_page(pdf_path: Path, page_num: int, out_png: Path) -> None:
    try:
        import fitz
    except ImportError:
        print("Preview requires PyMuPDF: pip install pymupdf")
        return
    doc = fitz.open(str(pdf_path))
    if page_num < 1 or page_num > doc.page_count:
        print(f"Page {page_num} out of range (1–{doc.page_count})")
        return
    page = doc[page_num - 1]
    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
    pix.save(str(out_png))
    print(f"Preview saved: {out_png}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove vector watermarks from PDF files."
    )
    parser.add_argument("input", help="Input PDF file")
    parser.add_argument("output", nargs="?",
                        help="Output PDF file (default: <input>_clean.pdf)")
    parser.add_argument("--preview", metavar="PAGE", type=int,
                        help="After processing, render PAGE to /tmp/preview_after.png")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Suppress per-page output")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        sys.exit(f"File not found: {input_path}")

    output_path = (
        Path(args.output) if args.output
        else input_path.with_stem(input_path.stem + "_clean")
    )

    print(f"Input : {input_path}")
    print(f"Output: {output_path}\n")

    count = remove_watermarks(input_path, output_path, verbose=not args.quiet)
    print(f"\nDone — {count} page(s) modified. Saved to: {output_path}")

    if args.preview:
        preview_page(output_path, args.preview, Path("/tmp/preview_after.png"))
