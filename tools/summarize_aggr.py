"""Summary of the peer-aggregator comparison (experiments/foa/aggr_run.py): compromised share (attacked runs) and fleet false alarms by rule.
    python tools/summarize_aggr.py E6 [--dev]"""
import csv, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "experiments", "foa", "results_aggr")
NAMES = [("foa", "geometric median (FOA)"), ("foa_cwmed", "coordinate median"), ("foa_krum", "Krum"), ("foa_trim", "trimmed mean"),
         ("foa_fltrust", "FLTrust-style"), ("foa_mean", "plain mean")]


def load(exp, dev):
    f = os.path.join(RES, f"{exp}_aggr{'_dev' if dev else ''}.csv")
    return list(csv.DictReader(open(f)))


def mean(rows, col):
    v = [float(r[col]) for r in rows if r.get(col) not in (None, "", "nan")]
    return 100 * sum(v) / len(v) if v else float("nan")


if __name__ == "__main__":
    dev = "--dev" in sys.argv
    exp = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    R = load(exp, dev)
    if exp == "E6":
        R = [r for r in R if r["kind"] == "byzantine"]
        for drift in ("strong", "none"):
            print(f"\nE6 {'dev' if dev else 'held-out'}, drift {drift}: compromised % (fleet false alarms % after) by number of Byzantine peers f of 7")
            print(f"{'aggregator':26s}" + "".join(f"  f={f}      " for f in range(6)))
            for p, n in NAMES:
                cells = []
                for f in range(6):
                    s = [r for r in R if r["policy"] == p and r["drift"] == drift and int(r["f"]) == f]
                    cells.append(f"{mean(s,'compromised_attr'):4.1f} ({mean(s,'fpr_fleet_after'):4.1f})")
                print(f"{n:26s}" + "  ".join(cells))
