---
name: plot-pair
description: Plot one hackathon MC/data pair (score histograms, 2D and 3D scatters, and optionally a submission's categories with Z per category) and look at the picture. Use to see how the data differ from the MC or what a submission does.
argument-hint: "<pair, e.g. dev_03> [submission file]"
---

1. The pair is the first of `$ARGUMENTS` (e.g. `dev_03`, `test_12`); ask if none is given. A
   submission file, if given second, adds a panel with its categories (Z per category on dev
   pairs only, since test data have no labels).
2. Run `python plot_scenario.py <pair>` (add `--submission <file>`). It writes
   `plots/<pair>.png` (or `plots/<pair>_<submission>.png`).
3. Read the image and describe what it shows, in physics terms the user can check by eye:
   where signal and background sit in each score, how the data histogram compares with
   MC signal + background, and what the category panel says. Keep the description to what is
   visible; do not claim numbers you did not read from the plot or compute.
4. The scatter panels use a fixed number of random events per sample, so they show shapes, not
   yields; the histograms show the yields.
5. To rotate the 3D view, the user can run `python plot_scenario.py <pair> --show` themselves.
