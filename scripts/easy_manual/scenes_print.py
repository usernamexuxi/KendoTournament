"""⑤ 인쇄 순서 · ⑥ 책자 만들기 · 다시 열기 화면을 실제로 써 가며 찍는다."""

from __future__ import annotations

from pathlib import Path

import pypdfium2
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QScrollArea, QTabWidget, QTreeView, QWidget

from easy_manual.scenes_start import FILE_WINDOW, SHOWN_SAVE_FOLDER, TOURNAMENT_NAME, step_mark
from easy_manual.stage import Mark, Stage, button, file_rows, hide_user_folder, shrink_file_window
from kendo_tournament.presentation.print_preview import LargePreview
from kendo_tournament.presentation.widgets import show_warnings

BOOK_NAME = "대진표_책자.pdf"
RESULT_SCALE = 1.6


def review_scenes(stage: Stage) -> None:
    window, view = stage.window, stage.window._review
    window._steps.setCurrentRow(4)
    stage.settle()
    names = view._list
    ticks = QRect(0, 0, 26, names.visualItemRect(names.item(6)).bottom())
    stage.shoot("review", step_mark(window, 1, 4), Mark(2, names.viewport(), ticks), Mark(3, view._preview))
    paging = (button(view._preview, "◀ 앞 쪽"), button(view._preview, "다음 쪽"), button(view._preview, "크게 보기"))
    stage.shoot("review_pages", *(Mark(number, item) for number, item in enumerate(paging, start=1)))
    names.setCurrentRow(2)
    row = names.visualItemRect(names.item(2))
    stage.shoot(
        "review_order",
        Mark(1, names.viewport(), row),
        Mark(2, button(view, "▲ 위로"), click=True),
        Mark(3, button(view, "▼ 아래로")),
        Mark(4, button(view, "기본 순서로")),
    )
    names.setCurrentRow(1)
    page_break = button(view, "여기부터 새 종이에")
    page_break.click()
    stage.settle()
    marks = (Mark(1, names.viewport(), names.visualItemRect(names.item(1))), Mark(2, page_break, click=True))
    stage.shoot("review_break", *marks)
    page_break.click()
    _large_preview(stage, view)


def _large_preview(stage: Stage, view) -> None:
    large = LargePreview(view._preview._pages, view)
    large.resize(stage.window.size())
    large.show()
    stage.settle()
    marks = (Mark(1, button(large, "◀ 앞 쪽")), Mark(2, button(large, "다음 쪽")), Mark(3, button(large, "폭 맞춤")))
    stage.shoot_dialog("large", large, *marks, alone=True)
    large.close()


def booklet_scenes(stage: Stage, work: Path) -> None:
    window, view = stage.window, stage.window._output
    window._steps.setCurrentRow(5)
    stage.settle()
    save = button(view, "책자 PDF로 저장")
    stage.shoot("booklet", step_mark(window, 1, 5), Mark(2, view.findChild(QScrollArea)), Mark(3, view._preview), Mark(4, save))
    _cover(stage, view)
    _greeting(stage, view)
    _program(stage, view)
    _inserts(stage, view)
    _save(stage, view, save, work)


def _bring(view: QWidget, target: QWidget, stage: Stage) -> None:
    view.findChild(QScrollArea).ensureWidgetVisible(target, 0, 40)
    stage.settle()


def _cover(stage: Stage, view) -> None:
    def fill(dialog) -> None:
        dialog.resize(900, 700)
        fields = dialog._fields
        fields["venue"].setText("광명시민체육관")
        stage.settle()
        dialog.findChild(QScrollArea).ensureWidgetVisible(fields["sponsor"], 0, 50)
        stage.settle()
        stage.shoot_dialog(
            "cover",
            dialog,
            Mark(1, dialog._title_lines),
            Mark(2, fields["venue"]),
            Mark(
                3,
                fields["host"],
                fields["host"].rect().united(fields["sponsor"].rect().translated(0, fields["sponsor"].y() - fields["host"].y())),
            ),
            Mark(4, button(dialog, "저장"), click=True),
            alone=True,
        )
        dialog.findChild(QScrollArea).verticalScrollBar().setValue(0)
        stage.settle()
        stage.shoot_dialog(
            "cover_photo", dialog, Mark(1, dialog._front), Mark(2, button(dialog._front, "다른 파일에서 고르기")), alone=True
        )
        dialog.reject()

    stage.during(view._cover_edit.click, fill)


def _greeting(stage: Stage, view) -> None:
    edit = _box_button(view, "대회사 고치기")
    _bring(view, edit, stage)

    def look(dialog) -> None:
        form = dialog._form
        stage.shoot_dialog("greeting", dialog, Mark(1, button(form, "사진 고르기")), Mark(2, form._body), alone=True)
        bar = dialog.findChild(QScrollArea).verticalScrollBar()
        bar.setValue(bar.maximum())
        form._name.setText("홍길동")
        stage.settle()
        stage.shoot_dialog(
            "greeting_name",
            dialog,
            Mark(1, form._position),
            Mark(2, form._name),
            Mark(3, button(dialog, "저장"), click=True),
            alone=True,
        )
        dialog.reject()

    stage.during(edit.click, look)


def _box_button(view: QWidget, text: str):
    return next(b for b in view.findChildren(type(view._cover_edit)) if b.text() == text)


def _program(stage: Stage, view) -> None:
    edit = _box_button(view, "식순·임원·일정 고치기")
    _bring(view, edit, stage)

    def look(dialog) -> None:
        tabs = dialog.findChild(QTabWidget)
        rows = button(tabs.currentWidget(), "줄 추가")
        marks = (Mark(1, tabs.tabBar()), Mark(2, rows), Mark(3, button(dialog, "저장"), click=True))
        stage.shoot_dialog("program", dialog, *marks, alone=True)
        dialog.reject()

    stage.during(edit.click, look)


def _inserts(stage: Stage, view) -> None:
    add = _box_button(view, "파일 추가")
    _bring(view, add.parentWidget(), stage)
    _bring(view, add, stage)
    stage.shoot("inserts", Mark(1, add, click=True), Mark(2, view._inserts))
    _bring(view, view._team_members, stage)
    stage.shoot(
        "team_members",
        Mark(1, _box_button(view, "대회사 고치기")),
        Mark(2, _box_button(view, "식순·임원·일정 고치기")),
        Mark(3, view._team_members),
    )


def _save(stage: Stage, view, save, work: Path) -> None:
    def choose(dialog: QFileDialog) -> None:
        shrink_file_window(dialog, FILE_WINDOW)
        hide_user_folder(dialog, SHOWN_SAVE_FOLDER)
        name = dialog.findChild(QLineEdit, "fileNameEdit")
        stage.shoot_dialog("save", dialog, Mark(1, name), Mark(2, button(dialog, "저장"), click=True), alone=True)
        dialog.reject()

    stage.during(save.click, choose)
    book = view._book.export(view._exporter, work / BOOK_NAME)
    show_warnings(view._message, [f"저장했습니다: {SHOWN_SAVE_FOLDER}\\{view._book.file_stem()}.pdf"])
    stage.shoot("saved", Mark(1, view._message))
    document = pypdfium2.PdfDocument(str(book))
    print("  책자 쪽수:", len(document))
    for index in range(len(document)):
        document[index].render(scale=RESULT_SCALE).to_pil().save(stage.out / f"book{index + 1}.png")
    document.close()


def reopen_scenes(stage: Stage) -> None:
    window, view = stage.window, stage.window._tournament
    window._steps.setCurrentRow(0)
    view._path.setText(f"{SHOWN_SAVE_FOLDER}\\{TOURNAMENT_NAME}.kendo")
    opener, copy = button(view, "대회 파일 열기"), button(view, "다른 이름으로 저장")
    stage.shoot("reopen", step_mark(window, 1, 0), Mark(2, opener, click=True))
    stage.shoot("save_as", step_mark(window, 1, 0), Mark(2, copy, click=True))

    def choose(dialog: QFileDialog) -> None:
        shrink_file_window(dialog, FILE_WINDOW)
        stage.settle()
        tree = dialog.findChild(QTreeView, "treeView")
        root = tree.rootIndex()
        rows = range(tree.model().rowCount(root))
        row = next(r for r in rows if TOURNAMENT_NAME in tree.model().index(r, 0, root).data())
        tree.setCurrentIndex(tree.model().index(row, 0, root))
        hide_user_folder(dialog, SHOWN_SAVE_FOLDER)
        marks = (Mark(1, tree.viewport(), file_rows(dialog, row, row)), Mark(2, button(dialog, "열기"), click=True))
        stage.shoot_dialog("reopen_file", dialog, *marks, alone=True)
        dialog.reject()

    stage.during(opener.click, choose)
    _help(stage)


def _help(stage: Stage) -> None:
    def look(dialog) -> None:
        stage.shoot_dialog(
            "help", dialog, Mark(1, button(dialog, "사용설명서 내려받기")), Mark(2, button(dialog, "닫기")), alone=True
        )
        dialog.accept()

    stage.during(button(stage.window, "?").click, look)
    QApplication.processEvents()
