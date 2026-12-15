"""Pre-pilot planning only. Never launches agents or reads confirmatory outcomes."""
import argparse
import functools
import json
import math
import random
from statistics import mean, stdev
import stats

SEED = 20261123


def gamma_cdf(x, a):
    if x <= 0:
        return 0.0
    term = total = 1 / a
    for k in range(1, 10000):
        term *= x / (a+k)
        total += term
        if term < total * 1e-15:
            return min(1.0, total * math.exp(-x + a*math.log(x)-math.lgamma(a)))
    raise ArithmeticError("gamma series did not converge")


def chi2_ppf(p, df):
    lo, hi = 0.0, float(df)
    while gamma_cdf(hi/2, df/2) < p:
        hi *= 2
    for _ in range(100):
        mid = (lo+hi)/2
        if gamma_cdf(mid/2, df/2) < p:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def sd_upper(pilot):
    if len(pilot) < 2 or any(not math.isfinite(x) for x in pilot):
        raise ValueError("at least two finite pilot log ratios required")
    return stdev(pilot) * math.sqrt((len(pilot)-1)/chi2_ppf(0.05, len(pilot)-1))


def primary(pilot, ns=range(30, 101), trials=1000, resamples=10000, seed=SEED,
            planning_sd=None, planning_sd_source=None):
    """Normal planning plus variance-matched heavy-tail and skew sensitivity.

    N selection uses only normal BCa improvement power. Sensitivities never
    replace it. A finite search without 80% power reports required N > max N.
    """
    if trials < 1 or resamples < 2:
        raise ValueError("positive trials and at least two resamples required")
    sigma = sd_upper(pilot)
    observed_sd = stdev(pilot)
    if planning_sd is None:
        if planning_sd_source is not None:
            raise ValueError("planning SD source requires an explicit planning SD")
        selected_sd = observed_sd
        selected_source = "observed pilot sample SD"
    else:
        if not math.isfinite(planning_sd) or planning_sd <= 0 or planning_sd < observed_sd:
            raise ValueError("planning SD must be finite, positive, and at least the observed SD")
        if not isinstance(planning_sd_source, str) or not planning_sd_source.strip():
            raise ValueError("explicit planning SD requires a nonempty source")
        selected_sd = planning_sd
        selected_source = planning_sd_source
        # The explicit raw SD changes no observations or original pilot degrees of freedom.
        sigma = selected_sd * math.sqrt((len(pilot)-1)/chi2_ppf(0.05, len(pilot)-1))
    if sigma <= 0:
        raise ValueError("degenerate pilot SD: planning fails, no fabricated N")
    rows = []
    ns = list(ns)
    for shape in ("normal", "student_t5", "centered_exponential"):
        for n in ns:
            rng = random.Random(f"{seed}:{shape}:{n}")
            counts = dict(bca_improvement=0, t_improvement=0, point_target=0,
                          bca_joint=0, t_joint=0, bca_degenerate=0)
            for trial in range(trials):
                def draw():
                    if shape == "normal":
                        return rng.gauss(0, 1)
                    if shape == "student_t5":
                        return rng.gauss(0, 1)/math.sqrt(rng.gammavariate(2.5, 2)/5)*math.sqrt(3/5)
                    return rng.expovariate(1)-1
                d = [math.log(0.8)+sigma*draw() for _ in range(n)]
                ci = stats.bca_ci(d, resamples=resamples, seed=seed+trial)
                tc = stats.paired_t(d)
                valid = ci['lo'] < ci['hi'] and all(math.isfinite(ci[x]) for x in ('lo', 'hi'))
                bi, ti = valid and ci['hi'] < 0, tc['hi'] < 0
                target = mean(d) <= math.log(0.8)
                for key, flag in (("bca_improvement", bi), ("t_improvement", ti),
                                  ("point_target", target), ("bca_joint", bi and target),
                                  ("t_joint", ti and target), ("bca_degenerate", not valid)):
                    counts[key] += int(flag)
            rows.append(dict(shape=shape, n=n, trials=trials,
                             **{k: v/trials for k,v in counts.items()},
                             mc_se_max=0.5/math.sqrt(trials)))
    return primary_result(pilot, ns, trials, resamples, seed, observed_sd, selected_sd,
                          selected_source, sigma, rows)


def primary_result(pilot, ns, trials, resamples, seed, observed_sd, selected_sd,
                   selected_source, sigma, rows):
    """Shared result and registered N selection for serial and parallel execution."""
    passing = [r['n'] for r in rows if r['shape']=='normal' and r['bca_improvement']>=0.8]
    required = min(passing) if passing else None
    return dict(kind="synthetic-planning-not-benchmark", seed=seed, pilot_n=len(pilot),
                validation_only=not (ns == list(range(30, 101)) and trials == 1000
                                     and resamples == 10000 and len(pilot) == 10 and seed == SEED),
                simulation_parameters=dict(ns=ns, trials=trials, resamples=resamples,
                                           pilot_n=len(pilot)),
                pilot_sd=observed_sd, planning_sd=selected_sd,
                planning_sd_source=selected_source, sd_upper95=sigma, resamples=resamples,
                required_n=required, required_n_exceeds_search=None if required else max(ns),
                selected_n=min(50,max(30,required)) if required else 50,
                target_claim="UNPROVEN" if required is None or required>50 else "power-planned-only",
                rows=rows)


@functools.lru_cache(maxsize=None)
def rejection_cutoff(n, margin=-0.05, alpha=0.025):
    # The tail is monotone in the observed integer statistic.
    lo, hi = -n, n+1
    while hi-lo > 1:
        mid = (lo+hi)//2
        if (stats.paired_tail(n, mid, margin) <= alpha
                and stats.paired_bounds(max(mid, 0), max(-mid, 0),
                                        n-abs(mid), 0, alpha=alpha)[0] > margin):
            hi = mid
        else:
            lo = mid
    return hi


def correctness(ns=range(30, 501), trials=10000, seed=SEED):
    rows = []
    for discordance, delta in ((0.02, 0.0), (0.10, 0.0), (0.30, 0.0),
                               (0.10, -0.025), (0.10, 0.025), (0.30, 0.05)):
        scenario = []
        for n in ns:
            cutoff = rejection_cutoff(n)
            p, q = (discordance+delta)/2, (discordance-delta)/2
            # Exact power by the trinomial law also validates the Monte Carlo.
            dist = stats._sum_distribution(n,p,q)[-1]
            exact = sum(dist[max(0,n+cutoff):])
            rng = random.Random(f"{seed}:correctness:{discordance}:{delta}:{n}")
            hits = 0
            for _ in range(trials):
                observed = 0
                for _ in range(n):
                    u = rng.random()
                    observed += 1 if u<p else -1 if u<p+q else 0
                hits += observed>=cutoff
            scenario.append(dict(n=n, exact_power=exact, simulated_power=hits/trials,
                                 trials=trials, mc_se_max=0.5/math.sqrt(trials), cutoff=cutoff))
        passing = [r['n'] for r in scenario if r['exact_power']>=0.8]
        rows.append(dict(discordance=discordance, true_delta=delta, rows=scenario,
                         required_n=min(passing) if passing else None,
                         required_n_exceeds_search=None if passing else max(ns)))
    return dict(kind="synthetic-correctness-planning", seed=seed, alpha=0.025,
                margin=-0.05, target_power=0.8, scenarios=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("primary", "correctness"))
    parser.add_argument("--pilot", help="JSON array of pilot paired log ratios, primary only")
    parser.add_argument("--ns", help="comma-separated N values; default every N 30..100 primary, 30..500 correctness")
    parser.add_argument("--trials", type=int, default=1000)
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--planning-sd", type=float, help="conservative raw pilot SD, primary only")
    parser.add_argument("--planning-sd-source", help="traceable source for explicit planning SD")
    args = parser.parse_args()
    if args.mode != "primary" and (args.planning_sd is not None or args.planning_sd_source is not None):
        parser.error("planning SD options are primary only")
    ns = [int(n) for n in args.ns.split(',')] if args.ns else list(range(30, 101 if args.mode=='primary' else 501))
    if not ns or min(ns)<2 or ns != sorted(set(ns)):
        parser.error('N values must be unique, increasing, and at least 2')
    if args.mode == 'primary':
        if not args.pilot:
            parser.error("primary requires --pilot")
        with open(args.pilot) as f:
            pilot = json.load(f)
        result = primary(pilot, ns, args.trials, args.resamples,
                         planning_sd=args.planning_sd, planning_sd_source=args.planning_sd_source)
    else:
        result = correctness(ns, args.trials)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
