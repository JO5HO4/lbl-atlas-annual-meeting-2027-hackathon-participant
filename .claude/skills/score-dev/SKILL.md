---
name: score-dev
description: Score a hackathon submission on the 20 dev pairs and compare it pair by pair with the baseline (or another submission). Use to see whether a change helped.
argument-hint: "[file] [file to compare with, default submissions/baseline.py]"
---

1. Use the first requested file as the candidate (default `submissions/mine.py`) and the
   second as the comparison (default `submissions/baseline.py`).
2. Run `python evaluate.py <file> --split dev` and the same for the comparison file.
3. Show one table: pair, K, Z of each file, and the relative change `100 * (Z / Z_other - 1)`
   (write "n/a" when the other Z is 0). Then the mean Z of each, and the mean relative change
   over pairs, which is close to how the leaderboard scores (it compares with the median entry
   on each pair, so pairs with small Z count as much as pairs with large Z).
4. Point out pairs that got worse, pairs with Z = 0, and any ERROR lines.
5. Remind the user, briefly, that the dev pairs have visible labels while the test pairs do not:
   a large gain on the dev pairs alone can be overfitting to them.
