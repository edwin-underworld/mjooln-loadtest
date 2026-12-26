"""loadtest: generate data into mjooln stores and measure them.

Commands read as `loadtest <verb> <run>`; a run is one generated data
set under $LOADTEST_DATA/runs/<run> (default ~/loadtest-data).
"""

import argparse
import json
import platform
import re
import sys
from datetime import datetime
from pathlib import Path

from . import env  # sets MJOOLN__HOME before mjooln is imported
from .stats import csv, table

RESULTS = Path(__file__).resolve().parents[2] / "results"


def run_name(text: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9]{0,30}", text):
        raise argparse.ArgumentTypeError("run name: lowercase letters and digits, starting with a letter")
    return text


def machine() -> dict:
    import mjooln

    return {
        "date": datetime.now().isoformat(timespec="seconds"),
        "mjooln": getattr(mjooln, "__version__", "?"),
        "python": platform.python_version(),
        "machine": f"{platform.system()} {platform.release()} {platform.machine()}",
    }


def write_results(run: str, name: str, title: str, sections: list[tuple[str, list[dict]]], meta: dict) -> Path:
    out = RESULTS / run
    out.mkdir(parents=True, exist_ok=True)
    md = [f"# {title}", "", "```json", json.dumps(meta, indent=1, default=str), "```", ""]
    for heading, rows in sections:
        md += [f"## {heading}", "", table(rows), ""]
        slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
        (out / f"{name}-{slug}.csv").write_text(csv(rows))
    path = out / f"{name}.md"
    path.write_text("\n".join(md))
    return path


def cmd_generate(a: argparse.Namespace) -> None:
    from .generate import Params, generate

    p = Params(
        run=a.run,
        files=a.files,
        seed=a.seed,
        depths=tuple(a.depths.split(",")),
        ways=a.ways,
        years=a.years,
        hot_days=a.hot_days,
        hot_fraction=a.hot_fraction,
        median_bytes=a.median_bytes,
        extra_stores=a.extra_stores,
        extra_files=a.extra_files,
        max_gb=a.max_gb,
    )
    r = generate(p)
    print(f"{r['atoms']:,} atoms, {r['files']:,} files, {r['bytes'] / 1e6:.1f} MB in {r['elapsed_s']} s")
    print(table(r["timings"]))
    meta = {**machine(), **r["params"], "elapsed_s": r["elapsed_s"], "files_total": r["files"], "bytes": r["bytes"]}
    path = write_results(a.run, "generate", f"Generate: {a.run}", [("Timings", r["timings"])], meta)
    print(f"Wrote {path}")


def store_folders(run: str) -> list[Path]:
    stores = env.run_dir(run) / "stores"
    if not stores.exists():
        raise SystemExit(f"No run {run} at {stores}")
    return sorted(p for p in stores.iterdir() if p.is_dir() and p.name != "extra")


def cmd_info(a: argparse.Namespace) -> None:
    from .info import layout

    rows, depth_rows = [], []
    for folder in store_folders(a.run):
        lay = layout(folder)
        per_depth = lay.pop("per_depth")
        rows.append({"store": folder.name, **lay})
        depth_rows += [{"store": folder.name, **d} for d in per_depth]
    print(table(rows))
    print()
    print(table(depth_rows))
    path = write_results(a.run, "layout", f"Layout: {a.run}", [("Stores", rows), ("Per depth", depth_rows)], machine())
    print(f"Wrote {path}")


def cmd_measure(a: argparse.Namespace) -> None:
    from .measure import measure

    t0 = datetime.now()
    r = measure(a.run, a.sample, a.seed)
    sections = [("Operations", r["ops"]), ("Iteration", r["iteration"]), ("Registry", r["registry"])]
    for h, rows in sections:
        print(f"\n{h}\n{table(rows)}")
    meta = {**machine(), "run": a.run, "sample": a.sample, "seed": a.seed,
            "elapsed_s": round((datetime.now() - t0).total_seconds(), 1), "cache": "warm"}
    g = env.run_dir(a.run) / "generate.json"
    if g.exists():
        gen = json.loads(g.read_text())
        meta.update(atoms=gen["atoms"], files=gen["files"], extra_stores=len(gen["extra_stores"]))
    path = write_results(a.run, "measure", f"Measure: {a.run}", sections, meta)
    print(f"Wrote {path}")


def cmd_grow(a: argparse.Namespace) -> None:
    from .measure import folder_growth

    cps = [int(c) for c in a.checkpoints.split(",")]
    rows = folder_growth(a.run, a.max, cps, a.probes, a.seed)
    print(table(rows))
    meta = {**machine(), "run": a.run, "max": a.max, "probes": a.probes, "seed": a.seed,
            "layout": "one year-depth store, one way with two strands: all files in one leaf folder"}
    path = write_results(a.run, "grow", f"One folder growing: {a.run}", [("Growth", rows)], meta)
    print(f"Wrote {path}")


def cmd_adapt(a: argparse.Namespace) -> None:
    from .adapt import run

    variants = a.variants.split(",") if a.variants else None
    rows = run(a.run, a.files, a.seed, a.ways, a.probes, variants)
    print(table(rows))
    meta = {**machine(), "run": a.run, "files": a.files, "ways": a.ways, "probes": a.probes, "seed": a.seed,
            "times": "60% over 5 years, 20% on 10 busy days, 20% in one busy hour of those days",
            "note": "prototype layout in this repo, not mjooln; same code for fixed and adaptive"}
    path = write_results(a.run, "adapt", f"Adaptive depth: {a.run}", [("Layouts", rows)], meta)
    print(f"Wrote {path}")


def cmd_clean(a: argparse.Namespace) -> None:
    from .generate import clean

    clean(a.run)


def cmd_list(a: argparse.Namespace) -> None:
    if not env.RUNS.exists():
        return
    for run in sorted(env.RUNS.iterdir()):
        g = run / "generate.json"
        info = json.loads(g.read_text()) if g.exists() else {}
        print(f"{run.name:20} {info.get('files', '?'):>10} files  {info.get('bytes', 0) / 1e6:10.1f} MB")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="loadtest", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate a run: stores filled with random files")
    g.add_argument("run", type=run_name)
    g.add_argument("--files", type=int, required=True, help="atoms to add, spread over the stores")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--depths", default="year,month,day,hour", help="one store per depth (default %(default)s)")
    g.add_argument("--ways", type=int, default=50, help="ways per store (default %(default)s)")
    g.add_argument("--years", type=float, default=5.0, help="time span (default %(default)s)")
    g.add_argument("--hot-days", type=int, default=3, help="busy days per store (default %(default)s)")
    g.add_argument("--hot-fraction", type=float, default=0.2, help="share of files on busy days (default %(default)s)")
    g.add_argument("--median-bytes", type=int, default=1500, help="median file size (default %(default)s)")
    g.add_argument("--extra-stores", type=int, default=0, help="small extra stores, for registry/search (default 0)")
    g.add_argument("--extra-files", type=int, default=10, help="atoms per extra store (default %(default)s)")
    g.add_argument("--max-gb", type=float, default=40.0, help="refuse if the estimate exceeds this (default %(default)s)")
    g.set_defaults(func=cmd_generate)

    i = sub.add_parser("info", help="folder layout stats of a run's stores")
    i.add_argument("run", type=run_name)
    i.set_defaults(func=cmd_info)

    m = sub.add_parser("measure", help="time exists/get/remove/add, iteration and registry on a run")
    m.add_argument("run", type=run_name)
    m.add_argument("--sample", type=int, default=1000, help="atoms per store (default %(default)s)")
    m.add_argument("--seed", type=int, default=1)
    m.set_defaults(func=cmd_measure)

    gr = sub.add_parser("grow", help="fill one folder and measure as it grows")
    gr.add_argument("run", type=run_name)
    gr.add_argument("--max", type=int, default=50000, help="files in the folder at the end (default %(default)s)")
    gr.add_argument("--checkpoints", default="100,1000,2000,5000,10000,20000,50000,100000")
    gr.add_argument("--probes", type=int, default=500, help="lookups per checkpoint (default %(default)s)")
    gr.add_argument("--seed", type=int, default=1)
    gr.set_defaults(func=cmd_grow)

    ad = sub.add_parser("adapt", help="compare fixed and adaptive time depth (prototype layout)")
    ad.add_argument("run", type=run_name)
    ad.add_argument("--files", type=int, default=200000)
    ad.add_argument("--ways", type=int, default=3)
    ad.add_argument("--probes", type=int, default=2000)
    ad.add_argument("--variants", default="", help="comma-separated subset (default all)")
    ad.add_argument("--seed", type=int, default=1)
    ad.set_defaults(func=cmd_adapt)

    c = sub.add_parser("clean", help="remove a run's data and registry entries")
    c.add_argument("run", type=run_name)
    c.set_defaults(func=cmd_clean)

    ls = sub.add_parser("list", help="list runs")
    ls.set_defaults(func=cmd_list)

    a = ap.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main(sys.argv[1:])
