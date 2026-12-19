"""Paired estimates with caller-defined outcome clocks, units and contrasts."""
import numpy as np
from scipy.optimize import brentq
from scipy.special import expit, logit
from scipy.stats import t
from sklearn.metrics import average_precision_score, roc_auc_score


def _score(p, n=None):
    v = np.asarray(p, float)
    if v.ndim != 1 or not v.size or (n is not None and v.size != n) or not ((v >= 0) & (v <= 1)).all():
        raise ValueError("Expected aligned finite probabilities")
    return v


def _target(y, n=None):
    v = _score(y, n)
    if not np.isin(v, [0, 1]).all():
        raise ValueError("Binary observed labels required")
    return v


def metrics(y, p):
    """Offset intercept and free-slope regression are separate diagnostics."""
    y = _target(y)
    p = _score(p, len(y))
    result = dict(n=len(y), positives=int(y.sum()), mean=float(p.mean()),
                  brier=float(np.mean((p-y)**2)), auc=None, ap=None, offset=None, slope=None)
    if y.min() == y.max():
        return result
    result.update(auc=float(roc_auc_score(y, p)), ap=float(average_precision_score(y, p)))
    if np.all((p > 0) & (p < 1)):
        x = logit(p)
        result["offset"] = float(brentq(lambda c: expit(c+x).mean()-y.mean(),
                                        -40-x.max(), 40-x.min()))
        if x[y == 1].min() < x[y == 0].max() and x[y == 0].min() < x[y == 1].max():
            result["slope"] = _profile_slope(y, x)
    return result


def _profile_slope(y, x):
    """Solve the free-intercept logistic score equations on standardized logits."""
    scale = x.std()
    z = (x-x.mean())/scale
    prevalence = y.mean()

    def score(slope):
        eta = slope*z
        intercept = brentq(lambda b: expit(eta+b).mean()-prevalence,
                           -40-eta.max(), 40-eta.min())
        return float(z@(expit(eta+intercept)-y))

    # Overlap was checked in metrics. Expand the bracket without clipping the fit.
    radius = 1.
    for _ in range(48):
        if score(-radius) <= 0 <= score(radius):
            value = brentq(score, -radius, radius)
            if abs(score(value)) <= len(y)*1e-9 and np.isfinite(value/scale):
                return float(value/scale)
            return None
        radius *= 2
    return None


def reliability(y, p, edges):
    y = _target(y)
    p = _score(p, len(y))
    edges = _score(edges)
    if edges[0] != 0 or edges[-1] != 1 or np.any(np.diff(edges) <= 0):
        raise ValueError("Need strictly increasing edges spanning the unit interval")
    group = np.searchsorted(edges[1:-1], p, side="right")
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        mask = group == i
        yield dict(lower=float(a), upper=float(b), n=int(mask.sum()),
                   observed=float(y[mask].mean()) if mask.any() else None,
                   predicted=float(p[mask].mean()) if mask.any() else None)


def _ids(group, n):
    ids = list(group)
    if len(ids) != n or any(not isinstance(x, (str, int, np.integer)) or not str(x).strip() for x in ids):
        raise ValueError("Supply complete string or integer cluster IDs")
    keys = {}
    return np.array([keys.setdefault(x, len(keys)) for x in ids])


def _alpha(confidence):
    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence")
    return (1-confidence)/2


def cluster_mean(differences, group, second=None, confidence=.95):
    """One- or two-way sandwich for a row mean with finite-group correction."""
    d = np.asarray(differences, float)
    if d.ndim != 1 or not d.size or not np.isfinite(d).all():
        raise ValueError("Nonempty finite differences required")
    n, estimate = len(d), d.mean()
    a = _ids(group, n)

    def component(ids):
        u = np.bincount(ids, weights=(d-estimate)/n)
        if len(u) < 2:
            raise ValueError("Too few clusters")
        return len(u)/(len(u)-1)*(u@u)

    variance = component(a)
    df = int(a.max())
    if second is not None:
        b = _ids(second, n)
        joint = np.unique(np.column_stack([a, b]), axis=0, return_inverse=True)[1].ravel()
        variance += component(b)-component(joint)
        df = min(df, int(b.max()))
    if variance < 0:
        raise ValueError("Negative sandwich variance")
    half = float(t.isf(_alpha(confidence), df)*np.sqrt(variance))
    return dict(estimate=float(estimate), lower=float(estimate-half), upper=float(estimate+half),
                df=df, se=float(np.sqrt(variance)))


def paired_bootstrap(y, a, b, clusters, *, draws, seed, metric="brier", confidence=.95):
    """First minus second, paired percentile bootstrap conditional on fixed predictions."""
    y = _target(y)
    a, b = _score(a, len(y)), _score(b, len(y))
    g = _ids(clusters, len(y))
    size = int(g.max())+1
    if size < 2 or draws < 2 or metric not in ("auc", "ap", "brier"):
        raise ValueError("Check clusters, draws and metric")
    rng = np.random.default_rng(seed)
    alpha = _alpha(confidence)
    d = (a-y)**2-(b-y)**2

    def delta(w):
        if metric == "brier":
            return float(np.average(d, weights=w))
        if len(np.unique(y[w > 0])) < 2:
            return None
        f = roc_auc_score if metric == "auc" else average_precision_score
        return float(f(y, a, sample_weight=w)-f(y, b, sample_weight=w))

    samples = []
    for _ in range(draws):
        weights = np.bincount(rng.integers(size, size=size), minlength=size)
        value = delta(weights[g])
        if value is not None:
            samples.append(value)
    limits = np.quantile(samples, [alpha, 1-alpha]).tolist() if samples else [None, None]
    return dict(estimate=delta(np.ones(len(y))), lower=limits[0], upper=limits[1],
                valid=len(samples), invalid=draws-len(samples))


def logical_bounds(y, probabilities, weights):
    """Sharp additive bounds with one common binary label per unresolved row (NaN)."""
    y = np.asarray(y, float)
    p = np.asarray(probabilities, float)
    w = np.asarray(weights, float)
    if p.ndim != 2 or y.shape != (len(p),) or w.shape != (p.shape[1],) or not np.isfinite(w).all():
        raise ValueError("Check contrast dimensions")
    _score(p.ravel())
    _target(np.nan_to_num(y, nan=0))
    low, high = [((p-np.nan_to_num(y, nan=i)[:, None])**2)@w for i in (0, 1)]
    return float(np.minimum(low, high).mean()), float(np.maximum(low, high).mean())


def switch_contributions(a, b, old, new):
    """Change in per-row Brier difference for fixed predictions."""
    a = _score(a)
    return 2*(_score(b, len(a))-a)*(_target(new, len(a))-_target(old, len(a)))


def select(p, count):
    """Retrospective exact budget with fractional weights across cutoff ties."""
    p = _score(p)
    if not isinstance(count, (int, np.integer)) or not 0 <= count <= len(p):
        raise ValueError("Invalid count")
    if count == 0:
        return np.zeros_like(p)
    cutoff = np.partition(p, -count)[-count]
    above, tied = p > cutoff, p == cutoff
    return above.astype(float)+tied*((count-above.sum())/tied.sum())


def exchange(y, first, second, count):
    """Positive overlap under common tie ordering, second relative to first."""
    y = _target(y)
    a, b = [select(_score(x, len(y)), count) for x in (first, second)]
    return dict(shared=float(y@np.minimum(a, b)), gained=float(y@np.maximum(b-a, 0)),
                lost=float(y@np.maximum(a-b, 0)), net_per_thousand=float(1000*(y@(b-a))/count) if count else None)
