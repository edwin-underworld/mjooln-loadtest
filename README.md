# mjooln-loadtest

Load test for [mjooln](https://pypi.org/project/mjooln/)'s `Store`:
generates random JSON, Markdown and binary files into stores of different
time depths and measures how the store behaves as the file count grows.

```sh
uv sync
uv run loadtest generate small --files 4000 --extra-stores 20 --seed 1
uv run loadtest info small      # folder/file counts per depth, disk use
uv run loadtest list
uv run loadtest clean small     # removes the data and registry entries
```

Generated data goes to `~/loadtest-data` (override with `LOADTEST_DATA`),
never into the repo. mjooln's registry is pointed at
`~/loadtest-data/home` via `MJOOLN__HOME`, so the real `~/.mjooln` is not
touched. Small summaries are written to `results/<run>/`.

Same parameters and seed give the same data.

## Commands

| Command | What it does |
|---|---|
| `loadtest generate <run> --files N` | fill one store per depth with random files |
| `loadtest info <run>` | folders and files per depth, entries per folder, disk use |
| `loadtest measure <run>` | exists/get/remove/add on a sample, iteration and memory, registry |
| `loadtest grow <run>` | fill one folder to 100k files, measuring as it grows |
| `loadtest adapt <run>` | fixed vs adaptive time depth (prototype layout, not mjooln) |
| `loadtest list` / `loadtest clean <run>` | list runs / remove a run's data and registry entries |

Findings: [`results/REPORT.md`](results/REPORT.md).
