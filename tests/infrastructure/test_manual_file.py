import pdfplumber
import pytest

from kendo_tournament.infrastructure.assets import manual_file
from kendo_tournament.presentation.main_window import STEPS


def test_내려받은_설명서는_열리고_화면의_모든_단계_이름이_들어_있다(tmp_path):
    """단계 이름을 바꾸고 scripts/make_easy_manual.py 를 다시 안 돌리면 여기서 걸린다."""
    path = manual_file.write_manual(tmp_path / "설명서.pdf")
    with pdfplumber.open(path) as pdf:
        text = "".join(page.extract_text() or "" for page in pdf.pages[:4]).replace(" ", "")
    assert not [step for step in STEPS if step.replace(" ", "") not in text]


def test_설명서가_빠진_설치본이면_멈추고_알린다(tmp_path, monkeypatch):
    monkeypatch.setattr(manual_file, "MANUAL_FILE", tmp_path / "없음.pdf")
    with pytest.raises(FileNotFoundError):
        manual_file.write_manual(tmp_path / "설명서.pdf")
