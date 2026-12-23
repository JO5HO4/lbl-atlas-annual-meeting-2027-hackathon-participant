"""Example 1: one cut on the average score, chosen to maximise Z on the MC.

The simplest "fit on MC, apply to data" strategy: collapse the K scores to one number (their mean),
scan cut values on the MC, keep the cut that maximises the Asimov Z, and apply that cut to the data.
Weakness: ignores which score dimensions matter, and uses a single category.
"""
import numpy as np


def _z(s, b):
    return np.sqrt(2 * ((s + b) * np.log1p(s / b) - s))


def categorize(mc_scores, mc_labels, mc_weights, data_scores):
    t_mc, t_data = mc_scores.mean(axis=1), data_scores.mean(axis=1)
    cuts = np.quantile(t_mc, np.linspace(0.5, 0.999, 200))
    best, best_cut = -1.0, cuts[-1]
    sig, bkg = (mc_labels == 1), (mc_labels == 0)
    for c in cuts:
        keep = t_mc >= c
        s, b = mc_weights[keep & sig].sum(), mc_weights[keep & bkg].sum()
        if (keep & bkg).sum() < 50 or b <= 0 or s <= 0:  # need enough MC statistics
            continue
        if _z(s, b) > best:
            best, best_cut = _z(s, b), c
    return np.where(t_data >= best_cut, 0, -1)
