"""Peer-aggregator comparison: the same FOA update (tethers, abstention, agreement) with the geometric median replaced by
Krum, the coordinate-wise median, a trimmed mean, a plain mean and an FLTrust-style trust-weighted mean (root update =
the device's own proposal). Runs on the grids of the main experiments.

    OMP_NUM_THREADS=1 FOA_FLOOR=1 python3 aggr_run.py E6 E3 --dev      # development seeds 0, 1 (design only)
    OMP_NUM_THREADS=1 FOA_FLOOR=1 python3 aggr_run.py E6 E3            # held-out seeds 2 to 11

Writes results_aggr/<exp>_aggr[_dev].pkl and .csv (rows of the six rules only; the main result files are not touched).
"""
import argparse, csv, multiprocessing as mp, os, pickle, time
import experiments as E

POL = ["foa", "foa_cwmed", "foa_krum", "foa_trim", "foa_fltrust", "foa_mean"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_aggr")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exps", nargs="+")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--dev", action="store_true", help="development seeds 0 and 1")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.dev:
        E.SEED0 = 0
    n = 2 if a.dev else 10
    for name in E.data.available():
        E.data.raw(name)
    E.space()
    for e in a.exps:
        tasks = [dict(t, policies=list(POL), traces=False) for t in E.grid(e, n) if e != "E6" or t.get("tags", {}).get("kind") == "byzantine"]
        t0, rows = time.time(), []
        with mp.get_context("fork").Pool(a.jobs) as pool:
            for k, rs in enumerate(pool.imap_unordered(E.run_task, tasks, chunksize=1)):
                rows += rs
                if (k + 1) % max(1, len(tasks) // 10) == 0:
                    print(f"{e}: {k + 1}/{len(tasks)} tasks, {time.time() - t0:.0f}s", flush=True)
        tag = "_aggr_dev" if a.dev else "_aggr"
        pickle.dump(rows, open(os.path.join(OUT, f"{e}{tag}.pkl"), "wb"))
        keys = []
        for r, _ in rows:
            keys += [k for k in r if k not in keys]
        with open(os.path.join(OUT, f"{e}{tag}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
            for r, _ in rows:
                w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})
        print(f"{e}: {len(tasks)} tasks, {len(rows)} runs in {time.time() - t0:.0f}s", flush=True)
    print("AGGRDONE", flush=True)


if __name__ == "__main__":
    main()
