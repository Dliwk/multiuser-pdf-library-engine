import fitz


def extract_pages(path: str) -> list[list[str]]:
    """Return a list of pages, each page being a list of paragraph strings."""
    doc = fitz.open(path)
    pages = []
    for page in doc:
        text = page.get_text()
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        pages.append(paragraphs)
    doc.close()
    return pages
