"""Words and their positions from a PDF's text layer, via pdfminer.six.

Positions are in PDF points with the origin at the top left of the page, so the browser can draw a box over the
rendered page. A page with no text layer (a scan or a photo saved as PDF) comes back with no words, and the
caller says so rather than guessing.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from pdfminer.high_level import extract_pages
from pdfminer.layout import LAParams, LTAnno, LTChar, LTPage, LTTextContainer, LTTextLine
from pdfminer.pdfparser import PDFSyntaxError

MAX_PAGES = 10


class PdfProblem(Exception):
    """A PDF that can't be read, with a message fit to show the person who uploaded it."""


@dataclass(frozen=True)
class Word:
    text: str
    page: int
    x0: float
    top: float
    x1: float
    bottom: float

    @property
    def mid(self) -> float:
        return (self.top + self.bottom) / 2

    @property
    def height(self) -> float:
        return self.bottom - self.top


@dataclass
class Page:
    number: int
    width: float
    height: float
    words: list[Word]


def _words_in_line(line: LTTextLine, page_no: int, page_h: float) -> list[Word]:
    out: list[Word] = []
    chars: list[LTChar] = []

    def flush() -> None:
        if chars:
            x0 = min(c.x0 for c in chars)
            x1 = max(c.x1 for c in chars)
            y0 = min(c.y0 for c in chars)
            y1 = max(c.y1 for c in chars)
            out.append(
                Word(
                    "".join(c.get_text() for c in chars),
                    page_no,
                    round(x0, 1),
                    round(page_h - y1, 1),
                    round(x1, 1),
                    round(page_h - y0, 1),
                )
            )
            chars.clear()

    for obj in line:
        if isinstance(obj, LTChar) and not obj.get_text().isspace():
            chars.append(obj)
        elif isinstance(obj, (LTAnno, LTChar)):
            flush()
    flush()
    return out


def read_pdf(data: bytes) -> list[Page]:
    if not data.startswith(b"%PDF"):
        raise PdfProblem("That file isn't a PDF.")
    pages: list[Page] = []
    try:
        for i, layout in enumerate(extract_pages(io.BytesIO(data), laparams=LAParams(char_margin=1.5, word_margin=0.15))):
            if i >= MAX_PAGES:
                break
            assert isinstance(layout, LTPage)
            words: list[Word] = []
            for el in layout:
                if isinstance(el, LTTextContainer):
                    for line in el:
                        if isinstance(line, LTTextLine):
                            words.extend(_words_in_line(line, i + 1, layout.height))
            pages.append(Page(i + 1, round(layout.width, 1), round(layout.height, 1), words))
    except (PDFSyntaxError, ValueError, KeyError, TypeError) as e:
        raise PdfProblem("That PDF couldn't be read. It may be damaged or password-protected.") from e
    if not pages:
        raise PdfProblem("That PDF has no pages.")
    return pages


def has_text(pages: list[Page]) -> bool:
    return sum(len(p.words) for p in pages) >= 8


def lines(page: Page, tolerance: float = 3.0) -> list[list[Word]]:
    """Words grouped into visual lines (shared vertical middle), each sorted left to right, lines top to bottom."""
    rows: list[list[Word]] = []
    for w in sorted(page.words, key=lambda w: (w.mid, w.x0)):
        if rows and abs(rows[-1][0].mid - w.mid) <= tolerance:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w.x0) for r in rows]


def full_text(pages: list[Page]) -> str:
    return "\n".join(" ".join(w.text for w in row) for p in pages for row in lines(p))
