"""Adaptive depth experiment (B8 step 3).

A prototype layout, not mjooln: files live at
``<store>/<time parts down to a base level>/<strands>/[<finer time parts>/...]<atom>.<ext>``.
A leaf folder that grows past *threshold* files is split: its files move
into subfolders by the next time level, and a hidden ``.split`` marker
says so. Lookups walk down the markers. Fixed depths are the same code
with no threshold, so the comparison is like for like.

Split protocol (single writer): create ``.splitting`` (O_EXCL), move the
files, rename the marker to ``.split``. A reader that sees ``.splitting``
looks in both the parent and the child.
"""

import os
import random
import shutil
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import env
from .stats import Timings

LEVELS = ("year", "month", "day", "hour", "minute", "second")
SLICES = ((0, 4), (4, 6), (6, 8), (9, 11), (11, 13), (13, 15))
SPLIT, SPLITTING = ".split", ".splitting"


class Layout:
    def __init__(self, root: Path, base: str, threshold: int | None, finest: str = "second"):
        self.root = str(root)
        self.base = LEVELS.index(base)
        self.threshold = threshold
        self.finest = LEVELS.index(finest)
        self.counts: dict[str, int] = {}
        self.splits = 0
        self.split_s = 0.0

    @staticmethod
    def part(atom, level: int) -> str:
        a, b = SLICES[level]
        return atom.timestr[a:b]

    def base_leaf(self, atom) -> str:
        parts = [self.part(atom, lv) for lv in range(self.base + 1)]
        return os.path.join(self.root, *parts, *atom.strands)

    def leaves(self, atom) -> tuple[list[str], int]:
        """Folders that may hold *atom* (more than one during a split),
        and the level of the deepest one."""
        path, level = self.base_leaf(atom), self.base
        while level < self.finest:
            if os.path.exists(os.path.join(path, SPLIT)):
                level += 1
                path = os.path.join(path, self.part(atom, level))
            elif os.path.exists(os.path.join(path, SPLITTING)):
                return [os.path.join(path, self.part(atom, level + 1)), path], level + 1
            else:
                break
        return [path], level

    def add(self, data: bytes, atom, ext: str) -> None:
        (leaf, *_), level = self.leaves(atom)
        os.makedirs(leaf, exist_ok=True)
        name = f"{atom}.{ext}"
        tmp = os.path.join(leaf, f".{name}.tmp")
        with open(tmp, "wb") as f:
            f.write(data)
        os.rename(tmp, os.path.join(leaf, name))
        if self.threshold is None or level >= self.finest:
            return
        if leaf not in self.counts:  # first touch in this process: count once
            with os.scandir(leaf) as it:
                self.counts[leaf] = sum(1 for e in it if not e.name.startswith("."))
        else:
            self.counts[leaf] += 1
        if self.counts[leaf] > self.threshold:
            self.split(leaf, level)

    def split(self, leaf: str, level: int) -> None:
        from mjooln import AtomFile

        t0 = time.perf_counter()
        fd = os.open(os.path.join(leaf, SPLITTING), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        made = set()
        with os.scandir(leaf) as it:
            names = [e.name for e in it if e.is_file() and not e.name.startswith(".")]
        for name in names:
            atom = AtomFile(os.path.join(leaf, name)).atom
            child = os.path.join(leaf, self.part(atom, level + 1))
            if child not in made:
                os.makedirs(child, exist_ok=True)
                made.add(child)
            os.rename(os.path.join(leaf, name), os.path.join(child, name))
            self.counts[child] = self.counts.get(child, 0) + 1
        os.rename(os.path.join(leaf, SPLITTING), os.path.join(leaf, SPLIT))
        self.counts.pop(leaf, None)
        self.splits += 1
        self.split_s += time.perf_counter() - t0
        # A child can itself be over the threshold (all files in one hour)
        for child in made:
            if self.counts[child] > self.threshold and level + 1 < self.finest:
                self.split(child, level + 1)

    def exists(self, atom) -> bool:
        """Like mjooln's Store.exists: scan the leaf for <atom>[.<ext>]."""
        stub = str(atom)
        for leaf in self.leaves(atom)[0]:
            try:
                with os.scandir(leaf) as it:
                    for e in it:
                        if e.name == stub or e.name.startswith(stub + "."):
                            return True
            except FileNotFoundError:
                pass
        return False

    def probe(self, atom, ext: str) -> bool:
        """Exact-name lookup, possible when the extension is known."""
        return any(os.path.exists(os.path.join(leaf, f"{atom}.{ext}")) for leaf in self.leaves(atom)[0])

    def iterate(self) -> int:
        """Walk everything, sorting atoms per base-level time partition,
        the way mjooln does. Returns the atom count."""
        from mjooln import AtomFile

        n = 0

        def walk_time(path: str, level: int):
            nonlocal n
            if level <= self.base:
                for name in sorted(x for x in os.listdir(path) if not x.startswith(".")):
                    walk_time(os.path.join(path, name), level + 1)
                return
            atoms = set()
            for dirpath, dirnames, filenames in os.walk(path):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for f in filenames:
                    if not f.startswith(".") and AtomFile.matches(f):
                        atoms.add(AtomFile(os.path.join(dirpath, f)).atom)
            n += len(sorted(atoms))

        walk_time(self.root, 0)
        return n


def folder_stats(root: Path) -> dict:
    folders = 0
    per_leaf = []
    for dirpath, dirnames, filenames in os.walk(root):
        folders += 1
        files = [f for f in filenames if not f.startswith(".")]
        if files:
            per_leaf.append(len(files))
    per_leaf.sort()
    return {
        "folders": folders,
        "leaf_folders": len(per_leaf),
        "files_per_leaf_p50": per_leaf[len(per_leaf) // 2] if per_leaf else 0,
        "files_per_leaf_p99": per_leaf[int(len(per_leaf) * 0.99)] if per_leaf else 0,
        "files_per_leaf_max": per_leaf[-1] if per_leaf else 0,
    }


def make_atoms(n: int, seed: int, ways: int, years: float):
    """Bursty times: 60% spread over *years*, 40% on 10 busy days, half
    of those in one busy hour of the day."""
    from mjooln import Atom

    rng = random.Random(seed)
    end = datetime(2026, 12, 1, tzinfo=timezone.utc)
    span = int(years * 365.25 * 86400)
    way_names = [f"sensor__site{i}__reading" for i in range(ways)]
    weights = [1 / (i + 1) for i in range(ways)]
    busy = [(end - timedelta(seconds=rng.randrange(span))).replace(hour=0, minute=0, second=0, microsecond=0)
            for _ in range(10)]
    out = []
    for _ in range(n):
        r = rng.random()
        if r < 0.6:
            t = end - timedelta(microseconds=rng.randrange(span * 10**6))
        else:
            day = rng.choice(busy)
            if r < 0.8:
                t = day + timedelta(microseconds=rng.randrange(86400 * 10**6))
            else:
                t = day + timedelta(hours=13, microseconds=rng.randrange(3600 * 10**6))
        way = rng.choices(way_names, weights=weights)[0]
        out.append(Atom(way, time=t, space=uuid.UUID(int=rng.getrandbits(128), version=4)))
    return out


VARIANTS = (
    ("fixed_month", "month", None),
    ("fixed_day", "day", None),
    ("fixed_hour", "hour", None),
    ("fixed_minute", "minute", None),
    ("adaptive_month_t1000", "month", 1000),
    ("adaptive_day_t1000", "day", 1000),
    ("adaptive_day_t5000", "day", 5000),
)


def run(run_name: str, n: int, seed: int, ways: int, probes: int, variants: list[str] | None) -> list[dict]:
    env.check_home()
    root = env.run_dir(run_name) / "adapt"
    if root.exists():
        raise SystemExit(f"{root} exists; 'loadtest clean {run_name}' first")
    root.mkdir(parents=True)
    atoms = make_atoms(n, seed, ways, 5.0)
    rng = random.Random(seed + 1)
    sample = rng.sample(atoms, min(probes, n))
    payload = b'{"v": 1}\n'
    rows = []
    for name, base, threshold in VARIANTS:
        if variants and name not in variants:
            continue
        folder = root / name
        folder.mkdir()
        lay = Layout(folder, base, threshold)
        t0 = time.perf_counter()
        for a in atoms:
            lay.add(payload, a, "json")
        add_s = time.perf_counter() - t0
        scan, probe = Timings("scan"), Timings("probe")
        for a in sample:
            with scan.time():
                assert lay.exists(a)
            with probe.time():
                assert lay.probe(a, "json")
        t0 = time.perf_counter()
        count = lay.iterate()
        iter_s = time.perf_counter() - t0
        assert count == len(set(atoms)), (count, len(atoms))
        row = {
            "layout": name,
            "files": n,
            "adds_per_s": round(n / add_s),
            "splits": lay.splits,
            "split_s": round(lay.split_s, 2),
            **folder_stats(folder),
            "exists_scan_p50_us": scan.summary()["p50_us"],
            "exists_scan_p99_us": scan.summary()["p99_us"],
            "exists_probe_p50_us": probe.summary()["p50_us"],
            "exists_probe_p99_us": probe.summary()["p99_us"],
            "iter_s": round(iter_s, 2),
        }
        print(row, flush=True)
        rows.append(row)
        shutil.rmtree(folder)
    return rows
