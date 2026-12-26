# Adaptive depth: adapt

```json
{
 "date": "2026-12-26T14:52:08",
 "mjooln": "0.21.1",
 "python": "3.15.3",
 "machine": "Darwin 27.2.0 arm64",
 "run": "adapt",
 "files": 200000,
 "ways": 3,
 "probes": 2000,
 "seed": 1,
 "times": "60% over 5 years, 20% on 10 busy days, 20% in one busy hour of those days",
 "note": "prototype layout in this repo, not mjooln; same code for fixed and adaptive"
}
```

## Layouts

| layout | files | adds_per_s | splits | split_s | folders | leaf_folders | files_per_leaf_p50 | files_per_leaf_p99 | files_per_leaf_max | exists_scan_p50_us | exists_scan_p99_us | exists_probe_p50_us | exists_probe_p99_us | iter_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed_month | 200000 | 6736 | 0 | 0.0 | 495 | 183 | 569 | 5601 | 5613 | 366.5 | 3215.5 | 7.1 | 12.2 | 2.69 |
| fixed_day | 200000 | 6518 | 0 | 0.0 | 14684 | 5481 | 18 | 49 | 4535 | 45.6 | 2638.9 | 7.2 | 12.4 | 2.98 |
| fixed_hour | 200000 | 5138 | 0 | 0.0 | 233029 | 74565 | 1 | 7 | 2442 | 34.6 | 1215.5 | 12.5 | 20.0 | 8.06 |
| fixed_minute | 200000 | 3864 | 0 | 0.0 | 590407 | 143705 | 1 | 13 | 58 | 38.3 | 286.0 | 11.8 | 135.5 | 23.38 |
| adaptive_month_t1000 | 200000 | 4692 | 128 | 11.96 | 4783 | 4343 | 34 | 542 | 939 | 47.5 | 395.5 | 8.6 | 13.0 | 2.79 |
| adaptive_day_t1000 | 200000 | 5685 | 50 | 4.59 | 16604 | 7351 | 21 | 97 | 794 | 39.7 | 284.0 | 7.2 | 13.0 | 3.03 |
| adaptive_day_t5000 | 200000 | 6588 | 0 | 0.0 | 14684 | 5481 | 18 | 49 | 4535 | 44.7 | 2691.4 | 7.2 | 12.0 | 2.97 |
