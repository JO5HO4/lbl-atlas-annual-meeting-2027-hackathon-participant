# LBL ATLAS Annual Meeting 2027 Agent Hackathon

Everything you need is in [PROBLEM.md](PROBLEM.md).

- `data/dev/`: 20 practice pairs (data labels visible)
- `data/test/`: 40 competition pairs (data unlabelled)
- `plots/`: MC vs data for every pair
- `submissions/baseline.py`: the baseline to beat
- `evaluate.py`: score your submission locally on the dev pairs: `python evaluate.py submissions/mine.py --split dev`
- `check_submission.py`: check a file against the rules before submitting
- Claude Code: `/check-submission`, `/score-dev`, `/plot-pair`, `/submit` (in `.claude/skills/`); notes for any agent in `AGENTS.md`

Requires Python 3.9+ with numpy and scipy (matplotlib for plots): `pip install -r requirements.txt`.
