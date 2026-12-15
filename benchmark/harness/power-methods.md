# Executable pre-pilot statistics

These procedures implement PRD 8.4. All constants are design decisions. This
artifact is executable planning code, not an experiment result or a freeze.
No confirmatory outcome is read. No agent arm is launched.

## Primary planning

`power.py primary --pilot PILOT.json` reads a JSON array of pilot paired log
ratios only. It uses the one-sided 95% normal-theory upper SD limit
`s * sqrt((m-1) / chi2_ppf(0.05,m-1))`. The incomplete gamma series and quantile
bisection use relative series tolerance 1e-15 and 100 bisection iterations.
The normality assumption is explicit. Standardized Student t with five degrees
of freedom and centered exponential sensitivities have the same planning
variance, so tail and skew sensitivity is visible without changing the rule.

The frozen candidate algorithm evaluates every integer N from 30 through 100,
1,000 synthetic samples per N per distribution, 10,000 whole-pair bootstrap
resamples per sample, seed 20261123. The BCa implementation is the same
`stats.bca_ci` used for scoring, including bootstrap order statistic convention.
The BCa upper log-ratio endpoint below zero is the two-sided alpha 0.05
improvement decision. The paired t upper endpoint below zero is reported
separately. Degenerate or nonfinite BCa intervals count as analysis failures,
not successes or substitutions. Both point estimate at least 20% reduction and
joint interval-plus-point decisions are reported separately. A true ratio of
0.80 does not promise 80% power for the joint rule.

Select the first N with estimated normal BCa improvement power at least 0.80,
then apply floor 30 and cap 50. Report every candidate, Monte Carlo maximum
standard error `0.5/sqrt(trials)`, achieved power at 50, and the uncapped required
N. If no N through 100 passes, report required N greater than 100, execute
50 under the later registration, and label the target claim UNPROVEN. A
required N above 50 also labels the target claim UNPROVEN. No later observed
confirmatory effect can change this rule. A dated post-pilot registration owns
the actual N. Pilot SD zero fails planning explicitly.

The CLI permits `--ns`, `--trials`, and `--resamples` for validation only. Reduced
settings are synthetic smoke checks, never an N receipt. A sparse N grid reports
the first passing grid point only, not the smallest integer N. Production
planning uses the defaults, which search each integer candidate. Custom N grids
are prohibited for the production registration receipt. The primary output
automatically labels `validation_only` true unless all defaults are used with
exactly 10 pilot pairs and seed 20261123; it records the complete N grid, trial
count, resample count, and pilot count under `simulation_parameters`. Monte Carlo power near
0.80 has sampling uncertainty; report it without interpreting the cutoff as a
precise guarantee, and do not rerun seeds to cross the selection boundary.

## Paired correctness test and bounds

The four cells collapse to a trinomial difference sum with probabilities
`p10`, `p01`, and `1-p10-p01`. For a candidate difference delta the feasible
nuisance segment is discordance `s in [abs(delta),1]`, with
`p10=(s+delta)/2` and `p01=(s-delta)/2`. For fixed discordance the paired
difference is stochastically increasing in delta. Thus the upper-tail
supremum for the composite null Delta <= delta occurs on its boundary.

`stats.paired_tail` represents the exact enumerated tail as a degree-N
Bernstein polynomial on the complete feasible segment. Each coefficient is
the tail probability of a sum drawn from the two endpoint laws. The
Bernstein convex hull bounds the polynomial globally. Repeated de Casteljau
subdivision prunes a segment only when its upper bound is within 1e-8 of the
best attained value. Both endpoints and all interior maxima are included.
The returned p value is the conservative upper bound, plus a floating point
guard `2e-14*(N+1)`, capped at one. Unlike a grid maximum, this cannot silently
understate a nuisance maximum at the requested numerical tolerance, apart
from floating point arithmetic covered by the guard. No third-party optimizer
or stochastic optimizer is involved.

`stats.paired_bounds` bisects this same test at tail alpha 0.025 to invert the
lower bound, and applies sign reversal to obtain the upper bound. Bound
coordinate tolerance is 1e-6 and endpoints are returned outward. Delta -1 and
+1, all ties, all wins, all losses, no pairs, and cell sign reversal have
explicit behavior. No pairs gives [-1,1], never an informative interval.
`paired_noninferiority` includes those bounds and the raw p value for the
existing score module's Holm family. The default lower bound is the
conservative first-step Holm-compatible 97.5% bound, independently of which
secondary has the smaller p value. Require this lower bound strictly above
-0.05 as well as the Holm-adjusted rejection for a non-inferiority claim.

`power.py correctness` freezes scenarios (discordance, true difference)
(0.02,0), (0.10,0), (0.30,0), (0.10,-0.025), (0.10,0.025), (0.30,0.05).
It obtains the monotone rejection cutoff from that test at alpha 0.025,
requiring both the conservative p value and the numerically inverted lower
bound strictly above -0.05, exactly matching the scoring decision,
then reports both exact trinomial power and seeded Monte Carlo power for
every integer N from 30 through 500. Required N is the first candidate with
exact power at least 0.80, or greater than the search limit. The reported
30 and 50 task powers expose likely lack of power at the margin. Repetitions
never increase the task count and the margin never widens.

## Validation commands

```
python3.12 -m unittest tests/bench_power_test.py tests/bench_harness_test.py
python3.12 benchmark/harness/power.py correctness --ns 30,50 --trials 1000
```

The unit tests compare the global optimizer against independently enumerated
dense small-N laws, including difference boundaries and interior nuisance
maxima; check published chi-square reference quantiles; verify bound inversion
and sign symmetry; and verify reproducibility and separate primary rules.
They use synthetic inputs only and do not consume a pilot. Full primary
planning intentionally costs more than these smoke tests because it executes
the actual 10,000-resample BCa rule for every synthetic sample.
