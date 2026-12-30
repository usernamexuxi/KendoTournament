"""설명서 한 쪽에 들어갈 내용의 모양. 한 쪽에는 한 가지 일만 담는다."""

from __future__ import annotations

from dataclasses import dataclass

PREPARE, INFO, ROSTER, DIVISION, DRAW, ORDER, BOOK, AFTER = range(8)
CHAPTERS = (
    "시작하기 전에",
    "① 대회 정보",
    "② 선수 명단",
    "③ 종별 나누기",
    "④ 대진 짜기",
    "⑤ 인쇄 순서",
    "⑥ 책자 만들기",
    "다 만든 다음에",
)


@dataclass(frozen=True)
class PicturePage:
    """steps 의 1·2·3 은 그림 속 빨간 번호와 하나씩 맞는다."""

    chapter: int
    title: str
    goal: str
    picture: str
    steps: tuple[str, ...]
    good: str = ""
    then: str = ""
    careful: str = ""
    tip: str = ""


@dataclass(frozen=True)
class ListPage:
    """그림 없이 (제목, 설명)을 늘어놓는 쪽. drawing 이 있으면 줄마다 그 이름의 그림을 왼쪽에 그린다."""

    chapter: int
    title: str
    goal: str
    items: tuple[tuple[str, str], ...]
    drawings: tuple[str, ...] = ()
    careful: str = ""
    tip: str = ""


@dataclass(frozen=True)
class GalleryPage:
    """완성된 책자 쪽들을 늘어놓는 쪽. pictures 는 (그림 이름, 설명)."""

    chapter: int
    title: str
    goal: str
    pictures: tuple[tuple[str, str], ...]


Page = PicturePage | ListPage | GalleryPage
