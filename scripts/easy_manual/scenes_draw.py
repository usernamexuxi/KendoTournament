"""③ 종별 나누기 · ④ 대진 짜기 화면을 실제로 써 가며 찍는다."""

from __future__ import annotations

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QCheckBox, QComboBox, QLineEdit, QScrollArea, QWidget

from easy_manual.scenes_start import step_item, step_mark
from easy_manual.stage import Mark, Stage, button
from kendo_tournament.domain.draw.draw import draw_bracket
from kendo_tournament.domain.model import Gender, Grade, Participant

DRAW_SEED = 20
SAMPLE_DIVISION = "남자 초3~초4 개인전"
BIG_DIVISION = "남자 초1~초2 개인전"


def _scroll_to(view: QWidget, target: QWidget) -> None:
    area = view.findChild(QScrollArea)
    area.verticalScrollBar().setValue(target.mapTo(area.widget(), target.rect().topLeft()).y() - 10)


def division_scenes(stage: Stage) -> None:
    window, view = stage.window, stage.window._division
    window._steps.setCurrentRow(2)
    stage.settle()
    fill = button(view, "기준 채우기")
    boxes = view.findChildren(QCheckBox)
    stage.shoot(
        "division_fill",
        step_mark(window, 1, 2),
        Mark(2, boxes[0], boxes[0].rect().united(boxes[1].rect().translated(boxes[1].x() - boxes[0].x(), 0))),
        Mark(3, fill, click=True),
    )
    fill.click()
    stage.settle()
    apply = button(view, "선수를 종별로 나누기")
    _scroll_to(view, view._rules_toggle)
    stage.settle()
    stage.shoot("division_apply", Mark(1, view._rules_toggle), Mark(2, apply, click=True))
    apply.click()
    stage.settle()
    _divided(stage, view)
    _rules_table(stage, view)
    _categories(stage, view)


def _divided(stage: Stage, view) -> None:
    result = view._result
    _scroll_to(view, result)
    stage.settle()
    area = view.findChild(QScrollArea)
    stage.shoot("division_result", Mark(1, result._list), Mark(2, area.verticalScrollBar()))
    result._list.item(0).setSelected(True)
    result._list.item(1).setSelected(True)
    chosen = result._list.visualItemRect(result._list.item(0)).united(result._list.visualItemRect(result._list.item(1)))
    stage.shoot(
        "division_merge",
        Mark(1, result._list.viewport(), chosen),
        Mark(2, button(result, "고른 종별 하나로 합치기"), click=True),
        Mark(3, button(result, "학년별로 쪼개기")),
    )
    result._list.clearSelection()
    _scroll_to(view, result._byes)
    stage.settle()
    stage.shoot(
        "division_byes", Mark(1, button(result._byes, "합치기"), click=True), Mark(2, button(result._byes, "추천 모두 합치기"))
    )


def _rules_table(stage: Stage, view) -> None:
    view._rules_toggle.click()
    _scroll_to(view, view._rules_toggle)
    stage.settle()
    table = view._table
    stage.shoot(
        "division_rules",
        Mark(1, view._rules_toggle),
        Mark(2, table.cellWidget(0, 2)),
        Mark(3, table.cellWidget(0, 3)),
        Mark(4, button(view._rules, "기준 모두 지우기")),
    )
    view._rules_toggle.click()


def _categories(stage: Stage, view) -> None:
    edit = button(view, "대회 종별 표 고치기")

    def look(dialog) -> None:
        stage.shoot_dialog(
            "categories",
            dialog,
            Mark(1, button(dialog, "요강·신청서에서 읽기")),
            Mark(2, dialog._template),
            Mark(3, button(dialog, "저장"), click=True),
            alone=True,
        )
        dialog.reject()

    stage.during(edit.click, look)


def slot_rect(canvas, slot: int) -> QRect:
    return canvas.mapFromScene(canvas._slot_boxes[slot].sceneBoundingRect()).boundingRect()


def _show_division(view, label: str) -> None:
    names = view._divisions
    for row in range(names.count()):
        if names.item(row).text()[2:].startswith(label):
            names.setCurrentRow(row)
            return
    raise LookupError(label)


def bracket_scenes(stage: Stage) -> None:
    window, view = stage.window, stage.window._bracket
    window._steps.setCurrentRow(3)
    stage.settle()
    draw = button(view, "대진 자동으로 짜기")
    stage.shoot("draw", step_mark(window, 1, 3), Mark(2, draw, click=True))

    def finished(dialog) -> None:
        _fix_draws(window._session)
        view.refresh()
        stay, go = button(dialog, "여기서 더 고치기"), button(dialog, "인쇄 순서 보러 가기")
        stage.shoot_dialog("draw_done", dialog, Mark(1, go), Mark(2, stay, click=True))
        stay.click()

    stage.during(draw.click, finished)
    _show_division(view, BIG_DIVISION)
    stage.settle()
    names = view._divisions
    stage.shoot(
        "bracket",
        Mark(1, names.viewport(), names.visualItemRect(names.currentItem())),
        Mark(2, view._canvas),
        Mark(3, button(view, "＋ 크게"), _joined(button(view, "＋ 크게"), button(view, "기본 보기"))),
        Mark(4, window._steps.viewport(), step_item(window, 3)),
    )
    _show_division(view, SAMPLE_DIVISION)
    stage.settle()
    _swap(stage, view)
    _withdraw_and_insert(stage, view)
    _title_and_redraw(stage, view)


def _joined(first: QWidget, last: QWidget) -> QRect:
    return first.rect().united(last.rect().translated(last.x() - first.x(), 0))


def _fix_draws(session) -> None:
    """돌릴 때마다 그림이 달라지지 않게 정해진 씨앗으로 다시 뽑는다."""
    tournament = session.tournament
    for division in tournament.divisions:
        tournament.brackets[division.label] = draw_bracket(division.entries, division.label, DRAW_SEED, tournament.dojang_of)


def _swap(stage: Stage, view) -> None:
    canvas = view._canvas
    slots = sorted(canvas._slot_boxes)
    first, second = slots[0], slots[2]
    stage.shoot("swap_before", Mark(1, canvas.viewport(), slot_rect(canvas, first), click=True))
    canvas.slot_clicked.emit(first)
    stage.settle()
    marks = (Mark(1, view._pick_hint), Mark(2, canvas.viewport(), slot_rect(canvas, second), click=True))
    stage.shoot("swap_picked", *marks)
    canvas.slot_clicked.emit(second)
    stage.settle()
    marks = [Mark(number, canvas.viewport(), slot_rect(canvas, slot)) for number, slot in enumerate((first, second), start=1)]
    stage.shoot("swap_after", *marks)


def _withdraw_and_insert(stage: Stage, view) -> None:
    session, canvas = stage.window._session, view._canvas
    slot = sorted(canvas._slot_boxes)[5]
    canvas.slot_clicked.emit(slot)
    stage.settle()
    out = button(view, "선수 빼기(기권)")
    stage.shoot("withdraw", Mark(1, canvas.viewport(), slot_rect(canvas, slot)), Mark(2, out, click=True))
    gone = session.bracket(SAMPLE_DIVISION).slots[slot].id

    def agree(dialog) -> None:
        stage.shoot_dialog("withdraw_ask", dialog, Mark(1, button(dialog, "예"), click=True))
        button(dialog, "예").click()

    stage.during(out.click, agree)
    # 기권한 선수는 명단에서도 지우는 것이 설명서의 순서다. 그래야 「새 선수」로 다시 뜨지 않는다.
    late = Participant("늦음#1", "홍길동", Gender.MALE, "광명검도관", Grade(3), None, "직접 입력")
    session.set_participants([p for p in session.tournament.participants if p.id != gone] + [late])
    session.refresh_divisions()
    view.refresh()
    stage.settle()
    insert = button(view, "새 선수 넣기")
    stage.shoot("insert", Mark(1, view._warnings), Mark(2, insert, click=True))

    def choose(dialog) -> None:
        stage.shoot_dialog(
            "insert_who", dialog, Mark(1, dialog.findChild(QComboBox)), Mark(2, button(dialog, "확인"), click=True)
        )
        dialog.accept()

    stage.during(insert.click, choose)


def _title_and_redraw(stage: Stage, view) -> None:
    title = button(view, "대진표 제목 바꾸기")

    def edit(dialog) -> None:
        dialog.setTextValue("남자 초등 3·4학년 개인전")
        stage.shoot_dialog("title", dialog, Mark(1, dialog.findChild(QLineEdit)), Mark(2, button(dialog, "확인"), click=True))
        dialog.reject()

    stage.during(title.click, edit)
    redraw = button(view, "이 종별만 다시 짜기")

    def ask(dialog) -> None:
        stage.shoot_dialog("redraw", dialog, Mark(1, button(dialog, "예"), click=True), Mark(2, button(dialog, "아니")))
        button(dialog, "아니").click()

    stage.during(redraw.click, ask)
