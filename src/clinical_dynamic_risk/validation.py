"""Checks on prespecified splits and point-in-time inputs."""
import numpy as np
from scipy.special import expit
from .metrics import _ids


def held_out_folds(folds, subjects, sites):
    """Yield integer indices after purging from training all held-out subjects."""
    f = _ids(folds, len(folds))
    subject, site = _ids(subjects, len(f)), _ids(sites, len(f))
    if np.unique(f).size < 2 or len(set(zip(site, f))) != len(set(site)):
        raise ValueError("Require at least two folds and exactly one fold per site")
    for v in np.unique(f):
        test = f == v
        train = ~test & ~np.isin(subject, subject[test])
        if not train.any():
            raise ValueError("Empty training partition")
        yield np.flatnonzero(train), np.flatnonzero(test)


def available(measured, recorded, decision):
    """Finite numeric times on a shared clock. Both gates are inclusive."""
    a, b, c = [np.asarray(z, float) for z in (measured, recorded, decision)]
    if a.shape != b.shape or a.shape != c.shape:
        raise ValueError("Mismatched clocks")
    return np.isfinite(a) & np.isfinite(b) & np.isfinite(c) & (a <= c) & (b <= c)


def _matrix(x):
    arr = np.asarray(x, float)
    if arr.ndim != 2 or not arr.size or not np.isfinite(arr).all():
        raise ValueError("Expected finite design")
    return arr


def transformation(x):
    x = _matrix(x)
    scale = np.std(x, axis=0)
    if (scale == 0).any():
        raise ValueError("Constant feature")
    return {"mean": np.mean(x, axis=0).tolist(), "sd": scale.tolist(), "n": x.shape[0]}


def apply(x, rule):
    x = _matrix(x)
    state = _matrix([rule["mean"], rule["sd"]])
    if state.shape[1] != x.shape[1] or (state[1] <= 0).any():
        raise ValueError("Incompatible transformation")
    return (x-state[0])/state[1]


def probability(x, fit):
    x = _matrix(x)
    weights = np.asarray(fit["coef"], float)
    bias = float(fit["intercept"])
    if (fit["status"] != "ESTIMATED" or weights.shape != (x.shape[1],)
            or not np.isfinite(weights).all() or not np.isfinite(bias)):
        raise ValueError("Incompatible state")
    return expit(np.matmul(x, weights)+bias)
