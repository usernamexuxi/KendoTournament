"""빈 프로그램에서 시작해 책자를 저장할 때까지 한 번 써 보며 모든 그림을 찍는다.

이름은 make_test_files.py 가 만든 지어낸 신청서(test_file/광명)만 쓴다. 대회 파일은 임시 폴더에만 쓴다.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from PySide6.QtWidgets import QApplication

from easy_manual.scenes_draw import bracket_scenes, division_scenes
from easy_manual.scenes_print import booklet_scenes, reopen_scenes, review_scenes
from easy_manual.scenes_start import roster_scenes, tournament_scenes
from easy_manual.stage import Stage
from kendo_tournament import main as app_main
from kendo_tournament.infrastructure.assets.app_fonts import register_app_fonts

# 창을 작게 잡아야 A4 에 실었을 때 화면 글자가 크게 보인다. 이보다 좁으면 ④ 화면 단추가 잘린다.
WINDOW_SIZE = (1130, 700)


def take_all(forms: Path, out: Path) -> None:
    app = QApplication.instance() or QApplication([])
    app_main.install_korean_buttons(app)
    register_app_fonts()
    app.setStyleSheet(app_main.STYLESHEET)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = Path(folder)
        saves, copies = work / "검도대진표", work / "신청서"
        saves.mkdir()
        shutil.copytree(forms, copies)
        app_main.save_dir = lambda: saves
        window = app_main.build_window()
        window.resize(*WINDOW_SIZE)
        window.show()
        stage = Stage(window, out)
        tournament_scenes(stage)
        roster_scenes(stage, copies)
        division_scenes(stage)
        bracket_scenes(stage)
        review_scenes(stage)
        booklet_scenes(stage, work)
        reopen_scenes(stage)
        stage.save_mark_counts()
        window.close()
