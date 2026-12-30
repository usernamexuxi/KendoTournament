"""「새 대회」에 이미 있는 이름을 적었을 때."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QInputDialog  # noqa: E402

from kendo_tournament.application.tournament_session import TournamentSession  # noqa: E402
from kendo_tournament.infrastructure.readers.registry import reader_for  # noqa: E402
from kendo_tournament.infrastructure.storage.json_repository import JsonTournamentRepository  # noqa: E402
from kendo_tournament.presentation import tournament_view  # noqa: E402
from kendo_tournament.presentation.tournament_view import TournamentView  # noqa: E402

APP = QApplication.instance() or QApplication([])


@pytest.fixture
def view(tmp_path):
    session = TournamentSession(JsonTournamentRepository(), reader_for, tmp_path)
    session.new("회장기")
    session.new("다른 대회")
    return TournamentView(session)


def answer(monkeypatch, names, choice):
    typed = iter(names)
    monkeypatch.setattr(QInputDialog, "getText", lambda *_, **__: (next(typed), True))
    monkeypatch.setattr(tournament_view, "ask_existing", lambda *_: choice)


def test_그_대회_열기를_고르면_예전_대회가_열린다(view, monkeypatch):
    answer(monkeypatch, ["회장기"], tournament_view.Existing.OPEN)
    view._new()
    assert view._session.tournament.name == "회장기"


def test_다른_이름_적기를_고르면_다시_묻고_새로_만든다(view, monkeypatch):
    answer(monkeypatch, ["회장기", "회장기 2027"], tournament_view.Existing.RENAME)
    view._new()
    assert view._session.tournament.name == "회장기 2027"


def test_취소하면_보던_대회가_그대로다(view, monkeypatch):
    answer(monkeypatch, ["회장기"], tournament_view.Existing.CANCEL)
    view._new()
    assert view._session.tournament.name == "다른 대회"
