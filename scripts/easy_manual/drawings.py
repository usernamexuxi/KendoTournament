"""마우스 쓰는 법에 넣는 작은 그림. 자리는 가로 34mm · 세로 26mm 상자의 왼쪽 아래 기준이다."""

from __future__ import annotations

from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from kendo_tournament.infrastructure.exporters.pdf_exporter import BOLD

INK = HexColor("#14213d")
RED = HexColor("#e02020")
KEY = HexColor("#eef3fa")
MOUSE_WIDTH, MOUSE_HEIGHT = 14 * mm, 22 * mm


def draw(canvas: Canvas, name: str, x: float, y: float) -> None:
    {"click": _click, "double": _double, "drag": _drag, "wheel": _wheel, "ctrl": _ctrl}[name](canvas, x, y)


def _mouse(canvas: Canvas, x: float, y: float, left: bool = False, wheel: bool = False) -> None:
    middle, split = x + MOUSE_WIDTH / 2, y + MOUSE_HEIGHT * 0.58
    canvas.saveState()
    outline = canvas.beginPath()
    outline.roundRect(x, y, MOUSE_WIDTH, MOUSE_HEIGHT, 6.5 * mm)
    canvas.setFillColor(white)
    canvas.setStrokeColor(INK)
    canvas.setLineWidth(1.6)
    canvas.drawPath(outline, fill=1, stroke=0)
    canvas.saveState()
    canvas.clipPath(outline, stroke=0, fill=0)
    if left:
        canvas.setFillColor(RED)
        canvas.rect(x, split, MOUSE_WIDTH / 2, MOUSE_HEIGHT, stroke=0, fill=1)
    canvas.restoreState()
    canvas.roundRect(x, y, MOUSE_WIDTH, MOUSE_HEIGHT, 6.5 * mm, stroke=1, fill=0)
    canvas.line(x, split, x + MOUSE_WIDTH, split)
    canvas.line(middle, split, middle, y + MOUSE_HEIGHT)
    canvas.setFillColor(RED if wheel else white)
    canvas.roundRect(middle - 1.4 * mm, split + 2 * mm, 2.8 * mm, 5 * mm, 1.3 * mm, stroke=1, fill=1)
    canvas.restoreState()


def _word(canvas: Canvas, x: float, y: float, text: str) -> None:
    canvas.setFillColor(RED)
    canvas.setFont(BOLD, 11)
    canvas.drawString(x, y, text)


def _arrow(canvas: Canvas, x1: float, y1: float, x2: float, y2: float) -> None:
    canvas.setStrokeColor(RED)
    canvas.setFillColor(RED)
    canvas.setLineWidth(2)
    canvas.line(x1, y1, x2, y2)
    head = canvas.beginPath()
    size = 2 * mm
    if x1 == x2:
        way = 1 if y2 > y1 else -1
        points = ((x2, y2 + way * size), (x2 - size, y2 - way * size / 2), (x2 + size, y2 - way * size / 2))
    else:
        points = ((x2 + size, y2), (x2 - size / 2, y2 - size), (x2 - size / 2, y2 + size))
    head.moveTo(*points[0])
    head.lineTo(*points[1])
    head.lineTo(*points[2])
    head.close()
    canvas.drawPath(head, fill=1, stroke=0)


def _click(canvas: Canvas, x: float, y: float) -> None:
    _mouse(canvas, x, y, left=True)
    _word(canvas, x + 17 * mm, y + 14 * mm, "딸깍")


def _double(canvas: Canvas, x: float, y: float) -> None:
    _mouse(canvas, x, y, left=True)
    _word(canvas, x + 17 * mm, y + 16 * mm, "딸깍")
    _word(canvas, x + 17 * mm, y + 10 * mm, "딸깍")


def _drag(canvas: Canvas, x: float, y: float) -> None:
    _mouse(canvas, x, y, left=True)
    _arrow(canvas, x + 17 * mm, y + 12 * mm, x + 29 * mm, y + 12 * mm)


def _wheel(canvas: Canvas, x: float, y: float) -> None:
    _mouse(canvas, x, y, wheel=True)
    _arrow(canvas, x + 20 * mm, y + 13 * mm, x + 20 * mm, y + 18 * mm)
    _arrow(canvas, x + 20 * mm, y + 9 * mm, x + 20 * mm, y + 4 * mm)


def _ctrl(canvas: Canvas, x: float, y: float) -> None:
    canvas.setFillColor(KEY)
    canvas.setStrokeColor(INK)
    canvas.setLineWidth(1.6)
    canvas.roundRect(x - 1 * mm, y + 5 * mm, 15 * mm, 12 * mm, 2 * mm, stroke=1, fill=1)
    canvas.setFillColor(INK)
    canvas.setFont(BOLD, 12)
    canvas.drawCentredString(x + 6.5 * mm, y + 9.5 * mm, "Ctrl")
    _word(canvas, x + 15.5 * mm, y + 9.5 * mm, "+")
    canvas.saveState()
    canvas.translate(x + 20 * mm, y + 2 * mm)
    canvas.scale(0.8, 0.8)
    _mouse(canvas, 0, 0, left=True)
    canvas.restoreState()
