"""Shared, read-only extraction of referenced artwork. No OCR or TeX execution."""


def graphics_text(src):
    if hasattr(src, "art_text"):
        return src.art_text
    src.graphics()
    src.art_text = dict.fromkeys(src.assets, "")
    try:
        import pymupdf
    except ImportError:
        return src.art_text
    for name, path in src.assets.items():
        if path.suffix.lower() != ".pdf":
            continue
        try:
            with pymupdf.open(path) as doc:
                if len(doc) == 1:
                    src.art_text[name] = doc[0].get_text().strip()
        except (OSError, ValueError, RuntimeError):
            # Missing text is an explicit review item, never inferred from the filename.
            continue
    return src.art_text
