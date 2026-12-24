# LBL ATLAS Annual Meeting 2027 Agent Hackathon

Everything you need is in [PROBLEM.md](PROBLEM.md).

- `data/dev/`: 20 practice pairs (data labels visible)
- `data/test/`: 40 competition pairs (data unlabelled)
- `plots/`: MC vs data for every pair
- `submissions/baseline.py`: the baseline to beat
- `evaluate.py`: score your submission locally on the dev pairs: `python evaluate.py submissions/mine.py --split dev`
- `check_submission.py`: check a file against the rules before submitting

## Working with a coding agent

After the [Python setup](PROBLEM.md#quickstart-5-steps), open the cloned folder in Codex
or Claude Code. Start a new session there. The instructions and skills ship with the repo.

Try this first in Codex, even before creating your own file.

> $plot-pair dev_03 submissions/baseline.py

Then copy `submissions/baseline.py` to `submissions/mine.py` and edit the copy.

| Task | Codex | Claude Code |
|---|---|---|
| Inspect one pair | `$plot-pair dev_03` | `/plot-pair dev_03` |
| Compare mine.py with the baseline on all 20 dev pairs | `$score-dev` | `/score-dev` |
| Check mine.py against the rules | `$check-submission` | `/check-submission` |
| Check, confirm, upload and log mine.py | `$submit` | `/submit` |

You can supply a different file, e.g. `$check-submission submissions/baseline.py`.
Only confirm an upload when ready to use one of your five submissions.

Requires Python 3.9+ with numpy and scipy (matplotlib for plots): `pip install -r requirements.txt`.
