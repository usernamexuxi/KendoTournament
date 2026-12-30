"""설명서 한 쪽을 그린다: 위 띠 · 큰 제목 · 화면 그림 · 번호 설명 · 색 상자.

한 가지 일이 한 쪽에 다 보여야 해서 그림을 남는 자리에 맞추고, 그림이 너무 작아지면 멈추고 알린다.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from easy_manual.drawings import draw
from easy_manual.page import CHAPTERS, GalleryPage, ListPage, Page, PicturePage
from kendo_tournament.application.help_content import emphasized_parts
from kendo_tournament.infrastructure.exporters.pdf_exporter import BOLD, REGULAR

WIDTH, HEIGHT = A4
MARGIN = 14 * mm
INNER = WIDTH - 2 * MARGIN
BAND = 13 * mm
BOTTOM = 17 * mm
GAP = 4 * mm
NAVY, INK, MUTED, LINE, RED = (HexColor(c) for c in ("#0f3d80", "#14213d", "#4a5a70", "#b9c5d6", "#e02020"))
SOFT = HexColor("#e3edfb")
MIN_PICTURE_WIDTH = 118 * mm
# 화면 1픽셀(두 배로 찍은 그림에서는 2픽셀)을 이보다 크게 늘리면 작은 창이 우스꽝스럽게 커진다.
MAX_MM_PER_PIXEL = 0.27
PICTURE_SCALE = 2
DRAWING_WIDTH = 38 * mm
DRAWING_HEIGHT = 27 * mm


@dataclass(frozen=True)
class Box:
    label: str
    edge: str
    fill: str


GOOD = Box("이러면 성공", "#1c7a3e", "#e6f5ea")
THEN = Box("그다음에", "#5b3fa0", "#f0ebfa")
CAREFUL = Box("조심하세요", "#c23b00", "#fff1dc")
TIP = Box("알아 두세요", "#1652a8", "#eef3fa")


def _style(size: float, bold: bool = False, color=INK) -> ParagraphStyle:
    return ParagraphStyle(
        f"easy{size}{bold}{color}",
        fontName=BOLD if bold else REGULAR,
        fontSize=size,
        leading=size * 1.45,
        textColor=color,
        wordWrap="CJK" if bold and size > 20 else None,
    )


TITLE, GOAL, STEP = _style(23, bold=True, color=NAVY), _style(15, color=MUTED), _style(16)
NOTE, ITEM_TITLE = _style(14), _style(16, bold=True, color=NAVY)


def rich(text: str) -> str:
    parts = []
    for piece, bold in emphasized_parts(text):
        parts.append(f'<font name="{BOLD}">{escape(piece)}</font>' if bold else escape(piece))
    return "".join(parts)


class Sheet:
    def __init__(self, canvas: Canvas, pictures: Path, number: int) -> None:
        self._canvas = canvas
        self._pictures = pictures
        self._number = number
        self._y = HEIGHT

    def draw(self, page: Page) -> None:
        self._head(page)
        if isinstance(page, PicturePage):
            self._picture_page(page)
        elif isinstance(page, ListPage):
            self._list_page(page)
        else:
            self._gallery(page)
        self._foot()

    def _head(self, page: Page) -> None:
        canvas = self._canvas
        canvas.setFillColor(NAVY)
        canvas.rect(0, HEIGHT - BAND, WIDTH, BAND, stroke=0, fill=1)
        canvas.setFillColor(white)
        canvas.setFont(BOLD, 14)
        canvas.drawString(MARGIN, HEIGHT - BAND + 4.4 * mm, CHAPTERS[page.chapter])
        for step in range(1, 7):
            x = WIDTH - MARGIN - (6 - step) * 10 * mm - 4 * mm
            current = step == page.chapter
            canvas.setStrokeColor(white)
            canvas.setLineWidth(1.2)
            canvas.setFillColor(HexColor("#ffd54a") if current else NAVY)
            canvas.circle(x, HEIGHT - BAND / 2, 3.7 * mm, stroke=1, fill=1)
            canvas.setFillColor(INK if current else white)
            canvas.setFont(BOLD, 12)
            canvas.drawCentredString(x, HEIGHT - BAND / 2 - 4.2, str(step))
        self._y = HEIGHT - BAND - 6 * mm
        self._text(page.title, TITLE, MARGIN, INNER)
        self._y -= 1.5 * mm
        self._text(rich(page.goal), GOAL, MARGIN, INNER)
        self._y -= GAP

    def _foot(self) -> None:
        canvas = self._canvas
        canvas.setFillColor(MUTED)
        canvas.setFont(BOLD, 13)
        canvas.drawCentredString(WIDTH / 2, 8 * mm, str(self._number))

    def _text(self, markup: str, style: ParagraphStyle, x: float, width: float) -> float:
        paragraph = Paragraph(markup, style)
        _, height = paragraph.wrap(width, HEIGHT)
        self._y -= height
        if self._y < BOTTOM - 2 * mm:
            raise ValueError(f"{self._number}쪽: 글이 넘칩니다")
        paragraph.drawOn(self._canvas, x, self._y)
        return height

    def _picture_page(self, page: PicturePage) -> None:
        boxes = [(GOOD, page.good), (THEN, page.then), (TIP, page.tip), (CAREFUL, page.careful)]
        needed = sum(_height(rich(step), STEP, INNER - 13 * mm) + 2.6 * mm for step in page.steps)
        needed += sum(_box_height(text) + 3 * mm for _, text in boxes if text)
        self._picture(page.picture, self._y - BOTTOM - needed - GAP - 2 * mm)
        for number, step in enumerate(page.steps, start=1):
            self._step(number, step)
        self._y -= 1 * mm
        for box, text in boxes:
            if text:
                self._note(box, text)

    def _picture(self, name: str, room: float) -> None:
        path = self._pictures / f"{name}.png"
        with Image.open(path) as opened:
            pixels_wide, pixels_high = opened.size
        width = min(INNER, pixels_wide / PICTURE_SCALE * MAX_MM_PER_PIXEL * mm)
        height = width * pixels_high / pixels_wide
        if height > room:
            height, width = room, room * pixels_wide / pixels_high
        if width < min(MIN_PICTURE_WIDTH, INNER):
            raise ValueError(f"{self._number}쪽: 그림이 너무 작습니다({name}, {width / mm:.0f}mm). 글을 줄이세요")
        self._place(path, (WIDTH - width) / 2, width, height)
        self._y -= GAP + 1 * mm

    def _place(self, path: Path, x: float, width: float, height: float) -> None:
        self._y -= height
        self._canvas.drawImage(ImageReader(str(path)), x, self._y, width, height)
        self._canvas.setStrokeColor(LINE)
        self._canvas.setLineWidth(1)
        self._canvas.rect(x, self._y, width, height, stroke=1, fill=0)

    def _step(self, number: int, text: str) -> None:
        top = self._y
        self._text(rich(text), STEP, MARGIN + 13 * mm, INNER - 13 * mm)
        self._badge(str(number), MARGIN + 4.5 * mm, top - STEP.leading / 2 - 0.5)
        self._y -= 2.6 * mm

    def _badge(self, text: str, x: float, y: float) -> None:
        canvas = self._canvas
        canvas.setFillColor(RED)
        canvas.circle(x, y, 3.7 * mm, stroke=0, fill=1)
        canvas.setFillColor(white)
        canvas.setFont(BOLD, 13)
        canvas.drawCentredString(x, y - 4.6, text)

    def _note(self, box: Box, text: str) -> None:
        canvas = self._canvas
        height = _box_height(text)
        bottom = self._y - height
        canvas.setFillColor(HexColor(box.fill))
        canvas.roundRect(MARGIN, bottom, INNER, height, 2 * mm, stroke=0, fill=1)
        canvas.setFillColor(HexColor(box.edge))
        canvas.roundRect(MARGIN, bottom, 27 * mm, height, 2 * mm, stroke=0, fill=1)
        canvas.setFillColor(white)
        canvas.setFont(BOLD, 12)
        canvas.drawCentredString(MARGIN + 13.5 * mm, bottom + height / 2 - 4, box.label)
        self._y -= 2.2 * mm
        self._text(rich(text), NOTE, MARGIN + 31 * mm, INNER - 35 * mm)
        self._y = bottom - 3 * mm

    def _list_page(self, page: ListPage) -> None:
        indent = DRAWING_WIDTH if page.drawings else 0
        for index, (title, text) in enumerate(page.items):
            top = self._y - 2.5 * mm
            self._y = top
            self._text(escape(title), ITEM_TITLE, MARGIN + 5 * mm + indent, INNER - 10 * mm - indent)
            self._text(rich(text), STEP, MARGIN + 5 * mm + indent, INNER - 10 * mm - indent)
            if page.drawings:
                self._y = min(self._y, top - DRAWING_HEIGHT)
                draw(self._canvas, page.drawings[index], MARGIN + 5 * mm, top - DRAWING_HEIGHT + 3 * mm)
            self._y -= 2.5 * mm
            self._canvas.setStrokeColor(LINE)
            self._canvas.setLineWidth(0.7)
            self._canvas.line(MARGIN, self._y, WIDTH - MARGIN, self._y)
        self._y -= GAP + 1 * mm
        for box, text in ((TIP, page.tip), (CAREFUL, page.careful)):
            if text:
                self._note(box, text)

    def _gallery(self, page: GalleryPage) -> None:
        columns, gap = 3, 6 * mm
        width = (INNER - gap * (columns - 1)) / columns
        height = width * HEIGHT / WIDTH
        top = self._y
        for index, (name, label) in enumerate(page.pictures):
            row, column = divmod(index, columns)
            x = MARGIN + column * (width + gap)
            self._y = top - row * (height + 14 * mm)
            self._place(self._pictures / f"{name}.png", x, width, height)
            self._canvas.setFillColor(NAVY)
            self._canvas.setFont(BOLD, 13)
            self._canvas.drawCentredString(x + width / 2, self._y - 6 * mm, label)


def _height(markup: str, style: ParagraphStyle, width: float) -> float:
    return Paragraph(markup, style).wrap(width, HEIGHT)[1]


def _box_height(text: str) -> float:
    return _height(rich(text), NOTE, INNER - 35 * mm) + 4.4 * mm
