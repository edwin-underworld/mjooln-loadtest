# Generate: s1m

```json
{
 "date": "2026-12-26T14:33:01",
 "mjooln": "0.21.1",
 "python": "3.15.3",
 "machine": "Darwin 27.2.0 arm64",
 "run": "s1m",
 "files": 1000000,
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
 "extra_stores": 1000,
 "extra_files": 10,
 "max_gb": 40.0,
 "elapsed_s": 591.7,
 "files_total": 1060394,
 "bytes": 4057806753
}
```

## Timings

| op | n | total_s | mean_us | p50_us | p90_us | p99_us | max_us |
|---|---|---|---|---|---|---|---|
| store_create | 1004 | 0.6 | 597.3 | 556.4 | 751.0 | 862.7 | 1263.0 |
| add_move:year | 262480 | 91.426 | 348.3 | 278.1 | 361.3 | 1056.7 | 271597.8 |
| add_move:month | 262601 | 94.928 | 361.5 | 281.0 | 374.8 | 1236.7 | 169229.1 |
| add_move:day | 262342 | 117.784 | 449.0 | 318.2 | 502.2 | 3001.6 | 300565.2 |
| add_move:hour | 262430 | 140.499 | 535.4 | 382.8 | 593.0 | 3448.9 | 348490.3 |
| add_move:extra | 10541 | 4.464 | 423.5 | 409.1 | 514.3 | 637.4 | 13584.7 |
