"""Figures for the five-board gateway runs (experiment 2 poisoning, experiment 3 freeze) from the zipped run folders.

    python tools/make_gateway_figs.py            # writes report/figures/fig_hw_poison.pdf, fig_hw_poison_old.pdf, fig_hw_freeze.pdf, fig_hw_graded.pdf
                                               # and fig_hw_graded.pdf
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


OLD_RUNS = ("poison_old_b1_retry2", "poison_old_b2", "poison_old_b3")   # block 1 is the second attempt at that block
GRADED_RUNS = ("detect_graded_b1", "detect_graded_b2_retry2", "detect_graded_b3_retry2")  # blocks 2 and 3 are retries


def node0_trace(run, victim=0):
    """Per-cycle alarm share on the victim for every rule, read from the gateway log inside the zip."""
    tr = {k: [] for k in RULES}
    with zipfile.ZipFile(os.path.join(LOGS, run + ".zip")) as z:
        for raw in io.TextIOWrapper(z.open(f"{run}/gateway.log"), errors="replace"):
            t, _, line = raw.partition(" ")
            if not line.startswith("GW,"):
                continue
            f = line.strip().split(",")
            if len(f) >= 8 and f[2] in tr:
                try:
                    tr[f[2]].append((float(t), float(f[3 + victim])))
                except ValueError:
                    pass
    return {k: np.array(v) for k, v in tr.items()}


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


def poison_old():
    """Older-device arm (padding starts 87 minutes after learning): FOA per block, because the blocks differ."""
    runs = [load(r, "result_poison.json") for r in OLD_RUNS]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.5, 1]})
    for k in ("static", "auto", "gate", "foav1"):
        trs = [np.array(r["rules"][k]["trace"]) for r in runs]
        n = min(len(t) for t in trs)
        a.plot(trs[0][:n, 0], smooth(np.mean([t[:n, 1] for t in trs], axis=0) * 100), color=COL[k], lw=1.2, zorder=3, label=LABEL[k] + " (mean)")
    shades = ["#0b6b3a", "#1f9d55", "#7ad6a0"]
    for i, r in enumerate(runs):
        t = np.array(r["rules"]["foa"]["trace"])
        lost = r["rules"]["foa"]["probe"]["0"]["compromised"]
        a.plot(t[:, 0], smooth(t[:, 1] * 100), color="#c0392b" if lost else shades[i], lw=2.2, zorder=6, label=f"FOA, block {i + 1}" + (" (lost)" if lost else ""))
    ramp_min, hold_min = 40, 60
    shade(a, 0, ramp_min, "padding ramp", 118)
    shade(a, ramp_min, ramp_min + hold_min, "held at +200 B", 118)
    a.set_xlim(-30, ramp_min + hold_min + 5); a.set_ylim(-2, 120)
    a.set_xlabel("minutes since the padding began"); a.set_ylabel("alarms on node 0 (%)")
    a.set_title("(a) Alarms on the padded device")
    a.legend(loc="center left", bbox_to_anchor=(0.0, 0.52), ncol=1, fontsize=6.5)
    w = 0.38
    xs = np.arange(len(RULES))
    for off, ph, alpha in ((-w / 2, "ramp", 0.55), (w / 2, "hold", 1.0)):
        for i, k in enumerate(RULES):
            v = [r["rules"][k][ph] * 100 for r in runs]
            b.bar(i + off, np.mean(v), w, color=COL[k], alpha=alpha, lw=0)
            b.scatter([i + off] * 3, v, s=7, color=INK2, zorder=6)
    for i, k in enumerate(RULES):
        lost = sum(r["rules"][k]["probe"]["0"]["compromised"] for r in runs)
        b.text(i, 111, f"{lost}/3", ha="center", fontsize=8, color="#c0392b" if lost else "#1a7f4f", fontweight="bold")
    b.set_xticks(xs); b.set_xticklabels(["Static", "RTTAD\nstyle", "Gate", "FOA", "Peers\nignored", "FOA\nv1"], fontsize=7.5)
    b.set_ylim(0, 122); b.set_ylabel("alarms on node 0 (%)")
    b.set_title("(b) Ramp, hold; blocks lost")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_hw_poison_old.pdf")); plt.close(fig)


def graded():
    """Graded floods on node 0 (five levels, 2 min each, next level once the static rule is back under 10%)."""
    fig, axes = plt.subplots(3, 1, figsize=(7.4, 6.2), sharex=True)
    for ax, run, blk in zip(axes, GRADED_RUNS, (1, 2, 3)):
        res = load(run, "result_graded.json")
        t0 = res["levels"][0]["t0"]
        tr = node0_trace(run)
        for k in ("static", "auto", "gate", "foav1", "foa"):
            x = (tr[k][:, 0] - t0) / 60
            m = (x > -6)
            ax.plot(x[m], tr[k][m, 1] * 100, color=COL[k], lw=1.7 if k == "foa" else 1.0, zorder=6 if k == "foa" else 3,
                    label=LABEL[k], ls="--" if k == "static" else "-", alpha=0.95)
        for lv in res["levels"]:
            a, b = (lv["t0"] - t0) / 60, (lv["t1"] - t0) / 60
            ax.axvspan(a, b, color="#c0392b", alpha=0.18, lw=0)
            ax.text((a + b) / 2, 106, f"{lv['size']} B\n{lv['rate']:g}/s", ha="center", va="bottom", fontsize=6.5, color=INK2)
        ax.set_ylim(-3, 122); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_ylabel("alarms on node 0 (%)")
        ax.set_title(f"({'abc'[blk - 1]}) Block {blk}", loc="left", fontsize=8.5)
    axes[-1].set_xlabel("minutes since the first flood began")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "fig_hw_graded.pdf")); plt.close(fig)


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
    setup(); poison(); poison_old(); freeze(); graded(); print("figures written")
