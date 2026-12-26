"""Measure store operations on a generated run, and folder growth."""

import multiprocessing as mp
import random
import resource
import shutil
import time
import uuid
from pathlib import Path

from . import env
from .stats import Timings


def rss_mb() -> float:
    # macOS reports ru_maxrss in bytes (Linux: KiB)
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def _iterate(folder: str, q) -> None:
    env.check_home()
    from mjooln import Store

    store = Store(folder)
    before = rss_mb()
    t0 = time.perf_counter()
    first = None
    n = 0
    for _ in store:
        if first is None:
            first = time.perf_counter() - t0
        n += 1
    q.put({
        "atoms": n,
        "iter_s": round(time.perf_counter() - t0, 3),
        "first_atom_ms": round((first or 0) * 1e3, 1),
        "atoms_per_s": round(n / max(1e-9, time.perf_counter() - t0)),
        "rss_before_mb": round(before, 1),
        "rss_peak_mb": round(rss_mb(), 1),
    })


def iterate(folder: Path) -> dict:
    """Iterate a store in a fresh process: time and peak memory."""
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    p = ctx.Process(target=_iterate, args=(str(folder), q))
    p.start()
    out = q.get()
    p.join()
    return out


def sample_atoms(manifest: Path, n: int, rng: random.Random) -> list[str]:
    atoms = sorted({line.split("\t", 1)[0] for line in manifest.read_text().splitlines()})
    return rng.sample(atoms, min(n, len(atoms)))


def miss_atom(atom, rng: random.Random):
    """Same way and time (so the same leaf folder), another space."""
    from mjooln import Atom

    return Atom(atom.way, time=atom.time, space=uuid.UUID(int=rng.getrandbits(128), version=4))


def store_ops(folder: Path, manifest: Path, sample: int, seed: int, work: Path) -> list[dict]:
    from mjooln import Atom, Store

    rng = random.Random(seed)
    store = Store(str(folder))
    atoms = [Atom.parse(a) for a in sample_atoms(manifest, sample, rng)]
    misses = [miss_atom(a, rng) for a in atoms]
    t = {k: Timings(k) for k in ("exists_hit", "exists_miss", "get", "remove", "add_copy")}

    for a in atoms:
        with t["exists_hit"].time():
            ok = store.exists(a)
        assert ok, a
    for a in misses:
        with t["exists_miss"].time():
            ok = store.exists(a)
        assert not ok, a

    out = work / "out"
    for a in atoms:
        target = out / str(a)
        with t["get"].time():
            files = store.get(a, str(target), multiple=True)
        with t["remove"].time():
            store.remove(a, multiple=True)
        for f in files:
            with t["add_copy"].time():
                store.add(str(f), a)
        shutil.rmtree(target)
    return [v.summary() for v in t.values()]


def registry_ops(stores_dir: Path, reps: int = 3) -> list[dict]:
    from mjooln import AtomFolder, Store

    t = {k: Timings(k) for k in ("search", "ways", "get_all", "named")}
    for _ in range(reps):
        with t["search"].time():
            found = Store.search(str(stores_dir))
        with t["ways"].time():
            ways = AtomFolder.ways()
        with t["get_all"].time():
            AtomFolder.get_all()
    for s in found:
        with t["named"].time():
            Store.named(s.way)
    rows = [v.summary() for v in t.values()]
    for r in rows:
        r["stores_found"] = len(found)
        r["registered_ways"] = len(ways)
    return rows


def measure(run: str, sample: int, seed: int) -> dict:
    env.check_home()
    root = env.run_dir(run)
    stores_dir = root / "stores"
    work = root / "work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir()
    ops, iters = [], []
    folders = sorted(p for p in stores_dir.iterdir() if p.is_dir() and p.name != "extra")
    for folder in folders:
        print(f"  {folder.name}: operations", flush=True)
        for row in store_ops(folder, root / "manifest" / f"{folder.name}.txt", sample, seed, work):
            ops.append({"store": folder.name, **row})
        print(f"  {folder.name}: iteration", flush=True)
        iters.append({"store": folder.name, **iterate(folder)})
    print("  registry", flush=True)
    reg = registry_ops(stores_dir)
    shutil.rmtree(work)
    return {"ops": ops, "iteration": iters, "registry": reg}


def folder_growth(run: str, max_files: int, checkpoints: list[int], probes: int, seed: int) -> list[dict]:
    """Fill one leaf folder and measure at each checkpoint."""
    env.check_home()
    from datetime import datetime, timezone

    from mjooln import Atom, Store

    root = env.run_dir(run) / "folder"
    if root.exists():
        raise SystemExit(f"{root} exists; 'loadtest clean {run}' first or use another run name")
    store_dir = root / "store"
    store_dir.mkdir(parents=True)
    store = Store.create(str(store_dir), way=f"lt_{run}_folder", depth="year")
    rng = random.Random(seed)
    src = root / "src.json"
    payload = b'{"v": 1}\n'
    year = datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp()
    span = 365 * 86400

    def new_atom() -> "Atom":
        t = datetime.fromtimestamp(year + rng.uniform(0, span), tz=timezone.utc)
        return Atom("sensor__reading", time=t, space=uuid.UUID(int=rng.getrandbits(128), version=4))

    stored: list = []
    rows = []
    add_t = Timings("add")
    for target in sorted(c for c in checkpoints if c <= max_files):
        while len(stored) < target:
            a = new_atom()
            src.write_bytes(payload)
            with add_t.time():
                store.add(str(src), a, move=True)
            stored.append(a)
        probe = rng.sample(stored, min(probes, len(stored)))
        hit, miss, add = Timings("hit"), Timings("miss"), Timings("add")
        for a in probe:
            with hit.time():
                store.exists(a)
        for a in probe:
            m = miss_atom(a, rng)
            with miss.time():
                store.exists(m)
        recent = add_t.values[-min(probes, len(add_t.values)) :]
        add.values.extend(recent)
        it = iterate(store_dir)
        rows.append({
            "files_in_folder": target,
            "exists_hit_p50_us": hit.summary()["p50_us"],
            "exists_miss_p50_us": miss.summary()["p50_us"],
            "add_p50_us": add.summary()["p50_us"],
            "add_p99_us": add.summary()["p99_us"],
            "iter_s": it["iter_s"],
            "iter_rss_peak_mb": it["rss_peak_mb"],
        })
        print(rows[-1], flush=True)
    return rows
