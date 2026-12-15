"""Generate the repository leaderboard from saved benchmark runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import quote

from llm_bench.tests import BENCHMARK_REVISION, FULL_TESTS


def _runs(value, date="unknown", revision="legacy/unknown", location="root"):
    """Read current run envelopes and nested historical community submissions."""
    if isinstance(value, dict):
        date = value.get("timestamp", value.get("date", date))
        if date == "unknown":
            date = value.get("hardware", {}).get("date", date)
        revision = value.get("benchmark_revision", revision)
        if "model" in value and isinstance(value.get("results"), list):
            yield value, str(date), revision, location
        else:
            for key, child in value.items():
                yield from _runs(child, date, revision, f"{location}/{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _runs(child, date, revision, f"{location}/{index}")


def _cell(value):
    return str(value).replace("&", "&amp;").replace("|", "&#124;").replace(
        "<", "&lt;"
    ).replace("\n", " ").replace("\r", " ")


def render_leaderboard(results_dir: Path, output: Path) -> str:
    """Keep every run separate; never fill coverage from another run."""
    import os

    expected = {test.id for test in FULL_TESTS}
    rows = []
    for path in sorted(results_dir.rglob("*.json")):
        data = json.loads(path.read_text())
        for run, date, revision, location in _runs(data):
            scores = {}
            for result in run["results"]:
                test_id = result["test_id"]
                if test_id in scores:
                    raise ValueError(f"{path}: {location}: duplicate test {test_id}")
                score = float(result["score"])
                if not 0 <= score <= 1:
                    raise ValueError(f"{path}: {location}: invalid score {score}")
                scores[test_id] = score
            missing = sorted(expected - scores.keys())
            known_scores = [score for test_id, score in scores.items() if test_id in expected]
            mean = sum(known_scores) / len(known_scores) if known_scores else None
            rows.append((revision, missing, mean, run, date, path, location, scores))
    rows.sort(key=lambda row: (
        row[0] != BENCHMARK_REVISION, row[0], bool(row[1]),
        -(row[2] if row[2] is not None else -1), row[3]["model"], row[4],
        str(row[5]), row[6],
    ))
    lines = [
        "# Model leaderboard", "",
        "Grading revision: **2026-10-02** "
        f"(current: `{BENCHMARK_REVISION}`).", "",
        "Generated with `python -m llm_bench.leaderboard`. "
        "Sources: `results/*.json` plus nested community and archived results.", "",
        f"Coverage uses all {len(expected)} current tests. Mean scores are recomputed "
        "from observed current test IDs; partial means are not full-suite scores. "
        "Runs remain separate, including repeated models and suite fragments.", "",
        "Current revision appears first, complete runs before partial runs, then mean descending. "
        "Legacy/other revisions are historical, not calibrated rankings. "
        "Even current scores may differ in hardware, provider and test fingerprint; "
        "consult the source before comparing. Dates are recorded timestamps "
        "(or submission dates for legacy community data); unknown dates stay unknown. "
        "For rescored archives, the timestamp is as recorded in that archive.", "",
        "| Model | Provider | Run date | Grading revision | Mean (observed) | "
        "Coverage | Full scores | Source | Missing tests |",
        "| --- | --- | --- | --- | ---: | --- | ---: | --- | --- |",
    ]
    for revision, missing, mean, run, date, path, location, scores in rows:
        count = len(expected - set(missing))
        coverage = f"{count}/{len(expected)} " + ("partial" if missing else "complete")
        full = sum(scores.get(test_id) == 1 for test_id in expected)
        source = quote(os.path.relpath(path, output.parent), safe="/.")
        extra = sorted(scores.keys() - expected)
        notes = ", ".join(missing) or "—"
        if extra:
            notes += "; excluded unknown IDs: " + ", ".join(extra)
        cells = [run["model"], run.get("provider", "unknown"), date, revision,
                 f"{mean:.3f}" if mean is not None else "—", coverage,
                 f"{full}/{count}", f"[{_cell(path.name)}]({source}) ({_cell(location)})",
                 notes]
        lines.append("| " + " | ".join(
            cell if index == 7 else _cell(cell) for index, cell in enumerate(cells)
        ) + " |")
    if not rows:
        lines.extend(["", "No benchmark runs found."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("LEADERBOARD.md"))
    args = parser.parse_args()
    args.output.write_text(render_leaderboard(args.results_dir, args.output))


if __name__ == "__main__":
    main()
