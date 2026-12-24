---
name: check-submission
description: Check that a hackathon submission file follows the rules (one self-contained .py, categorize() signature, numpy/scipy/stdlib only, valid categories, within the time limit) and runs on every dev pair. Use before submitting or after changing a submission.
argument-hint: "[file, default submissions/mine.py]"
---

1. Use the requested file, defaulting to `submissions/mine.py`.
2. Run `python check_submission.py <file>` (add `--name <name>` if `.leaderboard_name` exists).
3. If it prints OK, report the dev mean Z and the slowest pair's time.
4. If it prints FAIL, explain each problem in plain words and how to fix it:
   - **imports**: the scorer has only numpy, scipy and the Python standard library, and only
     the one file is uploaded, so helpers from other files must be pasted into it.
   - **categories**: `categorize` must return one integer per data event, in [-1, 49]
     (-1 = discard), as an array of length `len(data_scores)`.
   - **errors on some pairs**: K (the number of score columns) is 1, 2 or 3 and differs between
     pairs; code that assumes one K fails on the others.
   - **slow**: the limit is 10 s per pair on the scoring machine.
   - **memory**: the limit is 2 GB per pair; avoid huge arrays (e.g. an N x N distance matrix).
   - **processes**: the scorer runs the file in one process and blocks `subprocess`,
     `multiprocessing` and `os.fork`; threads are fine.
   Offer to fix them, then re-run the check.
