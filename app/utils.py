"""Pure utility functions for the GUI (no Qt imports)."""


def format_size(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    return f"{n / 1_000:.0f} KB"


def pages_to_range_str(pages: list) -> str:
    """Convert a sorted list of page numbers to a compact range string.
    Example: [1, 2, 3, 5] → '1-3, 5'
    """
    if not pages:
        return ""
    pages = sorted(pages)
    ranges = []
    start = end = pages[0]
    for p in pages[1:]:
        if p == end + 1:
            end = p
        else:
            ranges.append(f"{start}-{end}" if start != end else str(start))
            start = end = p
    ranges.append(f"{start}-{end}" if start != end else str(start))
    return ", ".join(ranges)


def parse_page_range(text: str, total_pages: int):
    """
    Parse a range string like '1-5, 10, 20-39' into a set of page numbers.
    Returns None for empty input (= all pages).
    Raises ValueError on invalid syntax or out-of-bounds pages.
    """
    text = text.strip()
    if not text:
        return None
    pages = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            a, b = int(bounds[0].strip()), int(bounds[1].strip())
            if a > b:
                raise ValueError(f"Plage invalide : {part} (début > fin)")
            pages.update(range(a, b + 1))
        else:
            pages.add(int(part))
    invalid = {p for p in pages if p < 1 or p > total_pages}
    if invalid:
        raise ValueError(f"Pages hors limites (1–{total_pages}) : {sorted(invalid)}")
    return pages
