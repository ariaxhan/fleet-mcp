"""Coverage and provenance checks for the generated leaderboard."""

import json

import pytest

from llm_bench.leaderboard import render_leaderboard
from llm_bench.tests import BENCHMARK_REVISION, FULL_TESTS


def test_complete_and_partial_runs_remain_separate(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    records = [{"test_id": test.id, "score": 1} for test in FULL_TESTS]
    (results / "new.json").write_text(json.dumps({
        "timestamp": "2026-12-01T10:00:00Z",
        "benchmark_revision": BENCHMARK_REVISION,
        "runs": [
            {"model": "same", "results": records, "total_score": 0},
            {"model": "same", "results": records[:-1], "total_score": 1},
        ],
    }))
    output = tmp_path / "LEADERBOARD.md"
    text = render_leaderboard(results, output)
    rows = [line for line in text.splitlines() if line.startswith("| same |")]
    assert len(rows) == 2
    assert "1.000 | 42/42 complete | 42/42" in rows[0]
    assert "1.000 | 41/42 partial | 41/41" in rows[1]
    assert FULL_TESTS[-1].id in rows[1]
    assert "2026-12-01T10:00:00Z" in rows[0]
    assert "results/new.json" in rows[0]
    assert text == render_leaderboard(results, output)


def test_nested_legacy_submission_and_unknown_tests(tmp_path):
    archive = tmp_path / "community"
    archive.mkdir()
    (archive / "legacy.json").write_text(json.dumps({
        "hardware": {"date": "2026-04-03"},
        "standard_results": {"local": {
            "model": "old|model", "provider": "local",
            "results": [{"test_id": "retired", "score": 1}],
        }},
    }))
    text = render_leaderboard(tmp_path, tmp_path / "board.md")
    assert "old&#124;model | local | 2026-04-03 | legacy/unknown | — | 0/42 partial" in text
    assert "excluded unknown IDs: retired" in text
    for test in FULL_TESTS:
        assert test.id in text


def test_unknown_date_is_not_inferred_from_file_time(tmp_path):
    (tmp_path / "run.json").write_text(json.dumps({
        "runs": [{"model": "no-date", "results": []}],
    }))
    assert "no-date | unknown | unknown | legacy/unknown" in render_leaderboard(
        tmp_path, tmp_path / "board.md"
    )


@pytest.mark.parametrize("records", [
    [{"test_id": "x", "score": 1}, {"test_id": "x", "score": 0}],
    [{"test_id": "x", "score": 1.1}],
    [{"test_id": "x", "score": float("nan")}],
])
def test_invalid_scores_fail_instead_of_publishing(tmp_path, records):
    (tmp_path / "run.json").write_text(json.dumps({
        "runs": [{"model": "bad", "results": records}],
    }))
    with pytest.raises(ValueError):
        render_leaderboard(tmp_path, tmp_path / "board.md")
