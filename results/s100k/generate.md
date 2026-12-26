# Generate: s100k

```json
{
 "date": "2026-12-26T14:22:30",
 "mjooln": "0.21.1",
 "python": "3.15.3",
 "machine": "Darwin 27.2.0 arm64",
 "run": "s100k",
 "files": 100000,
 "seed": 1,
 "depths": [
  "year",
  "month",
  "day",
  "hour"
 ],
 "ways": 50,
 "years": 5.0,
 "hot_days": 3,
 "hot_fraction": 0.2,
 "median_bytes": 1500,
 "sigma": 1.4,
 "max_bytes": 2097152,
 "second_file": 0.05,
 "extra_stores": 200,
 "extra_files": 10,
 "max_gb": 40.0,
 "elapsed_s": 50.7,
 "files_total": 107173,
 "bytes": 409834914
}
```

## Timings

| op | n | total_s | mean_us | p50_us | p90_us | p99_us | max_us |
|---|---|---|---|---|---|---|---|
| store_create | 204 | 0.128 | 627.4 | 573.8 | 791.5 | 973.6 | 1145.5 |
| add_move:year | 26256 | 8.069 | 307.3 | 274.9 | 336.8 | 415.5 | 15542.1 |
| add_move:month | 26265 | 8.339 | 317.5 | 278.8 | 348.4 | 446.0 | 16121.6 |
| add_move:day | 26220 | 9.111 | 347.5 | 314.8 | 393.3 | 498.9 | 16223.0 |
| add_move:hour | 26319 | 10.09 | 383.4 | 354.7 | 445.0 | 566.8 | 16735.0 |
| add_move:extra | 2113 | 0.886 | 419.2 | 403.2 | 508.1 | 618.3 | 12207.5 |
