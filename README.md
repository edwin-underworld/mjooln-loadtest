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
