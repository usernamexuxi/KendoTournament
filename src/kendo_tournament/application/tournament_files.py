"""대회 파일의 이름과 자리. 이미 있는 대회 파일을 새 대회가 덮어쓰지 않게 지킨다."""

from __future__ import annotations

import re
from itertools import count
from pathlib import Path

TOURNAMENT_EXTENSION = ".kendo"
_UNSAFE_FILENAME = re.compile(r'[\\/:*?"<>|]+')


class TournamentExists(ValueError):
    """같은 이름의 대회 파일이 이미 있다. path 가 그 파일이다."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"같은 이름의 대회가 이미 있습니다: {path.stem}")
        self.path = path


def tournament_file(folder: Path, name: str) -> Path:
    safe = _UNSAFE_FILENAME.sub("_", name).strip() or "대회"
    return folder / f"{safe}{TOURNAMENT_EXTENSION}"


def unused_file(wanted: Path) -> Path:
    """wanted 가 이미 있으면 「이름 (2)」, 「이름 (3)」 … 가운데 빈 이름."""
    if not wanted.exists():
        return wanted
    numbered = (wanted.with_name(f"{wanted.stem} ({number}){wanted.suffix}") for number in count(2))
    return next(path for path in numbered if not path.exists())
