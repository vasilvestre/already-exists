#!/usr/bin/env python3
"""Time and memory of the search: the Node version this repository had before, with and without its Nix catalogue, and the Blood one, built both ways.

    python3 bench/speed.py          about a minute; needs blood, node, curl, git and the network

Each version gets an empty cache folder of its own. Memory is the peak of the largest process, children included.
They take turns, so that a slow moment of the machine or the network hits them all.
"""
import json, os, platform, statistics, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NODE = "84e9761"  # the last commit with search.mjs
WORDS = ["duplicate", "file", "finder"]
FIRST, NEXT = 5, 30

tmp = Path(tempfile.mkdtemp(prefix="already-exists-bench-"))
old = subprocess.check_output(["git", "-C", ROOT, "show", f"{NODE}:skills/already-exists/search.mjs"], text=True)
(tmp / "search.mjs").write_text(old)
# The Node version also read the whole Nix catalogue. Without it, both search the same four catalogues.
same = "".join(l for l in old.splitlines(True) if not l.startswith('  nix: ["Nix"')).replace("got[keys.indexOf(k)].items", "got[keys.indexOf(k)]?.items ?? []")
assert same.count("?.items ?? []") == 1 and "channels.nixos.org" not in same
(tmp / "same.mjs").write_text(same)
(tmp / "search.blood").write_bytes((ROOT / "skills/already-exists/search.blood").read_bytes())
VERSIONS = {
    "node, with Nix": ["node", tmp / "search.mjs"],
    "node": ["node", tmp / "same.mjs"],
    "blood": ["blood", "run", tmp / "search.blood", "--"],
    "blood --release": ["blood", "run", "--release", tmp / "search.blood", "--"],
}


def once(name, args, want=0, home=None):
    home = home or tmp / name.replace(" ", "").replace(",", "")
    home.mkdir(exist_ok=True)
    start = time.perf_counter()
    child = subprocess.Popen([*VERSIONS[name], *args], cwd=tmp, env={**os.environ, "XDG_CACHE_HOME": str(home), "TMPDIR": str(home)}, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out = child.stdout.read().decode()
    _, status, usage = os.wait4(child.pid, 0)
    took = time.perf_counter() - start
    assert os.waitstatus_to_exitcode(status) == want, (name, args, status)
    assert "is not answering" not in out, out[-300:]
    return took, usage.ru_maxrss / 1024


def forget(name):
    for f in (tmp / name.replace(" ", "").replace(",", "") / "already-exists").glob("*"):
        f.unlink()


def summary(runs):
    seconds, memory = zip(*runs)
    return {"runs": len(runs), "median_s": round(statistics.median(seconds), 3), "min_s": round(min(seconds), 3), "max_s": round(max(seconds), 3), "peak_mb": round(max(memory))}


result = {name: {} for name in VERSIONS}
for name in VERSIONS:
    if name.startswith("blood"):  # wrong usage: compiles, then stops at once. Blood also keeps things in TMPDIR.
        result[name]["compile"] = summary([once(name, ["--nothing"], 2, tmp / f"cold-{name[-3:]}-{i}") for i in range(3)])
        once(name, ["--nothing"], 2)
runs = {name: [] for name in VERSIONS}
for _ in range(FIRST):
    for name in VERSIONS:
        forget(name)
        runs[name].append(once(name, WORDS))
for name in VERSIONS:
    result[name]["first search"] = summary(runs[name])
    cache = tmp / name.replace(" ", "").replace(",", "") / "already-exists"
    result[name]["cache_mb"] = round(sum(f.stat().st_size for f in cache.iterdir()) / 1e6, 1)
runs = {name: [] for name in VERSIONS}
for _ in range(NEXT):
    for name in VERSIONS:
        runs[name].append(once(name, WORDS))
for name in VERSIONS:
    result[name]["next searches"] = summary(runs[name])
version = lambda *c: subprocess.check_output(c, text=True).split("\n")[0]
print(json.dumps({"date": time.strftime("%Y-%m-%d"), "system": f"{platform.system()} {platform.machine()}, {os.cpu_count()} threads", "node": version("node", "--version"), "blood": version("blood", "--version"), "results": result}, indent=1))
