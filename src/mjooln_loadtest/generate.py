"""Generate random content into a set of mjooln stores.

Everything follows from the seed: the same parameters and seed give the
same atoms, ways, times, sizes and bytes.
"""

import json
import math
import random
import shutil
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import env
from .stats import Timings

WORDS = """
air alpha amber arc ash atlas aura beam bell birch bloom bolt brook cable
canal cargo cedar chart cloud coast comet coral crane creek crest dawn delta
depot dew drift dune echo ember fern field flint flow fog forge frost gale
garden gate glade grain grove gust harbor haze heath helix hill hive inlet
iris iron isle jade jet kelp kiln lake lance larch leaf ledger light lime
loch lumen lynx maple marsh mesa meter mill mint mist moss moth node north
oak ocean onyx orbit otter peak pearl pine plain pond prism pulse quartz
quay rain raven reed reef ridge river robin rock root sage salt sand shore
signal slate snow solar spark spring spruce star stone storm stream summit
swift tide timber trail tundra vale valley vapor vault wave willow wind
wren yarrow zenith zephyr
""".split()

# File kinds: (kind, weight, extension choices)
KINDS = (
    ("json", 0.4, (("json",),)),
    ("md", 0.4, (("md",),)),
    ("bin", 0.2, (("bin",), ("dat",), (), ("1", "bin"))),
)
END = datetime(2026, 12, 1, tzinfo=timezone.utc)


@dataclass
class Params:
    run: str
    files: int
    seed: int = 1
    depths: tuple[str, ...] = ("year", "month", "day", "hour")
    ways: int = 50
    years: float = 5.0
    hot_days: int = 3
    hot_fraction: float = 0.2
    median_bytes: int = 1500
    sigma: float = 1.4
    max_bytes: int = 2 * 1024 * 1024
    second_file: float = 0.05
    extra_stores: int = 0
    extra_files: int = 10
    max_gb: float = 40.0


@dataclass
class StorePlan:
    name: str
    way: str
    depth: str
    ways: list[str]
    weights: list[float]
    hot: list[datetime] = field(default_factory=list)


def store_way(run: str, name: str) -> str:
    return f"lt_{run}_{name}"


def make_way(rng: random.Random) -> str:
    strands = rng.choices((1, 2, 3, 4), weights=(0.3, 0.35, 0.25, 0.1))[0]
    return "__".join(
        "_".join(rng.sample(WORDS, rng.choice((1, 1, 2)))) for _ in range(strands)
    )


def make_plan(p: Params, rng: random.Random, name: str, depth: str, nways: int) -> StorePlan:
    ways: list[str] = []
    while len(ways) < nways:
        w = make_way(rng)
        if w not in ways:
            ways.append(w)
    # Zipf-like popularity: a few ways get most files
    weights = [1 / (i + 1) for i in range(nways)]
    span = p.years * 365.25 * 86400
    hot = [
        (END - timedelta(seconds=rng.uniform(0, span))).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        for _ in range(p.hot_days)
    ]
    return StorePlan(name, store_way(p.run, name), depth, ways, weights, hot)


def make_time(p: Params, plan: StorePlan, rng: random.Random) -> datetime:
    if plan.hot and rng.random() < p.hot_fraction:
        day = rng.choice(plan.hot)
        return day + timedelta(microseconds=rng.randrange(86400 * 10**6))
    span_us = int(p.years * 365.25 * 86400 * 10**6)
    return END - timedelta(microseconds=rng.randrange(span_us))


def make_space(rng: random.Random) -> uuid.UUID:
    return uuid.UUID(int=rng.getrandbits(128), version=4)


def make_size(p: Params, rng: random.Random) -> int:
    size = rng.lognormvariate(math.log(p.median_bytes), p.sigma)
    return max(16, min(p.max_bytes, int(size)))


def make_content(kind: str, size: int, way: str, rng: random.Random) -> bytes:
    if kind == "bin":
        return rng.randbytes(size)
    if kind == "json":
        doc = {
            "way": way,
            "n": rng.randrange(10**6),
            "tags": rng.sample(WORDS, 3),
            "values": [round(rng.uniform(-1000, 1000), 4) for _ in range(max(1, size // 11))],
        }
        return json.dumps(doc).encode()
    words = rng.choices(WORDS, k=max(1, size // 6))
    lines = [f"# {' '.join(words[:3]).title()}", ""]
    for i in range(0, len(words), 14):
        lines.append(" ".join(words[i : i + 14]))
    return ("\n".join(lines) + "\n").encode()


def estimate_bytes(p: Params) -> int:
    """Rough disk estimate: mean lognormal size, rounded up to 4 KiB
    blocks, plus folders."""
    mean = p.median_bytes * math.exp(p.sigma**2 / 2)
    per_file = max(4096, mean) + 4096 * 0.5
    total_files = p.files * (1 + p.second_file) + p.extra_stores * p.extra_files
    return int(total_files * per_file)


def check_disk(p: Params) -> None:
    est = estimate_bytes(p)
    free = shutil.disk_usage(env.DATA if env.DATA.exists() else Path.home()).free
    if est > p.max_gb * 1e9:
        raise SystemExit(f"Estimated {est / 1e9:.1f} GB exceeds --max-gb {p.max_gb}")
    if free - est < 100e9:
        raise SystemExit(
            f"Estimated {est / 1e9:.1f} GB would leave under 100 GB free ({free / 1e9:.0f} GB free now)"
        )
    print(f"Estimated disk use {est / 1e9:.2f} GB, {free / 1e9:.0f} GB free")


def generate(p: Params) -> dict:
    env.check_home()
    from mjooln import Atom, Store

    root = env.run_dir(p.run)
    if root.exists():
        raise SystemExit(f"Run {p.run} exists at {root}. Use 'loadtest clean {p.run}' first.")
    check_disk(p)
    stores_dir = root / "stores"
    manifest_dir = root / "manifest"
    staging = root / "staging"
    for d in (stores_dir, manifest_dir, staging):
        d.mkdir(parents=True)

    rng = random.Random(p.seed)
    plans = [make_plan(p, rng, d, d, p.ways) for d in p.depths]
    extra = [
        make_plan(p, rng, f"extra{i:04d}", "day", 5) for i in range(p.extra_stores)
    ]

    create = Timings("store_create")
    stores = {}
    for plan in plans + extra:
        folder = stores_dir / ("extra" if plan.name.startswith("extra") else "") / plan.name
        folder.mkdir(parents=True)
        with create.time():
            stores[plan.name] = Store.create(str(folder), way=plan.way, depth=plan.depth)

    add = {plan.name: Timings(f"add_move:{plan.name}") for plan in plans + extra}
    manifests = {plan.name: open(manifest_dir / f"{plan.name}.txt", "w") for plan in plans + extra}
    counts = {"files": 0, "atoms": 0, "bytes": 0}
    started = time.perf_counter()

    def put(plan: StorePlan) -> None:
        way = rng.choices(plan.ways, weights=plan.weights)[0]
        atom = Atom(way, time=make_time(p, plan, rng), space=make_space(rng))
        kind = rng.choices([k[0] for k in KINDS], weights=[k[1] for k in KINDS])[0]
        exts = [rng.choice(k[2]) for k in KINDS if k[0] == kind][0]
        files = [(kind, exts)]
        if rng.random() < p.second_file:
            files.append(("md", ("md",)) if kind != "md" else ("json", ("json",)))
        for kind, exts in files:
            size = make_size(p, rng)
            data = make_content(kind, size, way, rng)
            src = staging / ".".join(("src", *exts))
            src.write_bytes(data)
            t0 = time.perf_counter()
            stores[plan.name].add(str(src), atom, move=True)
            add[plan.name].add(time.perf_counter() - t0)
            manifests[plan.name].write(f"{atom}\t{'.'.join(exts)}\n")
            counts["files"] += 1
            counts["bytes"] += len(data)
        counts["atoms"] += 1

    step = max(1, p.files // 10)
    for i in range(p.files):
        put(plans[i % len(plans)])
        if (i + 1) % step == 0:
            el = time.perf_counter() - started
            print(f"  {i + 1:>10,} atoms  {el:7.1f} s  {(i + 1) / el:8.0f}/s", flush=True)
    for plan in extra:
        for _ in range(p.extra_files):
            put(plan)

    for f in manifests.values():
        f.close()
    staging.rmdir()
    elapsed = time.perf_counter() - started

    result = {
        "params": asdict(p),
        "elapsed_s": round(elapsed, 1),
        **counts,
        "stores": [
            {"name": pl.name, "way": pl.way, "depth": pl.depth, "ways": pl.ways}
            for pl in plans
        ],
        "extra_stores": [pl.way for pl in extra],
        "timings": [create.summary()]
        + [add[pl.name].summary() for pl in plans]
        + ([merge(f"add_move:extra", [add[pl.name] for pl in extra]).summary()] if extra else []),
    }
    (root / "generate.json").write_text(json.dumps(result, indent=1, default=str))
    return result


def merge(name: str, timings: list[Timings]) -> Timings:
    out = Timings(name)
    for t in timings:
        out.values.extend(t.values)
    return out


def clean(run: str) -> None:
    """Remove a run's data and its stores' registry entries."""
    root = env.run_dir(run)
    if root.exists():
        if not env.inside_data(root):
            raise SystemExit(f"Refusing to remove {root}: not inside {env.DATA}")
        shutil.rmtree(root)
        print(f"Removed {root}")
    registry = env.HOME / "atom"
    if registry.exists():
        n = 0
        for entry in registry.iterdir():
            if entry.name.startswith(f"lt_{run}_") and env.inside_data(entry):
                shutil.rmtree(entry)
                n += 1
        print(f"Removed {n} registry entries")


def disk_free_gb() -> float:
    return shutil.disk_usage(Path.home()).free / 1e9

