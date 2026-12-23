"""Check that a submission follows the rules before you upload it.

  python check_submission.py submissions/mine.py
  python check_submission.py submissions/mine.py --name joshua-ho    # also check the leaderboard name

Checks: the file is a single .py under 1 MB; it defines categorize(mc_scores, mc_labels,
mc_weights, data_scores); it imports only numpy, scipy and the Python standard library (no other
files of yours, no other packages); and it runs on every dev pair without errors, returning valid
categories, well inside the time limit. Prints the mean Z on the dev pairs. Exit code 0 = OK.
"""
import argparse
import ast
import importlib.util
import json
import os
import re
import sys
import sysconfig
import tempfile
import time
from pathlib import Path

import numpy as np

import evaluate as E

ROOT = Path(__file__).resolve().parent
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,39}$")  # what the leaderboard accepts
ALLOWED = {"numpy", "scipy"}
MAX_BYTES = 1_000_000
# the scorer runs a submission in one process and blocks starting others (test split)
PROCESS_MODULES = {"subprocess", "multiprocessing"}
PROCESS_CALLS = {"fork", "forkpty", "system", "popen", "posix_spawn", "posix_spawnp", "execv", "execve",
                 "execvp", "execl", "execlp", "spawnv", "spawnl", "spawnlp", "spawnvp", "ProcessPoolExecutor"}


def is_stdlib(mod):
    if mod in sys.builtin_module_names:
        return True
    if hasattr(sys, "stdlib_module_names"):  # Python 3.10+
        return mod in sys.stdlib_module_names
    spec = importlib.util.find_spec(mod)
    if spec is None or spec.origin in (None, "built-in", "frozen"):
        return spec is not None
    stdlib = Path(sysconfig.get_paths()["stdlib"]).resolve()
    origin = Path(spec.origin).resolve()
    return stdlib in origin.parents and "site-packages" not in origin.parts


def static_checks(path):
    problems = []
    if path.suffix != ".py":
        problems.append("the file must be a .py file")
    if path.stat().st_size > MAX_BYTES:
        problems.append(f"the file is larger than {MAX_BYTES} bytes (the scorer rejects it)")
    try:
        tree = ast.parse(path.read_text(), str(path))
    except SyntaxError as e:
        return problems + [f"syntax error: {e}"]
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if "categorize" not in funcs:
        problems.append("no top-level function named categorize")
    else:
        # the scorer calls categorize(mc_scores, mc_labels, mc_weights, data_scores); extra
        # parameters are fine if they have defaults
        a = funcs["categorize"].args
        n_pos = len(a.posonlyargs) + len(a.args)
        required = n_pos - len(a.defaults)
        kw_required = [k.arg for k, d in zip(a.kwonlyargs, a.kw_defaults) if d is None]
        if (n_pos < 4 and a.vararg is None) or required > 4 or kw_required:
            problems.append("categorize must accept 4 arguments (mc_scores, mc_labels, mc_weights, "
                            "data_scores); any extra parameters need default values")
    for node in ast.walk(tree):
        name = (node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name)
                else None)
        if name in PROCESS_CALLS:
            problems.append(f"uses {name}: the scorer runs your code in one process and cannot start others "
                            "(threads are fine)")
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = ["." if node.level else node.module or ""]
        for m in mods:
            top = m.split(".")[0]
            if m == "." or (ROOT / f"{top}.py").exists() or (path.parent / f"{top}.py").exists():
                problems.append(f"imports a local file ({m}): submit one self-contained file")
            elif top in PROCESS_MODULES:
                problems.append(f"imports {m}: the scorer runs your code in one process and cannot start "
                                "others (threads are fine)")
            elif top not in ALLOWED and not is_stdlib(top):
                problems.append(f"imports {m}: only numpy, scipy and the standard library are available")
    return list(dict.fromkeys(problems))  # each message once


def run_checks(path):
    """Run on every dev pair, one at a time, single-threaded as on the scoring machine."""
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    errors, zs, slowest = {}, [], (0.0, "")
    env = {**os.environ, **E.SINGLE_THREAD}  # the scorer limits BLAS/OpenMP to one thread per pair
    for sc in manifest["dev"]:
        scen = ROOT / f"data/dev/{sc}_data.npz"
        with tempfile.TemporaryDirectory() as td:
            t0 = time.time()
            z, err = E.run_one(path, scen, Path(td) / "cat.npy", td, "dev", sc, env)
            dt = time.time() - t0
        zs.append(z)
        slowest = max(slowest, (dt, sc))
        if err:
            errors.setdefault(err, []).append(sc)
    problems = [f"{', '.join(scs) if len(scs) <= 3 else f'{len(scs)} pairs ({scs[0]}, ...)'}: {err}"
                for err, scs in errors.items()]
    # wide margin: the scorer runs up to 8 pairs at once and may be slower than this machine
    if slowest[0] > E.TIMEOUT / 4 and not any("timeout" in p for p in problems):
        problems.append(f"slow: {slowest[0]:.1f} s on {slowest[1]} (the limit is {E.TIMEOUT:g} s per pair, "
                        "and the scoring machine may be slower than yours)")
    return problems, float(np.mean(zs)), slowest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("submission")
    ap.add_argument("--name", help="your leaderboard name, to check it too")
    args = ap.parse_args()
    path = Path(args.submission).resolve()
    if not path.is_file():
        sys.exit(f"FAIL: {args.submission} not found")
    problems = []
    if args.name is not None and not NAME.match(args.name):
        problems.append(f"leaderboard name {args.name!r}: use letters, digits and '-', up to 40 characters, "
                        "starting with a letter or digit (no '_', which ends the name)")
    if args.name is not None and args.name.lower() == "baseline":
        problems.append("'baseline' is reserved")
    problems += static_checks(path)
    if not any(p.startswith(("syntax error", "no top-level")) for p in problems):
        run_problems, mean_z, (t, sc) = run_checks(path)
        problems += run_problems
        print(f"dev pairs: mean Z = {mean_z:.3f}   slowest pair: {t:.1f} s ({sc})")
    if problems:
        print("FAIL:\n" + "\n".join(f"  - {p}" for p in problems))
        sys.exit(1)
    print("OK: ready to submit")


if __name__ == "__main__":
    main()
