"""
Robust aggregation and budget primitives. Kept tiny and dependency-free so the same arithmetic
can be mirrored line by line in the ESP32 C implementation (firmware/foa_core.c).
"""
import numpy as np


def geometric_median(X, iters=10, eps=1e-9):
    """Weiszfeld iterations from the coordinate-wise median. Breakdown point 1/2: fewer than half
    the inputs, however extreme, cannot move it arbitrarily far (Lopuhaa and Rousseeuw 1991)."""
    X = np.asarray(X, dtype=np.float64)
    if len(X) == 1:
        return X[0].copy()
    y = np.median(X, axis=0)
    for _ in range(iters):
        d = np.linalg.norm(X - y, axis=1)
        w = 1.0 / np.maximum(d, eps)
        y_new = (w[:, None] * X).sum(0) / w.sum()
        if np.linalg.norm(y_new - y) < 1e-12:
            break
        y = y_new
    return y


def krum(X, f=None):
    """Krum (Blanchard et al., NeurIPS 2017): the input whose summed squared distance to its n - f - 2 nearest
    neighbours is smallest. f defaults to the largest number of Byzantine inputs Krum tolerates, (n - 3) // 2."""
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    if n <= 2:
        return np.median(X, axis=0)
    f = max(0, (n - 3) // 2) if f is None else f
    k = max(1, n - f - 2)
    D = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2) ** 2
    scores = [np.sort(np.delete(D[i], i))[:k].sum() for i in range(n)]
    return X[int(np.argmin(scores))].copy()


def trimmed_mean(X, beta=0.25):
    """Coordinate-wise trimmed mean (Yin et al., ICML 2018): drop the beta fraction (at least one when n >= 3)
    from each end of every coordinate, average the rest."""
    X = np.sort(np.asarray(X, dtype=np.float64), axis=0)
    n = len(X)
    t = min((n - 1) // 2, max(1 if n >= 3 else 0, int(np.floor(beta * n))))
    return X[t:n - t].mean(axis=0)


def fltrust(X, root):
    """FLTrust-style aggregation (Cao et al., NDSS 2021). The root update is the device's own proposal (the
    analogue of the server's update on its clean root data): each peer shift gets trust ReLU(cos(shift, root)),
    is rescaled to the root's norm, and the trust-weighted mean is returned (zero if no peer is trusted)."""
    X = np.asarray(X, dtype=np.float64)
    root = np.asarray(root, dtype=np.float64)
    nr = float(np.linalg.norm(root))
    if nr <= 0:
        return np.zeros(X.shape[1])
    nx = np.maximum(np.linalg.norm(X, axis=1), 1e-12)
    ts = np.maximum((X @ root) / (nx * nr), 0.0)
    if ts.sum() <= 0:
        return np.zeros(X.shape[1])
    return (ts[:, None] * (X * (nr / nx)[:, None])).sum(0) / ts.sum()


def aggregate(X, how, root=None):
    if how == "gm":
        return geometric_median(X)
    if how == "krum":
        return krum(X)
    if how == "trimmed":
        return trimmed_mean(X)
    if how == "fltrust":
        return fltrust(X, root if root is not None else np.zeros(np.asarray(X).shape[1]))
    if how == "mean":
        return np.mean(X, axis=0)
    if how == "cwmed":
        return np.median(X, axis=0)
    raise ValueError(how)


def project_ball(v, radius):
    """Closest point to v with norm <= radius."""
    n = np.linalg.norm(v)
    return v if n <= radius else v * (radius / n)


def minsker_constant(alpha):
    """C_alpha from Minsker (2015, Lemma 2.1): if at least (1 - alpha) of the points lie within r
    of z, the geometric median lies within C_alpha * r of z. Valid for alpha < 1/2."""
    if alpha >= 0.5:
        return np.inf
    return (1.0 - alpha) * np.sqrt(1.0 / (1.0 - 2.0 * alpha))
