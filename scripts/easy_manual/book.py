"""표지 · 차례 · 본문을 한 PDF 로 묶는다."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib.colors import white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

from easy_manual import text_draw, text_print, text_start
from easy_manual.page import CHAPTERS, Page, PicturePage
from easy_manual.sheet import BAND, BOTTOM, HEIGHT, INK, INNER, LINE, MARGIN, MUTED, NAVY, SOFT, WIDTH, Sheet
from easy_manual.stage import MARKS_FILE
from kendo_tournament.infrastructure.exporters.pdf_exporter import BOLD, REGULAR, register_pdf_fonts

BOOK_TITLE = "아주 쉬운 사용설명서"
PROGRAM = "검도 대진표 프로그램"
PAGES: tuple[Page, ...] = text_start.PAGES + text_draw.PAGES + text_print.PAGES
CONTENTS_PAGES = 2
FIRST_PAGE = 2 + CONTENTS_PAGES
ROW = 7.0 * mm


def write_book(pictures: Path, target: Path) -> int:
    """설명서를 target 에 쓰고 쪽수를 돌려준다. 글과 그림의 번호가 어긋나거나 글이 넘치면 ValueError."""
    register_pdf_fonts()
    _check_numbers(pictures)
    _check_letters()
    canvas = Canvas(str(target), pagesize=A4)
    canvas.setTitle(f"{PROGRAM} {BOOK_TITLE}")
    _cover(canvas, pictures)
    canvas.showPage()
    _contents(canvas)
    chapter = None
    for number, page in enumerate(PAGES, start=FIRST_PAGE):
        canvas.bookmarkPage(f"p{number}")
        if page.chapter != chapter:
            chapter = page.chapter
            canvas.addOutlineEntry(CHAPTERS[chapter], f"p{number}", level=0)
        canvas.addOutlineEntry(page.title, f"p{number}", level=1)
        Sheet(canvas, pictures, number).draw(page)
        canvas.showPage()
    canvas.save()
    return FIRST_PAGE - 1 + len(PAGES)


def _check_numbers(pictures: Path) -> None:
    marks = json.loads((pictures / MARKS_FILE).read_text(encoding="utf-8"))
    wrong = [p.title for p in PAGES if isinstance(p, PicturePage) and marks[p.picture] != len(p.steps)]
    if wrong:
        raise ValueError(f"그림의 번호 수와 설명 줄 수가 다릅니다: {wrong}")


def _check_letters() -> None:
    """글꼴에 없는 글자는 네모로 찍힌다. 찍기 전에 잡는다."""
    known = pdfmetrics.getFont(REGULAR).face.charToGlyph
    missing = {letter for page in PAGES for letter in repr(page) if ord(letter) not in known}
    if missing:
        raise ValueError(f"글꼴에 없는 글자가 있습니다: {sorted(missing)}")


def _cover(canvas: Canvas, pictures: Path) -> None:
    canvas.setFillColor(NAVY)
    canvas.rect(0, HEIGHT - 112 * mm, WIDTH, 112 * mm, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont(BOLD, 22)
    canvas.drawCentredString(WIDTH / 2, HEIGHT - 42 * mm, PROGRAM)
    canvas.setFont(BOLD, 42)
    canvas.drawCentredString(WIDTH / 2, HEIGHT - 66 * mm, BOOK_TITLE)
    canvas.setFont(REGULAR, 16)
    canvas.drawCentredString(WIDTH / 2, HEIGHT - 84 * mm, "그림의 빨간 번호만 차례대로 누르세요")
    width = 150 * mm
    picture = ImageReader(str(pictures / "bracket.png"))
    wide, high = picture.getSize()
    height = width * high / wide
    top = HEIGHT - 128 * mm
    canvas.drawImage(picture, (WIDTH - width) / 2, top - height, width, height)
    canvas.setStrokeColor(LINE)
    canvas.rect((WIDTH - width) / 2, top - height, width, height, stroke=1, fill=0)
    canvas.setFillColor(INK)
    canvas.setFont(REGULAR, 14)
    canvas.drawCentredString(WIDTH / 2, 48 * mm, "컴퓨터가 처음이어도 괜찮습니다.")
    canvas.drawCentredString(WIDTH / 2, 39 * mm, "천천히, 한 쪽에 한 가지씩만 하시면 됩니다.")
    canvas.setFillColor(MUTED)
    canvas.setFont(REGULAR, 11)
    canvas.drawCentredString(WIDTH / 2, 20 * mm, "이 책에 나오는 선수 이름과 신청서는 모두 지어낸 것입니다.")


def _contents(canvas: Canvas) -> None:
    pages_used = 1
    y = _contents_head(canvas)
    chapter = None
    for number, page in enumerate(PAGES, start=FIRST_PAGE):
        new_chapter = page.chapter != chapter
        if y - ROW * (3 if new_chapter else 1) < BOTTOM:
            canvas.showPage()
            pages_used += 1
            y = _contents_head(canvas)
        if new_chapter:
            chapter = page.chapter
            y -= 3 * mm
            canvas.setFillColor(SOFT)
            canvas.roundRect(MARGIN, y - ROW, INNER, ROW, 1.5 * mm, stroke=0, fill=1)
            canvas.setFillColor(NAVY)
            canvas.setFont(BOLD, 14)
            canvas.drawString(MARGIN + 3 * mm, y - ROW + 2.3 * mm, CHAPTERS[chapter])
            y -= ROW
        y -= ROW
        canvas.setFillColor(INK)
        canvas.setFont(REGULAR, 13)
        canvas.drawString(MARGIN + 8 * mm, y + 2 * mm, page.title)
        canvas.setFont(BOLD, 13)
        canvas.drawRightString(WIDTH - MARGIN - 3 * mm, y + 2 * mm, str(number))
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.4)
        canvas.line(MARGIN + 8 * mm, y, WIDTH - MARGIN, y)
        canvas.linkRect("", f"p{number}", (MARGIN, y, WIDTH - MARGIN, y + ROW), relative=0)
    canvas.showPage()
    if pages_used != CONTENTS_PAGES:
        raise ValueError(f"차례가 {pages_used}쪽입니다. CONTENTS_PAGES 를 맞추세요")


def _contents_head(canvas: Canvas) -> float:
    canvas.setFillColor(NAVY)
    canvas.rect(0, HEIGHT - BAND, WIDTH, BAND, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont(BOLD, 16)
    canvas.drawString(MARGIN, HEIGHT - BAND + 4 * mm, "차례")
    canvas.setFont(REGULAR, 11)
    canvas.drawRightString(WIDTH - MARGIN, HEIGHT - BAND + 4.6 * mm, "컴퓨터로 보실 때는 제목을 누르면 그 쪽으로 갑니다")
    return HEIGHT - BAND - 2 * mm
