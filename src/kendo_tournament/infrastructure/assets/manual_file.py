"""「사용설명서 내려받기」가 내주는 설명서. 화면 그림이 많아 그때그때 만들지 않고, 미리 만든 PDF 를 복사한다."""

from __future__ import annotations

import shutil
from pathlib import Path

# scripts/make_easy_manual.py 가 만든다. 화면이나 단추 이름을 바꾸면 다시 돌린다.
MANUAL_FILE = Path(__file__).resolve().parents[2] / "assets" / "manual" / "easy_manual.pdf"


def write_manual(path: Path) -> Path:
    """설명서를 path 에 쓴다. 설치본에 설명서가 빠졌으면 FileNotFoundError, 쓸 수 없으면 OSError."""
    if not MANUAL_FILE.is_file():
        raise FileNotFoundError("프로그램에 사용설명서가 들어 있지 않습니다. 프로그램을 다시 받아 주세요.")
    shutil.copyfile(MANUAL_FILE, path)
    return path
