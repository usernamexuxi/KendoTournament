"""① 대회 정보 · ② 선수 명단 화면을 실제로 써 가며 찍는다."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QDate, QItemSelectionModel, QPoint, QRect
from PySide6.QtWidgets import QCalendarWidget, QComboBox, QDialogButtonBox, QFileDialog, QLineEdit, QTreeView

from easy_manual.stage import Mark, Stage, button, file_rows, hide_user_folder, shrink_file_window
from kendo_tournament.presentation.participant_dialog import ParticipantDialog
from kendo_tournament.presentation.written_form_dialog import WrittenFormDialog

TOURNAMENT_NAME = "제20회 광명시회장기 검도대회"
SHOWN_SAVE_FOLDER = "C:\\Users\\사용자\\Documents\\검도대진표"
SHOWN_FORM_FOLDER = "C:\\Users\\사용자\\Desktop\\신청서"
# 파일 고르는 창은 화면의 70% 로 넓게 열린다. 그대로 실으면 글자가 깨알만 해서 줄여 찍는다.
FILE_WINDOW = (1080, 520)
GENDER_COLUMN = 2


def step_item(window, row: int) -> QRect:
    return window._steps.visualItemRect(window._steps.item(row))


def step_mark(window, number: int, row: int) -> Mark:
    return Mark(number, window._steps.viewport(), step_item(window, row), click=True)


def _saved_line(window) -> QRect:
    return QRect(0, 0, 430, window.statusBar().height())


def tournament_scenes(stage: Stage) -> None:
    window, view = stage.window, stage.window._tournament
    view._path.setText(f"{SHOWN_SAVE_FOLDER}\\새 대회.kendo")
    help_button = button(window, "?")
    stage.shoot(
        "tour",
        Mark(1, window._steps.viewport(), step_item(window, 0).united(step_item(window, 5))),
        Mark(2, window._stack),
        Mark(3, help_button),
        Mark(4, window.statusBar(), _saved_line(window), badge="right top"),
    )
    new = button(view, "새 대회")
    stage.shoot("new", step_mark(window, 1, 0), Mark(2, new, click=True))

    def name_it(dialog) -> None:
        dialog.setTextValue(TOURNAMENT_NAME)
        stage.shoot_dialog("new_name", dialog, Mark(1, dialog.findChild(QLineEdit)), Mark(2, button(dialog, "확인"), click=True))
        dialog.accept()

    stage.during(new.click, name_it)
    view._date.setDate(QDate(2027, 4, 10))
    view._scope.setCurrentIndex(1)
    view._path.setText(f"{SHOWN_SAVE_FOLDER}\\{TOURNAMENT_NAME}.kendo")
    window._show_status()
    arrow = QRect(view._date.width() - 34, 0, 34, view._date.height())
    stage.shoot(
        "info",
        Mark(1, view._name),
        Mark(2, view._date, arrow, click=True),
        Mark(3, view._scope),
        Mark(4, window.statusBar(), _saved_line(window), badge="right top"),
    )
    _calendar(stage, view)


def _calendar(stage: Stage, view) -> None:
    calendar = view._date.calendarWidget()
    calendar.setSelectedDate(QDate(2027, 4, 10))
    copy = QCalendarWidget()
    copy.setWindowTitle("달력")
    copy.setLocale(calendar.locale())
    copy.setSelectedDate(QDate(2027, 4, 10))
    copy.resize(620, 400)
    copy.show()
    stage.settle()
    previous = copy.findChild(object, "qt_calendar_prevmonth")
    following = copy.findChild(object, "qt_calendar_nextmonth")
    stage.shoot_dialog(
        "calendar", copy, Mark(1, previous, badge="left bottom"), Mark(2, following, badge="right bottom"), alone=True
    )
    copy.close()


def roster_scenes(stage: Stage, forms: Path) -> None:
    window, view = stage.window, stage.window._roster
    window._steps.setCurrentRow(1)
    stage.settle()
    load = button(view, "신청 문서 불러오기")
    stage.shoot("roster_empty", step_mark(window, 1, 1), Mark(2, load, click=True))

    def choose(dialog: QFileDialog) -> None:
        dialog.setDirectory(str(forms))
        stage.settle()
        shrink_file_window(dialog, FILE_WINDOW)
        tree = dialog.findChild(QTreeView, "treeView")
        tree.selectAll()
        hide_user_folder(dialog, SHOWN_FORM_FOLDER)
        side = dialog.findChild(object, "sidebar")
        stage.shoot_dialog(
            "roster_files",
            dialog,
            Mark(1, side),
            Mark(2, tree.viewport(), file_rows(dialog, 0, 7)),
            Mark(3, button(dialog, "열기"), click=True),
            alone=True,
        )
        dialog.reject()

    stage.during(load.click, choose)
    view.import_paths(sorted(forms.iterdir()))
    stage.settle()
    stage.shoot(
        "roster_loaded",
        Mark(1, view._table),
        Mark(2, view._dojangs),
        Mark(3, window._steps.viewport(), step_item(window, 1)),
    )
    _fix_people(stage, view)
    _written_form(stage, view)
    _add_person(stage, view)
    _remove_person(stage, view)
    _merge_dojangs(stage, view)


def _fix_people(stage: Stage, view) -> None:
    """신청서에서 성별·학년이 빠져 온 상황을 만든다(지어낸 명단에는 빠진 칸이 없다)."""
    session = stage.window._session
    people = session.tournament.participants
    full = {people[3].id: people[3], people[5].id: people[5]}
    broken = {people[3].id: {"gender": None}, people[5].id: {"grade": None, "age": None, "category": ""}}
    session.set_participants([replace(p, **broken.get(p.id, {})) for p in people])
    view.refresh()
    stage.settle()
    table = view._table

    def row_rect(row: int) -> QRect:
        first, last = table.visualItemRect(table.item(row, 0)), table.visualItemRect(table.item(row, 6))
        return first.united(last).intersected(table.viewport().rect())

    stage.shoot(
        "roster_orange", Mark(1, view._warnings), Mark(2, table.viewport(), row_rect(3)), Mark(3, table.viewport(), row_rect(5))
    )
    cell = table.item(3, GENDER_COLUMN)
    table.setCurrentItem(cell)
    table.editItem(cell)
    stage.settle()
    editor = table.viewport().findChild(QLineEdit)
    editor.setText("남")
    where = table.viewport().mapTo(stage.window, table.visualItemRect(cell).topLeft())
    crop = QRect(where - QPoint(250, 190), where + QPoint(420, 130)).intersected(stage.window.rect())
    stage.shoot("roster_edit", Mark(1, table.viewport(), table.visualItemRect(cell), click=True), crop=crop)
    table.closePersistentEditor(cell)
    table.setCurrentItem(None)
    session.set_participants([full.get(p.id, p) for p in session.tournament.participants])
    view.refresh()


def _written_form(stage: Stage, view) -> None:
    def fill(dialog: WrittenFormDialog) -> None:
        dialog._dojang.setCurrentText("한들검도관")
        lines = list(dialog._individual.values())
        lines[0].setText("김하늘, 이바다")
        lines[1].setText("박구름")
        stage.shoot_dialog(
            "written",
            dialog,
            Mark(1, dialog._dojang),
            Mark(2, lines[0]),
            Mark(3, button(dialog, "명단에 넣기"), click=True),
            alone=True,
        )
        _, _, names = dialog._teams._rows[0]
        for field, name in zip(names, ("최가온", "정나래", "한마루", ""), strict=True):
            field.setText(name)
        bar = dialog._teams
        while bar is not None and not hasattr(bar, "ensureWidgetVisible"):
            bar = bar.parentWidget()
        bar.verticalScrollBar().setValue(bar.verticalScrollBar().maximum())
        stage.settle()
        category, team, _ = dialog._teams._rows[0]
        stage.shoot_dialog(
            "written_team",
            dialog,
            Mark(1, category),
            Mark(2, team),
            Mark(3, names[0]),
            Mark(4, button(dialog, "팀 추가")),
            Mark(5, button(dialog, "명단에 넣기"), click=True),
            alone=True,
        )
        dialog.reject()

    stage.during(button(view, "신청서 직접 작성").click, fill)


def _add_person(stage: Stage, view) -> None:
    add = button(view, "선수 추가")

    def fill(dialog: ParticipantDialog) -> None:
        dialog._dojang.setCurrentText("광명검도관")
        dialog._name.setText("홍길동")
        dialog._gender.setCurrentIndex(1)
        dialog._grade.setCurrentIndex(3)
        ok = dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok)
        fields = (dialog._dojang, dialog._name, dialog._gender, dialog._grade)
        marks = [Mark(number, field) for number, field in enumerate(fields, start=1)]
        stage.shoot_dialog("add_person", dialog, *marks, Mark(5, ok, click=True))
        dialog.reject()

    stage.during(add.click, fill)


def _remove_person(stage: Stage, view) -> None:
    table, remove = view._table, button(view, "고른 선수 지우기")
    table.selectRow(4)
    stage.settle()
    row = table.visualItemRect(table.item(4, 0)).united(table.visualItemRect(table.item(4, 5)))
    stage.shoot("remove", Mark(1, table.viewport(), row), Mark(2, remove, click=True))

    def ask(dialog) -> None:
        stage.shoot_dialog("remove_ask", dialog, Mark(1, button(dialog, "예"), click=True), Mark(2, button(dialog, "아니")))
        button(dialog, "아니").click()

    stage.during(remove.click, ask)
    table.clearSelection()


def _merge_dojangs(stage: Stage, view) -> None:
    """같은 도장이 두 이름으로 적혀 온 상황을 만든다."""
    session = stage.window._session
    original = session.tournament.participants
    changed, count = [], 0
    for person in original:
        if person.dojang == "광명검도관" and count < 5:
            person, count = replace(person, dojang="광명검도장"), count + 1
        changed.append(person)
    session.set_participants(changed)
    view.refresh()
    stage.settle()
    names = view._dojangs
    rows = [r for r in range(names.count()) if names.item(r).text().startswith("광명검도")]
    for row in rows:
        names.selectionModel().select(names.model().index(row, 0), QItemSelectionModel.SelectionFlag.Select)
    merge = button(view, "같은 도장으로 묶기")
    marks = [Mark(number, names.viewport(), names.visualItemRect(names.item(row))) for number, row in enumerate(rows, start=1)]
    stage.shoot("merge_dojang", *marks, Mark(3, merge, click=True))

    def pick(dialog) -> None:
        ok = button(dialog, "확인")
        stage.shoot_dialog("merge_dojang_name", dialog, Mark(1, dialog.findChild(QComboBox)), Mark(2, ok, click=True))
        dialog.reject()

    stage.during(merge.click, pick)
    session.set_participants(original)
    view.refresh()
