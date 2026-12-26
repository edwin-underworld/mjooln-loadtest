# Generate: s10k

```json
{
 "date": "2026-12-26T14:21:18",
 "mjooln": "0.21.1",
 "python": "3.15.3",
 "machine": "Darwin 27.2.0 arm64",
 "run": "s10k",
 "files": 10000,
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
 "elapsed_s": 5.1,
 "files_total": 10775,
 "bytes": 40847457
}
```

## Timings

| op | n | total_s | mean_us | p50_us | p90_us | p99_us | max_us |
|---|---|---|---|---|---|---|---|
| store_create | 24 | 0.014 | 596.6 | 563.2 | 628.3 | 1271.6 | 1271.6 |
| add_move:year | 2640 | 0.813 | 307.8 | 270.0 | 351.5 | 435.2 | 12272.7 |
| add_move:month | 2643 | 0.821 | 310.7 | 290.7 | 376.1 | 512.3 | 10642.8 |
| add_move:day | 2642 | 0.906 | 342.8 | 328.6 | 421.1 | 524.8 | 7835.1 |
| add_move:hour | 2638 | 1.026 | 388.9 | 366.9 | 467.3 | 598.4 | 11506.4 |
| add_move:extra | 212 | 0.087 | 409.0 | 402.1 | 536.5 | 587.1 | 644.6 |
