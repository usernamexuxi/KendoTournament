"""「새 대회」에 이미 있는 이름을 적었을 때 묻는 창. 덮어쓰기는 고를 수 없다 — 지운 대회는 되살릴 수 없다."""

from __future__ import annotations

from enum import Enum, auto

from PySide6.QtWidgets import QMessageBox, QWidget


class Existing(Enum):
    OPEN = auto()
    RENAME = auto()
    CANCEL = auto()


def ask_existing(parent: QWidget, name: str) -> Existing:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("이미 있는 대회입니다")
    box.setText(f"「{name}」 대회가 이미 있습니다.\n그 대회를 이어서 하시겠어요, 새 대회 이름을 다시 적으시겠어요?")
    choices = {
        box.addButton("그 대회 열기", QMessageBox.ButtonRole.AcceptRole): Existing.OPEN,
        box.addButton("다른 이름 적기", QMessageBox.ButtonRole.ActionRole): Existing.RENAME,
        box.addButton("취소", QMessageBox.ButtonRole.RejectRole): Existing.CANCEL,
    }
    box.exec()
    return choices.get(box.clickedButton(), Existing.CANCEL)
