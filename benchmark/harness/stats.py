"""Standard-library statistics for the fleet-mcp benchmark (metrics.md, interval methods).

No third-party dependencies: every interval is recomputable on a bare Python 3.12.
"""
import math
import random
from statistics import NormalDist, mean, stdev

_N = NormalDist()


def _betacf(a, b, x):
    tiny, qab, qap, qam = 1e-300, a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * betainc(df / 2.0, 0.5, x)
    return 1.0 - p if t > 0 else p


def t_ppf(p, df):
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired_t(d, conf=0.95):
    """Paired t on differences d. Returns mean, sd, se, df, t, two-sided p, lo, hi."""
    n = len(d)
    if n < 2:
        raise ValueError("paired t needs at least 2 pairs")
    m, s = mean(d), stdev(d)
    se = s / math.sqrt(n)
    df = n - 1
    if se == 0:
        t = 0.0 if m == 0 else math.copysign(math.inf, m)
        p = 1.0 if m == 0 else 0.0
    else:
        t = m / se
        p = 2 * (1 - t_cdf(abs(t), df))
    q = t_ppf(1 - (1 - conf) / 2, df)
    return {"mean": m, "sd": s, "se": se, "df": df, "t": t, "p": p, "lo": m - q * se, "hi": m + q * se}


def bca_ci(d, conf=0.95, resamples=10000, seed=0):
    """Task-pair BCa bootstrap interval for mean(d). Resamples whole pairs."""
    n = len(d)
    if n < 2:
        raise ValueError("BCa needs at least 2 pairs")
    rng = random.Random(seed)
    theta = mean(d)
    boots = sorted(mean([d[rng.randrange(n)] for _ in range(n)]) for _ in range(resamples))
    below = sum(1 for b in boots if b < theta) + 0.5 * sum(1 for b in boots if b == theta)
    frac = min(max(below / resamples, 1e-12), 1 - 1e-12)
    z0 = _N.inv_cdf(frac)
    jack = [mean(d[:i] + d[i + 1:]) for i in range(n)]
    jm = mean(jack)
    num = sum((jm - j) ** 3 for j in jack)
    den = 6.0 * (sum((jm - j) ** 2 for j in jack) ** 1.5)
    a = num / den if den else 0.0
    alpha = (1 - conf) / 2
    out = []
    for q in (alpha, 1 - alpha):
        z = _N.inv_cdf(q)
        adj = _N.cdf(z0 + (z0 + z) / (1 - a * (z0 + z)))
        idx = min(max(int(math.floor(adj * resamples)), 0), resamples - 1)
        out.append(boots[idx])
    return {"mean": theta, "lo": out[0], "hi": out[1], "resamples": resamples, "seed": seed, "z0": z0, "accel": a}


def log_ratio_summary(with_vals, without_vals, resamples=10000, seed=0):
    """Primary estimand: mean paired log ratio, back-transformed. Needs strictly positive inputs."""
    if len(with_vals) != len(without_vals):
        raise ValueError("unpaired input")
    if any(v <= 0 for v in with_vals) or any(v <= 0 for v in without_vals):
        raise ValueError("log ratio undefined for zero or negative values")
    d = [math.log(a / b) for a, b in zip(with_vals, without_vals)]
    bca = bca_ci(d, resamples=resamples, seed=seed)
    tt = paired_t(d)
    pct = lambda x: 100 * (math.exp(x) - 1)
    red = lambda x: 100 * (1 - math.exp(x))
    return {
        "n": len(d), "mu": bca["mean"],
        "pct_change": pct(bca["mean"]), "reduction_pct": red(bca["mean"]),
        "bca_ci_pct_change": [pct(bca["lo"]), pct(bca["hi"])],
        "bca_ci_reduction_pct": [red(bca["hi"]), red(bca["lo"])],
        "t_ci_pct_change": [pct(tt["lo"]), pct(tt["hi"])],
        "t_ci_reduction_pct": [red(tt["hi"]), red(tt["lo"])],
        "t_p": tt["p"], "bca": bca,
    }


def holm(pvals, alpha=0.05):
    """Holm step-down. pvals: dict name -> raw p. Returns dict name -> (adjusted p, reject)."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out, running, stop = {}, 0.0, False
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        if (m - i) * p > alpha:
            stop = True
        out[k] = (running, not stop)
    return out


def zero_event_upper(n, conf=0.95):
    """One-sided upper bound for zero events in n opportunities: 1 - (1-conf)**(1/n). n=0 uninformative."""
    if n <= 0:
        return None
    return 1 - (1 - conf) ** (1.0 / n)


def exact_binomial_ci(k, n, conf=0.95):
    """Clopper-Pearson two-sided interval."""
    if n <= 0:
        return None
    a = (1 - conf) / 2

    def bin_cdf(x, p):  # P(X <= x)
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2

    lo = 0.0 if k == 0 else solve(lambda p: 1 - bin_cdf(k - 1, p) < a)
    hi = 1.0 if k == n else solve(lambda p: bin_cdf(k, p) > a)
    return [lo, hi]


def paired_noninferiority(b, c, n_both_ok, n_both_bad, margin=-0.05, alpha=0.025, grid=400):
    """Exact unconditional paired-binomial non-inferiority for Delta = P(with ok) - P(control ok).

    b = with ok, control not; c = control ok, with not. Null: Delta <= margin.
    Test statistic: observed with-minus-control proportion (b - c) / n. The p value is the maximum,
    over nuisance parameters on the boundary Delta = margin, of P(stat >= observed). Returns p and
    the observed Delta. The nuisance grid is explicit (design decision: 400 points per axis).
    """
    n = b + c + n_both_ok + n_both_bad
    if n == 0:
        return {"n": 0, "delta": None, "p": None}
    obs = b - c
    best = 0.0
    # cell probs: p10 (with ok only) = u + margin_pos, p01 = u (with Delta = p10 - p01 = margin => p01 = p10 - margin)
    for i in range(grid + 1):
        p10 = i / grid * min(1.0, 1.0 + margin)
        p01 = p10 - margin
        if p01 < 0 or p10 + p01 > 1:
            continue
        # remaining mass split between both-ok and both-bad does not change the statistic's law
        rest = 1 - p10 - p01
        # trinomial over (with-only, control-only, tied) since the statistic depends on b - c only
        tail = 0.0
        for x in range(n + 1):
            for y in range(n - x + 1):
                if x - y >= obs:
                    tail += _trinom(n, x, y, p10, p01, rest)
        best = max(best, tail)
    return {"n": n, "delta": obs / n, "p": min(1.0, best), "margin": margin, "alpha": alpha}


def _trinom(n, x, y, p, q, r):
    z = n - x - y
    if (p == 0 and x) or (q == 0 and y) or (r <= 1e-15 and z):
        return 0.0
    lg = math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(y + 1) - math.lgamma(z + 1)
    t = lg
    if x:
        t += x * math.log(p)
    if y:
        t += y * math.log(q)
    if z:
        t += z * math.log(r)
    return math.exp(t)
