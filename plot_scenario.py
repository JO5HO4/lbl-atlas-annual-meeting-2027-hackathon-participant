"""Plot one MC / data pair: how do the score distributions look, and how do MC and data differ?

  python plot_scenario.py dev_00                       # -> plots/dev_00.png
  python plot_scenario.py test_03                      # test data has no labels: unlabelled data only
  python plot_scenario.py dev_00 --submission submissions/baseline.py
  python plot_scenario.py --all                        # every pair in data/manifest.json
  python plot_scenario.py dev_00 --show                # open an interactive window

Panels: each score's distribution, the scores two at a time (and all three in 3D when there are
three; with --show you can rotate it). Needs numpy and matplotlib. MC is weighted to its nominal yields; data are raw event counts
(unit weight), so MC and data are directly comparable bin by bin.
With --submission on a dev pair, the last panel shows signal and background per category on the data,
with each category's Z and the total.
"""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np

from evaluate import MIN_B, MIN_RAW_B, category_z2, z_total

ROOT = Path(__file__).resolve().parent
BINS = 40


def load(name):
    split = name.split("_")[0]
    mc = np.load(ROOT / f"data/{split}/{name}_mc.npz")
    d = np.load(ROOT / f"data/{split}/{name}_data.npz")
    return split, dict(mc), dict(d)


def hist_panel(ax, edges, mc_s, mc_b, data, d_s=None, d_b=None, xlabel=""):
    """mc_* = (values, weights); data = values; d_s/d_b = optional data truth values."""
    ctr = 0.5 * (edges[1:] + edges[:-1])
    ax.hist(mc_b[0], edges, weights=mc_b[1], histtype="step", color="tab:blue", lw=1.5, label="MC background")
    ax.hist(mc_s[0], edges, weights=mc_s[1], histtype="step", color="tab:red", lw=1.5, label="MC signal")
    n, _ = np.histogram(data, edges)
    ax.errorbar(ctr, n, yerr=np.sqrt(n), fmt="k.", ms=4, label="data")
    if d_b is not None:
        ax.hist(d_b, edges, histtype="step", color="tab:blue", ls=":", lw=1.5, label="data background (truth)")
        ax.hist(d_s, edges, histtype="step", color="tab:red", ls=":", lw=1.5, label="data signal (truth)")
    ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("events")


def plot(name, submission=None, show=False):
    import matplotlib
    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    split, mc, d = load(name)
    K = mc["scores"].shape[1]
    x, y, w = mc["scores"].astype(float), mc["label"].astype(int), mc["weight"].astype(float)
    xd = d["scores"].astype(float)
    truth = "label" in d
    dy = d["label"].astype(int) if truth else None
    sig, bkg = y == 1, y == 0

    # panels: one histogram per score, a scatter per pair of scores, a 3D view for K = 3,
    # and the submission's categories if one is given; three per row
    pairs = [(i, j) for i in range(K) for j in range(i + 1, K)]
    n_panels = K + len(pairs) + (K == 3) + (submission is not None)
    ncols = min(3, n_panels)
    nrows = -(-n_panels // ncols)
    fig = plt.figure(figsize=(max(4.4 * ncols, 9.0), 4.0 * nrows))  # wide enough for the title
    slots = iter(range(1, nrows * ncols + 1))

    # each score dimension
    edges = np.linspace(0, 1, BINS + 1)
    for k in range(K):
        ax = fig.add_subplot(nrows, ncols, next(slots))
        hist_panel(ax, edges, (x[sig, k], w[sig]), (x[bkg, k], w[bkg]), xd[:, k],
                   xd[dy == 1, k] if truth else None, xd[dy == 0, k] if truth else None, f"score {k}")
        ax.set_title(f"score dimension {k}")
        if k == 0:
            ax.legend(fontsize=7)

    # pairs of scores, and all three in 3D: the same random subsample of each sample
    rng = np.random.default_rng(0)
    pick = lambda m, n: np.where(m)[0][rng.permutation(int(m.sum()))[:n]]
    N_B, N_S, N_D = 2000, 1000, 1500  # same number of points whatever the yields: shapes only
    samples = ((x[pick(bkg, N_B)], dict(c="tab:blue", label="MC background")),
               (x[pick(sig, N_S)], dict(c="tab:red", label="MC signal")),
               (xd[pick(np.ones(len(xd), bool), N_D)], dict(c="k", marker="x", label="data")))
    sample_note = f"random {N_B} bkg / {N_S} sig / {N_D} data events:\nshapes only, not to scale (see the histograms)"
    for n, (i, j) in enumerate(pairs):
        ax = fig.add_subplot(nrows, ncols, next(slots))
        for pts, style in samples:
            ax.scatter(pts[:, i], pts[:, j], s=3, alpha=0.3, **style)
        ax.set_xlim(0, 1), ax.set_ylim(0, 1)
        ax.set_xlabel(f"score {i}")
        ax.set_ylabel(f"score {j}")
        ax.set_title(f"scores {i} and {j} (random sample)")
        if n == 0:
            ax.legend(fontsize=7, markerscale=3, title=sample_note, title_fontsize=7)
    if K == 3:
        ax = fig.add_subplot(nrows, ncols, next(slots), projection="3d")
        for pts, style in samples:
            ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=2, alpha=0.3, **style)
        ax.set_xlabel("score 0", labelpad=2), ax.set_ylabel("score 1", labelpad=2)
        ax.set_zlabel("score 2", labelpad=2)
        ax.tick_params(labelsize=7)
        try:
            ax.set_box_aspect(None, zoom=0.82)  # keep the axis labels inside the panel
        except TypeError:  # matplotlib < 3.6
            pass
        ax.set_title("all three scores (random sample" + (", drag to rotate)" if show else ")"))

    # categories of a submission, if given (Z per category needs the labels: dev pairs)
    cat = None
    if submission:
        spec = importlib.util.spec_from_file_location("submission", submission)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cat = np.asarray(mod.categorize(x, y, w, xd)).astype(int)
    if cat is not None:
        ax = fig.add_subplot(nrows, ncols, next(slots))
    if cat is not None and truth:
        dw = d["weight"].astype(float)
        cs = [c for c in np.unique(cat) if c >= 0]
        zs, s_n, b_n, valid = [], [], [], []
        for c in cs:
            m = cat == c
            sm, bm = m & (dy == 1), m & (dy == 0)
            s, b = dw[sm].sum(), dw[bm].sum()
            # same validity floor as the real metric (evaluate.z_total): failing categories score 0
            v = b >= MIN_B and bm.sum() >= MIN_RAW_B and s > 0
            s_n.append(s), b_n.append(b), valid.append(v)
            zs.append(float(np.sqrt(category_z2(s, b))) if v else 0.0)  # as it enters z_total
        pos = np.arange(len(cs))
        bc = ["tab:blue" if v else "lightgray" for v in valid]
        sc = ["tab:red" if v else "darkgray" for v in valid]
        ax.bar(pos - 0.2, b_n, 0.4, color=bc, label="background")
        ax.bar(pos + 0.2, s_n, 0.4, color=sc, label="signal")
        ax.set_yscale("log")
        ax.set_xticks(pos)
        ax.set_xticklabels([f"{c}\nZ={z:.1f}" + ("" if v else "\n(fails floor)")
                            for c, z, v in zip(cs, zs, valid)], fontsize=7)
        ax.set_ylabel("data events")
        ax.set_title(f"categories on data (total Z = {z_total(cat, dy, dw):.2f})")
        from matplotlib.patches import Patch  # fixed legend colours (bars may be grey)
        ax.legend(handles=[Patch(color="tab:blue", label="background"), Patch(color="tab:red", label="signal")],
                  fontsize=7)
        if not all(valid):
            ax.text(0.02, 0.02, f"grey: fewer than {MIN_RAW_B} background events, scores 0",
                    transform=ax.transAxes, fontsize=7, color="gray")
    elif cat is not None:
        cs = [c for c in np.unique(cat) if c >= 0]
        ax.bar(range(len(cs)), [(cat == c).sum() for c in cs], color="gray")
        ax.set_xticks(range(len(cs)))
        ax.set_xticklabels([str(c) for c in cs], fontsize=7)
        ax.set_yscale("log")
        ax.set_title("data events per category (no labels for test)")

    # yields in the title
    s_mc, b_mc = w[sig].sum(), w[bkg].sum()
    txt = f"{name}: K={K}   MC yields S={s_mc:.0f}, B={b_mc:.0f}   data events N={len(xd)}"
    if truth:
        txt += f"   (data truth S={int((dy == 1).sum())}, B={int((dy == 0).sum())})"
    fig.suptitle(txt, fontsize=11)
    fig.tight_layout()
    if show:
        plt.show()
    else:
        out = ROOT / "plots"
        out.mkdir(exist_ok=True)
        path = out / f"{name}{'_' + Path(submission).stem if submission else ''}.png"
        fig.savefig(path, dpi=110)
        print("wrote", path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?")
    ap.add_argument("--submission")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    if args.all:
        m = json.loads((ROOT / "data/manifest.json").read_text())
        for n in m["dev"] + m["test"]:
            plot(n, args.submission)
    elif args.name:
        plot(args.name, args.submission, args.show)
    else:
        ap.error("give a scenario name (e.g. dev_00) or --all")


if __name__ == "__main__":
    main()
