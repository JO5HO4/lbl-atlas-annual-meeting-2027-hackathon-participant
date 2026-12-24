# LBL ATLAS Annual Meeting 2027 Agent Hackathon

Write a Python function that sorts events into analysis categories to maximise discovery significance.

## The task

You get classifier scores for simulated signal (S) and background (B) events: a labelled **MC** sample, and an unlabelled **data** sample. The data is *not* the MC (see [How the data differ from the MC](#how-the-data-differ-from-the-mc)). Fit your strategy on the MC, then assign each **data** event to a category (or discard it). **Higher Z is better.** The score you are judged on is the significance on the data.

```python
def categorize(mc_scores, mc_labels, mc_weights, data_scores) -> np.ndarray:
    # mc_scores: (N, K) floats in (0,1), K = 1, 2 or 3 (differs per analysis)
    # mc_labels: (N,) 1 = signal, 0 = background;  mc_weights: (N,) MC event weights (some may be negative)
    # data_scores: (M, K) unlabelled data events (unit weight)
    # return (M,) ints: category in [0, 50) for each data event, or -1 to discard it
```

One function has to work for every analysis. The scores are already classifier outputs, so the task is the categorization strategy and its robustness to the MC/data mismatch, not training another classifier. Use numpy and scipy only. You may look at `data_scores` but never get data labels.

## How the data differ from the MC

The MC is an imperfect model of the data, as in a real analysis. These are the kinds of difference you will meet; we do **not** say how they are parametrised, how big they are, or which analysis has which. Finding out is part of the task, and the 20 dev pairs (where the data labels are visible) contain all of them.

- **Calibration (every analysis):** each score is calibrated differently in data. The mapping from MC score to data score is monotone and the same for signal and background, but it is not a simple shift.
- **Correlations:** in some analyses, the scores are correlated with each other differently in data.
- **A background missing from the MC:** in some analyses, the data contain a background process that the MC does not simulate.
- **Background composition:** in some analyses, the mixture of background processes, and their shapes, differ noticeably from the MC.
- **MC samples:** some MC samples are small, and some contain events with negative weights (as NLO generators produce).
- **Normalisation (every analysis):** the signal and background yields differ from the MC prediction (signal typically by about 30%, background by about 10%).

The data are mostly background: the signal is about 0.5 to 5% of the data events. MC weights are normalised to the expected data yields, so summed MC weights in a region predict how many data events land there (up to the differences above).

There is no single correct recipe: decide which differences matter most for your categories, how to detect them in data without labels, and how far to trust the MC.

## Quickstart (5 steps)

You need Python 3.9 or newer on your own laptop, with numpy and scipy (and matplotlib for the plots).

```bash
git clone https://github.com/JO5HO4/lbl-atlas-annual-meeting-2027-hackathon-participant.git hackathon && cd hackathon            # 1. get the files, then set up Python:
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
#   (Windows: python -m venv .venv, then .venv\Scripts\activate, then pip install -r requirements.txt.
#    Using conda or an existing environment that has numpy, scipy and matplotlib is fine too.)
# 2. look at plots/dev_00.png (MC vs data for one analysis), or run: python plot_scenario.py dev_01
cp submissions/baseline.py submissions/mine.py                          # 3. start from the baseline (edit mine.py)
python evaluate.py submissions/mine.py --split dev                      # 4. score it locally
curl -T submissions/mine.py https://cernbox.cern.ch/remote.php/dav/public-files/maehWTRs7sGkhSs/<yourname>.py   # 5. submit
```

**Submitting:** command 5 uploads your file (on Windows type `curl.exe`, not `curl`), or drag and drop it on the [CERNBox upload page](https://cernbox.cern.ch/s/maehWTRs7sGkhSs). **Pick a name for the leaderboard** (start with a letter or digit, use only letters, digits and `-`, up to 40 characters, `baseline` is reserved, shown in lower case; e.g. `joshua-ho`) **and name your file after it**: `joshua-ho.py`, or `joshua-ho_v2.py` (everything from the first `_` on is ignored). Use the same name for every submission and in the end-of-session survey, and pick something distinctive: uploads with the same name count as one entry. A reply like `{"filename":"joshua-ho_x7k2p.py"}` means it arrived (CERNBox adds a random suffix; that's fine). The folder is upload-only, so nobody, you included, can see what is in it. You can also use `$submit` in Codex or `/submit` in Claude Code. Both check the file, ask for confirmation, upload it and keep a local log.

You can submit up to 5 times (later uploads are ignored). Your best submission on the 10 public test pairs is the one that counts; the live board shows the Z of each of those 10 pairs, and the other 30 stay hidden until the end. The live board shows your **% improvement over the median entry**; since it compares you with everyone else, it moves as people submit. The final ranking uses all test pairs.

## Scoring

Per analysis, on the data: `Z_total = sqrt(sum_i max(Z_i^2 - s_i/b_i, 0))` over your categories, `Z_i = sqrt(2((s+b)ln(1+s/b) - s))` with s, b the signal and background event counts in category i. The `- s/b` removes the average boost that Poisson noise in the counts gives `Z_i^2`, so cutting the data into many small categories does not pay off by itself. Choose as many categories as you like (up to 50). A category with fewer than 1 background event, or fewer than 10 raw background events, counts as discarded.

## What you get

| where | what |
|---|---|
| `data/dev/dev_XX_mc.npz`, `dev_XX_data.npz` | 20 practice pairs. Keys `scores`, `label`, `weight` in both files; in the dev **data** file `label` is the true label (weights are all 1), so you can measure the MC/data mismatch |
| `data/test/test_XX_mc.npz`, `test_XX_data.npz` | 40 competition pairs. The MC is labelled; the data has **scores only** |
| `plots/*.png` | MC vs data for every pair (MC scaled to yields, data as raw counts) |
| `submissions/baseline.py` | the baseline to beat |
| `submissions/examples/01_single_cut.py` | one simple example: the cut on the mean score that maximises Z on the MC |
| `check_submission.py` | checks a file against the rules below and runs it on every dev pair: `python check_submission.py submissions/mine.py` |
| `AGENTS.md`, `.agents/skills/` | Codex instructions and skills. Try `$plot-pair dev_03`, `$score-dev`, `$check-submission` or `$submit` in the cloned folder. |
| `CLAUDE.md`, `.claude/skills/` | Claude Code instructions and equivalent commands `/plot-pair`, `/score-dev`, `/check-submission` and `/submit`. |

Handy helpers:

- **`z_total`** in `evaluate.py` is the exact metric, so you can validate your own way (split the MC, leave one pair out, check bins on dev data):
  ```python
  import numpy as np
  from evaluate import z_total
  mc, d = np.load("data/dev/dev_00_mc.npz"), np.load("data/dev/dev_00_data.npz")
  cat = categorize(mc["scores"], mc["label"], mc["weight"], d["scores"])   # your function
  print(z_total(cat, d["label"], d["weight"]))
  ```
- **`python plot_scenario.py dev_00 --submission submissions/mine.py`** shows signal and background in each of your categories on the data, with Z per category (dev pairs only). Needs matplotlib; plain `python plot_scenario.py test_03` works for any pair.

## Rules

- Submit one `.py` file defining `categorize` (extra parameters are fine if they have defaults). It must not import your other files, and only numpy, scipy and the Python standard library are available. It runs in a single process (no `subprocess` or `multiprocessing`; threads are fine), without network or file access beyond its inputs, and is limited to 10 s and 2 GB of memory per pair. `check_submission.py` checks all of this.
- Any approach and any agent are fine. The baseline and the example are starting points, not answers.
- Think about **how you validate**, and **what differs between the MC and the data**. You will be asked how you worked with your agent at the end.
