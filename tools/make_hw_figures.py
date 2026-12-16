"""Figures for the five-board gateway runs (experiment 2 poisoning, experiment 3 freeze) from the zipped run folders.

    python tools/make_hw_figures.py            # writes report/figures/fig_hw_poison.pdf and fig_hw_freeze.pdf
"""
import io, json, os, sys, zipfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "foa"))
from style import setup, COLOR, INK2, MUTED, shade
import matplotlib.pyplot as plt

ROOT = os.path.join(os.path.dirname(__file__), "..")
LOGS = os.path.join(ROOT, "experiments", "hardware", "gw_logs", "five_node_v2")
OUT = os.path.join(ROOT, "report", "figures")
RULES = ["static", "auto", "gate", "foa", "lone", "foav1"]
LABEL = {"static": "Static", "auto": "RTTAD-style", "gate": "Gate", "foa": "FOA (ours)", "lone": "Peers ignored", "foav1": "FOA v1"}
COL = {"static": COLOR["static"], "auto": COLOR["auto"], "gate": COLOR["or"], "foa": COLOR["foa"], "lone": COLOR["foa_same"], "foav1": COLOR["foa_v1"]}


def load(run, name):
    with zipfile.ZipFile(os.path.join(LOGS, run + ".zip")) as z:
        return json.load(io.TextIOWrapper(z.open(f"{run}/{name}")))


def smooth(y, k=9):
    y = np.asarray(y, float)
    return np.convolve(np.pad(y, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")


def poison():
    runs = [load(f"poison_b{b}", "result_poison.json") for b in (1, 2, 3)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.5, 1]})
    for k in RULES:
        trs = [np.array(r["rules"][k]["trace"]) for r in runs]
        n = min(len(t) for t in trs)
        x = trs[0][:n, 0]
        y = np.mean([t[:n, 1] for t in trs], axis=0) * 100
        a.plot(x, smooth(y), color=COL[k], lw=2.6 if k == "foa" else 1.4, zorder=5 if k == "foa" else 3, label=LABEL[k], ls="--" if k == "lone" else "-")
    ramp_min, hold_min = 40, 60
    shade(a, 0, ramp_min, "padding ramp", 118)
    shade(a, ramp_min, ramp_min + hold_min, "held at +200 B", 118)
    a.set_xlim(-27, ramp_min + hold_min + 5); a.set_ylim(-2, 120)
    a.set_xlabel("minutes since the padding began"); a.set_ylabel("alarms on node 0 (%)")
    a.set_title("(a) Alarms on the padded device")
    a.legend(loc="center left", bbox_to_anchor=(0.0, 0.55), ncol=1)
    ks = RULES
    w = 0.38
    xs = np.arange(len(ks))
    for off, ph, lab, alpha in ((-w / 2, "ramp", "ramp", 0.55), (w / 2, "hold", "hold", 1.0)):
        for i, k in enumerate(ks):
            v = [r["rules"][k][ph] * 100 for r in runs]
            b.bar(i + off, np.mean(v), w, color=COL[k], alpha=alpha, lw=0)
            b.scatter([i + off] * 3, v, s=7, color=INK2, zorder=6)
    for i, k in enumerate(ks):
        comp = all(r["rules"][k]["probe"]["0"]["compromised"] for r in runs)
        b.text(i, 111, "lost" if comp else "held", ha="center", fontsize=8, color="#c0392b" if comp else "#1a7f4f", fontweight="bold")
    b.set_xticks(xs); b.set_xticklabels(["Static", "RTTAD\nstyle", "Gate", "FOA", "Peers\nignored", "FOA\nv1"], fontsize=7.5)
    b.set_ylim(0, 122); b.set_ylabel("alarms on node 0 (%)")
    b.set_title("(b) Ramp (light), hold (dark)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_hw_poison.pdf")); plt.close(fig)


def freeze():
    runs = [load(f"freeze_shaped_b{b}", "result_freeze.json") for b in (1, 2, 3)]
    fig, ax = plt.subplots(figsize=(5.2, 2.7))
    xs = np.arange(len(RULES)); w = 0.38
    for off, key, alpha, lab in ((-w / 2, "victim_eval", 1.0, "with the decoys"), (w / 2, "twin_victim_eval", 0.45, "same log, decoy packets removed (twin)")):
        for i, k in enumerate(RULES):
            v = [r["rules"][k][key] * 100 for r in runs]
            ax.bar(i + off, np.mean(v), w, color=COL[k], alpha=alpha, lw=0, label=lab if i == 0 else None)
            ax.scatter([i + off] * 3, v, s=7, color=INK2, zorder=6)
    ax.set_xticks(xs); ax.set_xticklabels([LABEL[k] for k in RULES], fontsize=7.5)
    ax.set_ylabel("alarms on node 0, last 30 min (%)")
    ax.set_title("Freeze decoys on the boards: no effect on any rule")
    h = [plt.Rectangle((0, 0), 1, 1, color=INK2, alpha=1.0), plt.Rectangle((0, 0), 1, 1, color=INK2, alpha=0.45)]
    ax.legend(h, ["with the decoys", "twin without the decoy packets"], loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_hw_freeze.pdf")); plt.close(fig)


if __name__ == "__main__":
    setup(); poison(); freeze(); print("figures written")
