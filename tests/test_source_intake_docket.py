from __future__ import annotations

import shutil
from pathlib import Path

from scripts import validate_source_intake_docket as validator


ROOT = Path(__file__).resolve().parents[1]


def copy_repo(tmp_path: Path) -> Path:
    target = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        target,
        ignore=shutil.ignore_patterns(".git", ".pytest_cache", "__pycache__"),
    )
    return target


def test_source_intake_docket_pass() -> None:
    assert validator.validate(ROOT) == []


def test_docket_must_route_intake_to_boundary(tmp_path: Path) -> None:
    repo = copy_repo(tmp_path)
    docket = repo / validator.DOCKET_PATH
    text = docket.read_text(encoding="utf-8")
    docket.write_text(text.replace("SOURCE_INTAKE_REVIEW_WORKFLOW.md", "local intake"), encoding="utf-8")
    errors = validator.validate(repo)
    assert any("SOURCE_INTAKE_REVIEW_WORKFLOW.md" in error for error in errors)


def test_docket_rejects_promotion_phrase(tmp_path: Path) -> None:
    repo = copy_repo(tmp_path)
    docket = repo / validator.DOCKET_PATH
    docket.write_text(docket.read_text(encoding="utf-8") + "\nSource rows are authorized.\n", encoding="utf-8")
    errors = validator.validate(repo)
    assert any("promotion phrase" in error for error in errors)


def test_docket_lane_stays_data_free(tmp_path: Path) -> None:
    repo = copy_repo(tmp_path)
    (repo / "data" / "source_row.yaml").write_text("ref: example\n", encoding="utf-8")
    errors = validator.validate(repo)
    assert any("data-free" in error for error in errors)
