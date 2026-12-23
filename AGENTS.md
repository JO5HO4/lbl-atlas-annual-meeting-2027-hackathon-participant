# LBL ATLAS Annual Meeting 2027 Agent Hackathon (notes for AI agents)

`PROBLEM.md` is the full task: read it first. The goal is one function, `categorize(mc_scores,
mc_labels, mc_weights, data_scores)`, in a single file in `submissions/`.

- **Score locally:** `python evaluate.py submissions/mine.py --split dev` (20 dev pairs, data
  labels visible). The 40 test pairs have unlabelled data; they are scored only after submission.
- **Check the rules:** `python check_submission.py submissions/mine.py`: one self-contained .py,
  numpy/scipy/standard library only, one process (no subprocess/multiprocessing), categories in [-1, 49],
  under 10 s and 2 GB per pair.
- **Plots:** `python plot_scenario.py dev_03 [--submission submissions/mine.py]` writes `plots/`.
- **Do not change** `evaluate.py`, `check_submission.py` or `data/`: the scorer uses its own
  copies, so changes there only mislead you.
- **Never upload a submission yourself.** Each person has only 5. Submitting is the user's
  decision: they run `/submit` in Claude Code, or the upload command in `PROBLEM.md`.
- Claude Code skills in `.claude/skills/`: `/check-submission`, `/score-dev`, `/plot-pair`,
  `/submit`.
