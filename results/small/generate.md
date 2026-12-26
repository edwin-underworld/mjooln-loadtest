# Generate: small

```json
{
 "date": "2026-12-26T14:15:14",
 "mjooln": "0.21.1",
 "python": "3.15.3",
 "machine": "Darwin 27.2.0 arm64",
 "run": "small",
 "files": 4000,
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
 "extra_stores": 20,
 "extra_files": 10,
 "max_gb": 40.0,
 "elapsed_s": 2.0,
 "files_total": 4438,
 "bytes": 17319110
}
```

## Timings

| op | n | total_s | mean_us | p50_us | p90_us | p99_us | max_us |
|---|---|---|---|---|---|---|---|
| store_create | 24 | 0.015 | 643.8 | 582.0 | 879.2 | 1302.4 | 1302.4 |
| add_move:year | 1059 | 0.31 | 292.8 | 259.0 | 365.5 | 456.8 | 12027.5 |
| add_move:month | 1072 | 0.332 | 309.4 | 287.5 | 390.0 | 506.6 | 6674.9 |
| add_move:day | 1051 | 0.355 | 338.2 | 319.1 | 425.0 | 537.5 | 5646.7 |
| add_move:hour | 1046 | 0.385 | 368.4 | 357.8 | 469.6 | 611.7 | 699.9 |
| add_move:extra | 210 | 0.08 | 381.1 | 370.0 | 473.2 | 607.5 | 632.6 |
