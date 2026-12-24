# LBL ATLAS Annual Meeting 2027 Agent Hackathon (notes for AI agents)

`PROBLEM.md` is the full task: read it first. The goal is one function, `categorize(mc_scores,
mc_labels, mc_weights, data_scores)`, in a single file in `submissions/`.

- Run commands from the repository root. Use the project's Python environment
  (`.venv/bin/python` on macOS/Linux or `.venv\Scripts\python.exe` on Windows if present).
  Follow the setup in `PROBLEM.md` if dependencies are missing.
- When starting a new solution, copy `submissions/baseline.py` to `submissions/mine.py`
  only if the latter is absent. Preserve existing work and keep the baseline for comparisons.
- **Score locally:** `python evaluate.py submissions/mine.py --split dev` (20 dev pairs, data
  labels visible). The 40 test pairs have unlabelled data; they are scored only after submission.
- **Check the rules:** `python check_submission.py submissions/mine.py`: one self-contained .py,
  numpy/scipy/standard library only, one process (no subprocess/multiprocessing), categories in [-1, 49],
  under 10 s and 2 GB per pair.
- **Plots:** `python plot_scenario.py dev_03 [--submission submissions/mine.py]` writes `plots/`.
- **Do not change** `evaluate.py`, `check_submission.py` or `data/`: the scorer uses its own
  copies, so changes there only mislead you.
- Codex skills in `.agents/skills/` are `$check-submission`, `$score-dev`, `$plot-pair` and `$submit`.
  Claude Code uses the same names with `/` in `.claude/skills/`.
- Each person gets five submissions. Only upload through an explicitly invoked `$submit`
  (Claude Code `/submit`) after the check passes and the user confirms the specific upload.
  For manual submission, point the user to the instructions in `PROBLEM.md`.
