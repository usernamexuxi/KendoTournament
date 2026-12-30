"""실제 프로그램 화면을 찍고, 누를 곳에 빨간 네모·번호·손가락을 그려 넣는다.

위젯 자리를 프로그램에 물어서 표시하므로 화면 모양이 바뀌어도 다시 돌리면 표시가 따라간다.
제목 줄(창 맨 위 띠)은 위젯 그림에 들어가지 않아 비슷하게 그려 넣는다.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QDialog, QSplitter, QTreeView, QWidget

SCALE = 2
TITLE_BAR = 34
RED = QColor("#e02020")
DIM = QColor(20, 33, 61, 110)
BADGE = 15
BADGE_OUT = 5
SHORTCUTS_WIDTH = 160
# 작은 창은 이만큼 둘레를 남기고 잘라야 종이에서 글자가 읽힌다.
CLOSE_UP = QSize(640, 330)
CLOSE_UP_MARGIN = 60
MARKS_FILE = "marks.json"
MODAL_WAIT_MS = 500
SETTLE_ROUNDS = 6
POINTER = ((0, 0), (0, 25), (6, 19.5), (10, 29), (14.5, 27), (10.5, 18), (18.5, 18))


@dataclass(frozen=True)
class Mark:
    """number 는 설명 글의 번호. rect 가 없으면 위젯 전체를 두른다. click 이면 화살표를 그린다."""

    number: int
    widget: QWidget
    rect: QRect | None = None
    click: bool = False
    badge: str = "left top"


def button(parent: QWidget, text: str) -> QAbstractButton:
    """보이는 단추 가운데 글자가 text 로 시작하는 첫 단추."""
    for found in parent.findChildren(QAbstractButton):
        if found.isVisible() and found.text().replace("&", "").startswith(text):
            return found
    raise LookupError(f"화면에 「{text}」 단추가 없습니다")


class Stage:
    def __init__(self, window: QWidget, out: Path) -> None:
        self.window = window
        self.out = out
        self._failure: Exception | None = None
        self._marks: dict[str, int] = {}

    def save_mark_counts(self) -> None:
        """그림마다 번호가 몇 개인지 남긴다. 설명 글의 번호 수와 다르면 PDF 를 만들 때 걸린다."""
        (self.out / MARKS_FILE).write_text(json.dumps(self._marks), encoding="utf-8")

    def settle(self) -> None:
        for _ in range(SETTLE_ROUNDS):
            QApplication.processEvents()

    def shoot(self, name: str, *marks: Mark, crop: QRect | None = None) -> None:
        """본 창을 찍는다. crop 은 본 창 좌표의 자를 자리(제목 줄은 뺀다)."""
        self._marks[name] = len(marks)
        self.window._show_status()
        self.settle()
        picture = _framed(self.window)
        painter = _painter(picture)
        _draw_marks(painter, self.window, QPoint(0, TITLE_BAR), marks)
        painter.end()
        if crop is not None:
            area = crop.translated(0, TITLE_BAR)
            picture = picture.copy(QRect(area.topLeft() * SCALE, area.size() * SCALE))
        self._save(picture, name)

    def shoot_dialog(self, name: str, dialog: QWidget, *marks: Mark, alone: bool = False) -> None:
        """작은 창을 어두워진 본 창 위에 얹어 찍는다. alone 이면 작은 창만."""
        self._marks[name] = len(marks)
        self.window._show_status()
        self.settle()
        front = _framed(dialog)
        if alone:
            painter = _painter(front)
            _draw_marks(painter, dialog, QPoint(0, TITLE_BAR), marks)
            painter.end()
            self._save(front, name)
            return
        back = _framed(self.window)
        painter = _painter(back)
        size = back.size() / SCALE
        painter.fillRect(QRect(QPoint(0, 0), size), DIM)
        corner = QPoint((size.width() - front.width() // SCALE) // 2, (size.height() - front.height() // SCALE) // 2)
        painter.drawImage(QRect(corner, front.size() / SCALE), front)
        painter.setPen(QPen(QColor("#5b6b82"), 1))
        painter.drawRect(QRect(corner, front.size() / SCALE))
        _draw_marks(painter, dialog, corner + QPoint(0, TITLE_BAR), marks)
        painter.end()
        near = QRect(corner, front.size() / SCALE).adjusted(-CLOSE_UP_MARGIN, -CLOSE_UP_MARGIN, CLOSE_UP_MARGIN, CLOSE_UP_MARGIN)
        view = QRect(QPoint(0, 0), near.size().expandedTo(CLOSE_UP))
        view.moveCenter(near.center())
        view = view.intersected(QRect(QPoint(0, 0), size))
        self._save(back.copy(QRect(view.topLeft() * SCALE, view.size() * SCALE)), name)

    def during(self, opens_dialog: Callable[[], None], work: Callable[[QDialog], None]) -> None:
        """작은 창이 열려 있는 동안 work 를 한다. 끝나면 (아직 열려 있으면) 닫는다."""

        def visit() -> None:
            dialog = QApplication.activeModalWidget()
            try:
                if dialog is None:
                    raise LookupError("작은 창이 열리지 않았습니다")
                work(dialog)
            except Exception as error:  # noqa: BLE001 - Qt 슬롯 안의 예외는 사라지고 창이 열린 채 멈춘다. 들고 나가 다시 던진다.
                self._failure = error
            finally:
                if dialog is not None and dialog.isVisible():
                    dialog.close()

        QTimer.singleShot(MODAL_WAIT_MS, visit)
        opens_dialog()
        self.settle()
        if self._failure is not None:
            raise self._failure

    def _save(self, picture: QImage, name: str) -> None:
        path = self.out / f"{name}.png"
        if not picture.save(str(path)):
            raise OSError(f"그림을 저장하지 못했습니다: {path}")
        print("  찍음:", name)


def shrink_file_window(dialog: QWidget, size: tuple[int, int]) -> None:
    """창을 줄이되 파일 이름은 다 보이게 왼쪽 바로 가기 칸을 좁힌다."""
    dialog.resize(*size)
    dialog.findChild(QSplitter, "splitter").setSizes([SHORTCUTS_WIDTH, size[0] - SHORTCUTS_WIDTH])


def hide_user_folder(dialog: QWidget, shown_folder: str) -> None:
    """파일 고르는 창에 이 PC 의 사용자 이름·임시 폴더가 찍히지 않게 보이는 글만 바꾼다."""
    place = dialog.findChild(QComboBox, "lookInCombo")
    place.blockSignals(True)
    place.clear()
    place.addItem(shown_folder)
    side = dialog.findChild(QWidget, "sidebar")
    model = side.model()
    model.setData(model.index(model.rowCount() - 1, 0), "사용자", Qt.ItemDataRole.DisplayRole)


def file_rows(dialog: QWidget, first: int, last: int) -> QRect:
    """파일 목록에서 first~last 번째 줄이 차지하는 자리(목록 viewport 좌표)."""
    tree = dialog.findChild(QTreeView, "treeView")
    root = tree.rootIndex()
    top = tree.visualRect(tree.model().index(first, 0, root))
    bottom = tree.visualRect(tree.model().index(last, 0, root))
    return top.united(bottom)


def _render(widget: QWidget) -> QImage:
    picture = QImage(widget.size() * SCALE, QImage.Format.Format_RGB32)
    picture.setDevicePixelRatio(SCALE)
    picture.fill(Qt.GlobalColor.white)
    widget.render(picture)
    return picture


def _painter(picture: QImage) -> QPainter:
    """picture 는 배율을 1 로 돌려놓은 그림. 화면 좌표로 그리게 SCALE 배 늘려 준다."""
    painter = QPainter(picture)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    painter.scale(SCALE, SCALE)
    return painter


def _framed(widget: QWidget) -> QImage:
    inside = _render(widget)
    inside.setDevicePixelRatio(1)
    picture = QImage(inside.width(), inside.height() + TITLE_BAR * SCALE, QImage.Format.Format_RGB32)
    picture.fill(QColor("#e8edf5"))
    painter = _painter(picture)
    width = widget.width()
    painter.drawImage(QRect(0, TITLE_BAR, width, widget.height()), inside)
    painter.setPen(QColor("#14213d"))
    painter.setFont(QFont("맑은 고딕", 10))
    painter.drawText(QRect(14, 0, width - 160, TITLE_BAR), Qt.AlignmentFlag.AlignVCenter, widget.windowTitle())
    painter.setPen(QPen(QColor("#14213d"), 1.3))
    middle = TITLE_BAR / 2
    x = width - 22
    painter.drawLine(QPointF(x - 5, middle - 5), QPointF(x + 5, middle + 5))
    painter.drawLine(QPointF(x - 5, middle + 5), QPointF(x + 5, middle - 5))
    painter.drawRect(QRectF(x - 51, middle - 5, 10, 10))
    painter.drawLine(QPointF(x - 97, middle), QPointF(x - 87, middle))
    painter.end()
    return picture


def _draw_marks(painter: QPainter, top: QWidget, origin: QPoint, marks: tuple[Mark, ...]) -> None:
    boxes = []
    limits = QRectF(0, 0, painter.device().width() / SCALE, painter.device().height() / SCALE)
    for mark in marks:
        boxes.append(
            (
                mark,
                QRectF(_seen_part(mark, top).translated(origin))
                .adjusted(-4, -4, 4, 4)
                .intersected(limits.adjusted(3, 3, -3, -3)),
            )
        )
    for _, box in boxes:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(RED, 3.5))
        painter.drawRoundedRect(box, 8, 8)
    for mark, box in boxes:
        if mark.click:
            _draw_pointer(
                painter, QPointF(box.right() - min(box.width() * 0.25, 40), min(box.bottom() - 14, limits.height() - 36))
            )
    for mark, box in boxes:
        side, edge = mark.badge.split()
        x = box.left() - BADGE_OUT if side == "left" else box.right() + BADGE_OUT
        y = box.top() - BADGE_OUT if edge == "top" else box.bottom() + BADGE_OUT
        inset = BADGE + 2
        center = QPointF(min(max(x, inset), limits.width() - inset), min(max(y, inset), limits.height() - inset))
        painter.setBrush(RED)
        painter.setPen(QPen(Qt.GlobalColor.white, 2.5))
        painter.drawEllipse(center, BADGE, BADGE)
        painter.setFont(QFont("맑은 고딕", 13, QFont.Weight.Bold))
        circle = QRectF(center.x() - BADGE, center.y() - BADGE, BADGE * 2, BADGE * 2)
        painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, str(mark.number))


def _seen_part(mark: Mark, top: QWidget) -> QRect:
    """표시할 자리(top 좌표)에서 스크롤에 가려진 부분을 뺀다. 그대로 두르면 빨간 네모가 엉뚱한 곳을 가리킨다."""
    rect = mark.rect if mark.rect is not None else mark.widget.rect()
    if mark.widget is top:
        return rect
    seen = QRect(mark.widget.mapTo(top, rect.topLeft()), rect.size())
    holder = mark.widget.parentWidget()
    while holder is not None and holder is not top:
        seen = seen.intersected(QRect(holder.mapTo(top, QPoint(0, 0)), holder.size()))
        holder = holder.parentWidget()
    if seen.isEmpty():
        raise LookupError(f"{mark.number}번 표시 자리가 화면에 보이지 않습니다")
    return seen


def _draw_pointer(painter: QPainter, tip: QPointF) -> None:
    painter.setBrush(Qt.GlobalColor.white)
    painter.setPen(QPen(Qt.GlobalColor.black, 1.8))
    painter.drawPolygon(QPolygonF([QPointF(tip.x() + x * 1.15, tip.y() + y * 1.15) for x, y in POINTER]))
