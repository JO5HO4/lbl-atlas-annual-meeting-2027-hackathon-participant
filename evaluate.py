"""Score a submission.

A submission is a Python file defining

    def categorize(mc_scores, mc_labels, mc_weights, data_scores) -> np.ndarray

for ONE scenario: a labelled MC sample (scores (N, K), labels 0/1, weights) and an
unlabelled data sample (scores (M, K)). K is between 1 and 3. Fit your strategy on the MC,
then return an integer array of shape (M,): category in [0, MAX_CATS) for each data event,
or -1 to discard it. You may use data_scores (e.g. to check or correct for MC mismodelling).
Data labels and weights are never available to your function.

Metric per scenario, on the data: Z_total = sqrt(sum_i max(Z_i^2 - s_i/b_i, 0)) over categories,
with the Asimov Z_i = sqrt(2((s+b) ln(1+s/b) - s)). s and b are counted on a finite data sample,
and their Poisson noise makes Z_i^2 too large on average by about s/b, which would reward cutting
the data into many small categories; subtracting s/b removes that.
A category counts only if it has b >= MIN_B background data events and >= MIN_RAW_B raw
background events; otherwise it is treated as discarded.

Local use (data labels visible):  python evaluate.py submissions/mine.py --split dev
Organizer (hidden labels):        python evaluate.py submissions/mine.py --split test --name alice

Pairs are scored in parallel (--jobs, default: the number of CPUs, at most 8), each in its own
process with a time limit of TIMEOUT seconds and a memory limit of MEM_GB GB.

On --split test (the organizer's machine, where private/ holds the hidden labels) each worker runs
under macOS sandbox-exec: it can read only the submission, evaluate.py, data/, the Python install
and its own temp folder; it cannot read private/, other submissions or the rest of the home folder,
cannot write outside its temp folder, cannot start other processes, and has no network. Without sandbox-exec the test split
refuses to run, unless HACKATHON_UNSANDBOXED=1 is set (only for code you trust).
"""
import argparse
import importlib.util
import json
import os
import signal
import subprocess
import sys
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SELF = str(ROOT / "evaluate.py")  # absolute, because the worker runs in a temp directory
MAX_CATS = 50
MIN_B = 1.0  # unit-weight data, so this is >= 1 background event
MIN_RAW_B = 10
TIMEOUT = float(os.environ.get("HACKATHON_TIMEOUT", 10))  # seconds per scenario (reference solutions: < 1 s)
# resident memory per scenario (reference solutions: < 0.3 GB); up to 8 run at once, so this keeps a
# 32 GB scoring laptop out of swap. Checked every POLL seconds (not on Windows, which has no `ps`).
MEM_GB = float(os.environ.get("HACKATHON_MEM_GB", 2))
POLL = 0.25
# one thread per worker process: parallel workers would otherwise fight over the CPUs
SINGLE_THREAD = {v: "1" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                   "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")}


def asimov_z(s, b):
    return np.sqrt(2.0 * ((s + b) * np.log1p(s / b) - s))


def category_z2(s, b):
    """One category's contribution to Z_total^2: the Asimov Z^2 minus its Poisson-noise bias s/b."""
    return max(float(asimov_z(s, b)) ** 2 - s / b, 0.0)


def z_total(cat, label, weight):
    keep = cat >= 0
    cat, label, weight = cat[keep], label[keep], weight[keep]
    if len(cat) == 0:
        return 0.0
    z2 = 0.0
    for c in np.unique(cat):
        m = cat == c
        sig, bkg = m & (label == 1), m & (label == 0)
        s, b = weight[sig].sum(), weight[bkg].sum()
        if b < MIN_B or bkg.sum() < MIN_RAW_B or s <= 0:
            continue
        z2 += category_z2(s, b)
    return float(np.sqrt(z2))


def worker(submission, scen_path, out_path):
    spec = importlib.util.spec_from_file_location("submission", submission)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mc = np.load(scen_path.replace("_data.npz", "_mc.npz"))
    scores = np.load(scen_path)["scores"].astype(np.float64)
    cat = np.asarray(mod.categorize(mc["scores"].astype(np.float64), mc["label"].astype(int),
                                    mc["weight"].astype(np.float64), scores))
    if cat.shape != (len(scores),):
        raise ValueError(f"expected shape ({len(scores)},), got {cat.shape}")
    if not np.issubdtype(cat.dtype, np.integer):
        if not np.all(np.equal(np.mod(cat, 1), 0)):
            raise ValueError("categories must be integers")
    cat = cat.astype(np.int64)
    if cat.max() >= MAX_CATS or cat.min() < -1:
        raise ValueError(f"categories must be in [-1, {MAX_CATS - 1}]")
    np.save(out_path, cat)


def _sb_str(path):
    return '"' + os.path.realpath(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def sandbox_profile(sub, td):
    """sandbox-exec profile for one test-split worker (see the module docstring)."""
    home = os.path.expanduser("~")
    tmp = tempfile.gettempdir()
    root = os.path.realpath(ROOT)
    # the Python install and its import path, but not this repo's root or any folder above it
    # (that would open inbox/ and history/: other people's submissions); a venv inside it is fine
    py = {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix}
    py |= {p for p in sys.path if p and os.path.isdir(p)}
    py = [p for p in py if not (root + os.sep).startswith(os.path.realpath(p).rstrip(os.sep) + os.sep)]
    allow_read = [f"(subpath {_sb_str(p)})" for p in py + [ROOT / "data", td]]
    allow_read += [f"(literal {_sb_str(p)})" for p in (SELF, sub)]
    return "\n".join([
        "(version 1)",
        "(allow default)",
        "(deny network*)",
        "(deny process-fork)",  # no child processes: nothing can outlive the worker or escape the kill
        # contents of files under home, the temp folder and this repo: only what the worker needs
        f"(deny file-read-data (subpath {_sb_str(home)}) (subpath {_sb_str(tmp)}) (subpath {_sb_str(root)}))",
        f"(allow file-read-data {' '.join(allow_read)})",
        f"(deny file-read* (subpath {_sb_str(ROOT / 'private')}))",  # last, so it always wins
        "(deny file-write*)",
        f'(allow file-write* (subpath {_sb_str(td)}) (literal "/dev/null"))',
    ])


NO_SANDBOX = ("sandbox-exec not found (macOS only): the test split runs submissions sandboxed; "
              "set HACKATHON_UNSANDBOXED=1 to score trusted code without it")


def sandbox_cmd(cmd, sub, td):
    """Wrap a worker command for the test split, or refuse if that is not possible."""
    if os.environ.get("HACKATHON_UNSANDBOXED") == "1":
        return cmd
    exe = shutil.which("sandbox-exec")
    if not exe:
        raise RuntimeError(NO_SANDBOX)
    return [exe, "-p", sandbox_profile(sub, td)] + cmd


def run_one(sub, scen_path, out, td, split, sc, env=None):
    """Run the submission on one scenario in its own process group; return (Z, error or None).

    Output goes to files, not pipes, so a child process the submission leaves behind cannot keep
    a pipe open and block us; on timeout the whole process group is killed."""
    log = Path(td) / "worker.log"
    cmd = [sys.executable, "-B", SELF, str(sub), "--worker", str(scen_path), str(out)]
    if split == "test":  # hidden labels on this machine: keep the submission away from them
        cmd = sandbox_cmd(cmd, sub, td)
    with open(log, "w") as fh:
        p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=td, env=env,
                             start_new_session=hasattr(os, "killpg"))
        deadline = time.monotonic() + TIMEOUT
        while True:
            try:
                rc = p.wait(timeout=min(POLL, max(deadline - time.monotonic(), 0.01)))
                break
            except subprocess.TimeoutExpired:
                if time.monotonic() >= deadline:
                    _kill_group(p)
                    return 0.0, f"timeout > {TIMEOUT:g}s"
                if _group_mem_gb(p.pid) > MEM_GB:
                    _kill_group(p)
                    return 0.0, f"memory > {MEM_GB:g} GB"
    _kill_group(p)  # also reap anything the submission left running
    if rc != 0:
        lines = log.read_text(errors="replace").strip().splitlines()
        return 0.0, lines[-1] if lines else f"failed (exit code {rc})"
    if not out.exists():
        return 0.0, "submission exited without returning categories"
    try:
        label, weight = load_truth(split, sc)
        return z_total(np.load(out), label, weight), None
    except Exception as e:  # unreadable output etc.: an error for this scenario, never a crash
        return 0.0, f"could not score output: {e}"


def _footprint_bytes(pid):
    """macOS physical footprint of one process (what Activity Monitor shows; unlike RSS it counts
    compressed memory, so a submission cannot hide a large array of compressible values)."""
    import ctypes
    global _libproc
    if _libproc is None:
        _libproc = ctypes.CDLL("/usr/lib/libproc.dylib")
    buf = ctypes.create_string_buffer(256)  # struct rusage_info_v0 (RUSAGE_INFO_V0 = 0)
    if _libproc.proc_pid_rusage(ctypes.c_int(pid), 0, buf) != 0:
        return 0
    return int.from_bytes(buf.raw[72:80], sys.byteorder)  # ri_phys_footprint: after uuid + 7 uint64


_libproc = None


def _group_mem_gb(pgid):
    """Memory of the worker's process group, in GB (0 where `ps` is unavailable)."""
    if not hasattr(os, "killpg"):
        return 0.0
    try:
        out = subprocess.run(["ps", "-A", "-o", "pid=,pgid=,rss="], capture_output=True, text=True,
                             timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return 0.0
    total = 0
    for line in out.splitlines():
        pid, g, rss_kb = (int(v) for v in line.split())
        if g == pgid:
            total += _footprint_bytes(pid) if sys.platform == "darwin" else rss_kb * 1024
    return total / 2**30


def _kill_group(p):
    try:
        if hasattr(os, "killpg"):  # macOS / Linux: the whole process group
            os.killpg(p.pid, signal.SIGKILL)
        else:  # Windows: no process groups or SIGKILL
            p.kill()
    except OSError:  # already gone, or not ours
        pass
    p.wait()


def load_truth(split, name):
    if split == "dev":
        d = np.load(ROOT / f"data/dev/{name}_data.npz")
    else:
        d = np.load(ROOT / f"private/test_truth/{name}.npz")
    return d["label"], d["weight"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("submission", nargs="?")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--name", default=None, help="result name (default: submission stem)")
    ap.add_argument("--out", default=None, help="result JSON path (default: results/<name>.json)")
    ap.add_argument("--jobs", type=int, default=min(os.cpu_count() or 1, 8),
                    help="pairs scored in parallel (default: number of CPUs, at most 8)")
    ap.add_argument("--worker", nargs=2, metavar=("SCEN", "OUT"), help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.worker:
        worker(args.submission, *args.worker)
        return

    if args.split == "test" and not (ROOT / "private/test_truth").is_dir():
        sys.exit("The test labels are hidden: score locally with --split dev, and submit to be scored on test.")
    if args.split == "test" and os.environ.get("HACKATHON_UNSANDBOXED") != "1" and not shutil.which("sandbox-exec"):
        sys.exit(NO_SANDBOX)
    sub = Path(args.submission).resolve()
    name = args.name or sub.stem
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    scenarios = manifest[args.split]
    jobs = max(1, args.jobs)
    env = {**os.environ, **SINGLE_THREAD} if jobs > 1 else None

    def score(sc):
        scen_path = ROOT / f"data/{args.split}/{sc}_data.npz"
        with tempfile.TemporaryDirectory() as td:
            return run_one(sub, scen_path, Path(td) / "cat.npy", td, args.split, sc, env)

    results = {}
    with ThreadPoolExecutor(jobs) as pool:  # threads only wait on the worker processes
        for sc, (z, err) in zip(scenarios, pool.map(score, scenarios)):  # printed in order
            results[sc] = z
            K = np.load(ROOT / f"data/{args.split}/{sc}_data.npz")["scores"].shape[1]
            print(f"{sc}  K={K}  Z={z:8.3f}" + (f"   ERROR: {err}" if err else ""), flush=True)
    print(f"mean Z = {np.mean(list(results.values())):.3f}")
    if args.split == "test":
        out = Path(args.out) if args.out else ROOT / f"results/{name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
