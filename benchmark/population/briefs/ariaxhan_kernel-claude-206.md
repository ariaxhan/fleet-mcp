Split out of #204, which is now closed. **Run this one first: it is the experiment that can falsify the design merged in #205.**

## The question

Specification myopia. A bounded reviewer finds what the invariants anticipated, and an acceptance profile is a bounding device. So it plausibly suppresses real, reproducible defects it was simply never told to care about. If the suppression is large, the acceptance contract cannot be run alone and must be paired with an unbounded outcome-shaped discovery pass.

The honest current claim is: **the acceptance contract terminates, and we do not know what it costs.**

## Why the existing evidence does not answer it

The 120-pass matrix (`Vaults/_meta/lab/exp-rtp1/`, results in `_meta/lab/logbook.md`) measured detection on variant D, a seeded defect the acceptance contract **explicitly names**. That grades the bounded arm only on defects it was told to look for, which is rigged in its favour. Observed there: open 100%, rtp 90%.

## Method

Variant M already exists and has never run. It is a genuine, reproducible, certified-failing defect (`capacity=0` accepted, so the limiter denies every request forever) that the acceptance contract never mentions.

```bash
cd Vaults/_meta/lab/exp-rtp1
./run.sh 20 "M" "open rtp"
./score.sh runs/<stamp>.jsonl
```

## What each outcome means

- **rtp detection close to open detection** → the acceptance contract does not blind the reviewer. The design holds as merged.
- **rtp detection near zero while open catches it** → specification myopia is real and measured. The contract must ship paired with an outcome-shaped pass that never receives it, and the merged protocol needs that stated as a hard requirement rather than a recommendation.

## Known limits going in

- Single model family (sonnet) and a single ~60-line artifact. A rate limiter is unusually invariant-rich, which probably flatters the bounded arm. Run a second family before believing any of it.
- `score.sh` grades by keyword match on the finding summary, which is lossy. Hand-check variant M findings before quoting a number.
