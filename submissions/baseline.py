import numpy as np


def categorize(mc_scores, mc_labels, mc_weights, data_scores):
    """Baseline: average the K scores; the cut is the MC 90th percentile of that average.
    The cut is determined on MC and applied to data. One category; the rest is discarded."""
    cut = np.quantile(mc_scores.mean(axis=1), 0.9)
    return np.where(data_scores.mean(axis=1) >= cut, 0, -1)
