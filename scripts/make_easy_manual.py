"""컴퓨터가 서툰 운영자용 「아주 쉬운 사용설명서」 PDF 를 만든다.

실행: .venv/Scripts/python.exe scripts/make_easy_manual.py
화면이나 단추 이름을 바꾸면 다시 돌린다. 글만 고쳤으면 --text-only 로 지난번 그림을 다시 쓴다.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from easy_manual.book import BOOK_TITLE, write_book
from easy_manual.shots import take_all
from easy_manual.stage import MARKS_FILE

from kendo_tournament.infrastructure.assets.manual_file import MANUAL_FILE

ROOT = Path(__file__).resolve().parents[1]
FORMS = ROOT / "test_file" / "광명"
PICTURES = ROOT / "build" / "easy_manual"
# GitHub 에서 바로 받는 사본. 프로그램의 「사용설명서 내려받기」는 MANUAL_FILE 을 내준다.
TARGET = ROOT / "docs" / f"검도대진표 {BOOK_TITLE}.pdf"


def main() -> int:
    text_only = "--text-only" in sys.argv[1:]
    if not text_only:
        if not FORMS.is_dir():
            print("지어낸 신청서가 없습니다. 먼저 scripts/make_test_files.py 를 돌리세요.", file=sys.stderr)
            return 1
        take_all(FORMS, PICTURES)
    elif not (PICTURES / MARKS_FILE).is_file():
        print("지난번 그림이 없습니다. --text-only 없이 돌리세요.", file=sys.stderr)
        return 1
    pages = write_book(PICTURES, TARGET)
    shutil.copyfile(TARGET, MANUAL_FILE)
    print(f"{TARGET} ({pages}쪽, {TARGET.stat().st_size / 1_000_000:.1f}MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
