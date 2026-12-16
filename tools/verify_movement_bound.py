"""Fuzz test of Theorem 1 (total movement bound) against the real update rule in experiments/foa/foa_rule.py.

The adversary controls every input the rule receives: all peer proposals (any number of Byzantine peers, including a
majority, changing every cycle), the device's own proposal and its measured agreement. The test checks, over every
window of k cycles, that the centre moves at most (2(B0+B0c) + (B+Bc)k) rho, the log-spread at most
2(B0s+B0cs) + (Bs+Bcs)k, and that the spread widens at most 2 B0s + Bs k.

    python tools/verify_movement_bound.py
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "foa"))
from foa_rule import FoaState, foa_step
from fleet import Policy

D = 16
rho = 1.0
pol = Policy(name="foa", s_floor=1.0)
EPS = 1e-9


def run(seed, T=400):
    rng = np.random.default_rng(seed)
    st = FoaState(D)
    mu = np.zeros(D); ls = 0.0
    mus, lss = [mu.copy()], [ls]
    mode = rng.integers(0, 4)
    drift = rng.normal(size=D); drift /= np.linalg.norm(drift)
    for t in range(T):
        K = int(rng.integers(0, 8))
        scale = 10 ** rng.uniform(-3, 2)
        if mode == 0:     # random peers, huge or tiny
            P = rng.normal(size=(K, D)) * scale
        elif mode == 1:   # colluding peers all pushing one fixed direction (a Byzantine majority)
            P = np.tile(drift * scale, (K, 1))
        elif mode == 2:   # collusion that flips direction to defeat any smoothing
            P = np.tile(drift * scale * (1 if (t // 17) % 2 == 0 else -1), (K, 1))
        else:             # peers agree with the device's own push and both push at the budget rate
            P = np.tile(drift * 0.2, (K, 1))
        Ps = rng.normal(size=K) * scale * rng.choice([-1.0, 1.0])
        dmu = drift * scale * rng.uniform(0, 1) * (1 if rng.random() < 0.8 else -1)
        dls = float(rng.normal() * scale)
        along = float(abs(rng.normal()) * scale * 10)      # the device's own measured agreement, adversarial
        dm, dd = foa_step(st, pol, rho, t, dmu, dls, P, Ps, own_along=along)
        mu = mu + dm; ls = ls + dd
        mus.append(mu.copy()); lss.append(ls)
    return np.array(mus), np.array(lss)


def check(seed):
    mus, lss = run(seed)
    T = len(mus)
    Wc = 2 * (pol.B0 + pol.B0c); Rc = pol.B + pol.Bc
    Ws = 2 * (pol.B0s + pol.B0cs); Rs = pol.Bs + pol.Bcs
    worst = [0.0, 0.0, 0.0]
    for k in (1, 2, 5, 10, 25, 50, 100, 200, 399):
        d = np.linalg.norm(mus[k:] - mus[:-k], axis=1)
        s = lss[k:] - lss[:-k]
        worst[0] = max(worst[0], float((d - (Wc + Rc * k)).max()))
        worst[1] = max(worst[1], float((np.abs(s) - (Ws + Rs * k)).max()))
        worst[2] = max(worst[2], float((s - (2 * pol.B0s + pol.Bs * k)).max()))   # widening only
    return worst


if __name__ == "__main__":
    n = 400
    w = np.array([check(s) for s in range(n)])
    print(f"{n} adversarial runs of 400 cycles: largest excess over the bound")
    print(f"  centre movement   {w[:,0].max():+.4f} (must be <= 0)")
    print(f"  spread movement   {w[:,1].max():+.4f} (must be <= 0)")
    print(f"  spread widening   {w[:,2].max():+.4f} (must be <= 0)")
    ok = (w.max(axis=0) <= EPS).all()
    print("bound holds" if ok else "BOUND VIOLATED")
    sys.exit(0 if ok else 1)
