"""Leaderboard coverage, provenance, and deterministic regeneration."""

import json

import pytest

from llm_bench.leaderboard import render
from llm_bench.tests import BENCHMARK_REVISION, FULL_TESTS


def receipt(model, ids, score=1):
    return {"model": model, "provider": "test", "total_score": 0,
            "results": [{"test_id": test_id, "score": score} for test_id in ids]}


def test_complete_and_partial_runs_are_distinguished(tmp_path):
    ids = [test.id for test in FULL_TESTS]
    (tmp_path / "new.json").write_text(json.dumps({
        "timestamp": "2026-12-01T12:00:00Z", "benchmark_revision": BENCHMARK_REVISION,
        "runs": [receipt("complete", ids, 0.5), receipt("partial", ids[:-1])],
    }))
    text = render(tmp_path)
    assert "2026-10-02" in text
    assert "2026-12-01T12:00:00Z | 50.00% | 50.00% | complete (42/42)" in text
    assert f"— | 100.00% | partial (41/42) | {ids[-1]}" in text
    assert text.index("| complete |") < text.index("| partial |")
    assert render(tmp_path) == text


def test_archives_community_dates_and_runs_are_retained(tmp_path):
    archive = tmp_path / "community"
    archive.mkdir()
    run = receipt("old|model", [FULL_TESTS[0].id])
    (archive / "old.json").write_text(json.dumps({
        "hardware": {"date": "2026-04-03"},
        "standard_results": {"model": run}, "hard_results": {"model": run},
    }))
    text = render(tmp_path)
    assert text.count("old&#124;model") == 2
    assert "2026-04-03" in text
    assert "Grading: legacy/unknown" in text
    assert "(standard_results)" in text and "(hard_results)" in text


def test_unknown_ids_cannot_complete_suite(tmp_path):
    run = receipt("unknown", [f"other-{i}" for i in range(42)])
    (tmp_path / "unknown.json").write_text(json.dumps({"runs": [run]}))
    text = render(tmp_path)
    assert "unknown | — | — | partial (0/42)" in text
    assert "excluded unknown IDs:" in text


@pytest.mark.parametrize("scores", [[1, 1], [float("nan")], [1.1]])
def test_bad_scores_or_duplicate_tests_fail(tmp_path, scores):
    run = receipt("bad", [])
    run["results"] = [{"test_id": FULL_TESTS[0].id, "score": score} for score in scores]
    (tmp_path / "bad.json").write_text(json.dumps({"runs": [run]}))
    with pytest.raises(ValueError):
        render(tmp_path)
