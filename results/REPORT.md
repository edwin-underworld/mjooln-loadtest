# mjooln Store load test (B8): report

2026-12-26 · mjooln 0.21.1 (PyPI) · Python 3.15.3 · Mac mini M4, 16 GB,
internal SSD (APFS) · single process · warm cache (see [Limits](#limits))

## Summary

1. **Lookups scan the leaf folder.** `exists`, `get` and `remove` list the
   whole leaf folder to find `<atom>[.<ext>]`, so they cost about 0.5 µs
   per file in that folder: 4.4 ms at 10 000 files, 62 ms at 100 000. An
   exact-name check takes **about 7 µs at any folder size**, even with
   the extension known. `add` already checks the exact name and stays
   flat at about 250–400 µs.
2. **Iteration time follows the folder count, not the file count.** At
   250 000 atoms per store, the year store iterates at 64 000 atoms/s and
   the hour store at 7 400/s. The hour store has 456 000 folders for
   262 000 files, because the strand folders sit under every time
   folder.
3. **Memory is modest:** peak RSS stays at about 41–66 MB in every run.
   The iterator holds one time partition at a time, so memory grows with
   the largest partition (+86 MB for 100 000 files in one folder).
4. **The registry and `search` scale fine at 1 000 stores:** `Store.named`
   takes 0.3 ms, `AtomFolder.ways()` 4 ms, `Store.search` 137 ms and
   `get_all` 235 ms.
5. **Adaptive depth works but isn't worth it for 1.0.** Splitting busy
   folders keeps every leaf under its threshold for about 13% more
   folders, and cuts the p99 scan in this test from 2.7 ms to 0.3 ms.
   But an exact-name lookup makes the folder size matter far less, and
   adaptive depth costs the property that the atom alone gives the path.
   **Recommendation:** keep fixed depth chosen at creation, add
   exact-name lookups, and give depth guidance (details below).

## What was measured

The `loadtest` CLI in this repo generates the data from a seed (see
`README.md`). Each run has one store per depth (year, month, day,
hour), 50 ways per store of 1–4 strands, and a few ways that get most of
the files. Times are spread over 5 years, with 20% of files packed into
3 busy days per store. Files are JSON, Markdown and binary, median
1.5 KB, with mixed extensions; 5% of atoms hold two files. Extra small
stores (20, 200 or 1 000) test the registry. mjooln's home was pointed at
`~/loadtest-data/home`.

| Run | Atoms in main stores | Files (all) | Extra stores | Generate | Results |
|---|---|---|---|---|---|
| s10k | 10 000 | 10 775 | 20 | 5 s | [`s10k/`](s10k/) |
| s100k | 100 000 | 107 173 | 200 | 51 s | [`s100k/`](s100k/) |
| s1m | 1 000 000 | 1 060 394 | 1 000 | 592 s | [`s1m/`](s1m/) |
| grow | one folder, up to 100 000 | | | 140 s | [`grow/`](grow/) |
| adapt | 200 000 per layout, 7 layouts | | | | [`adapt/`](adapt/) |

`measure` takes 1 000 atoms per store. It times `exists` for atoms that
are stored and for atoms that aren't (same way and time, so the same
folder, but another space). It then times `get`, `remove` and re-`add`
by copy, which leaves the store as it was. It times a full iteration in a
fresh process, recording peak RSS, and the registry calls.

## Results

### add

| Store depth | p50 at 10k | p50 at 1M | p99 at 1M |
|---|---|---|---|
| year | 270 µs | 278 µs | 1.1 ms |
| month | 291 µs | 281 µs | 1.2 ms |
| day | 329 µs | 318 µs | 3.0 ms |
| hour | 367 µs | 383 µs | 3.4 ms |

That is about 2 600–3 600 adds/s per call in one process, or about
1 800 atoms/s end to end, including making and writing each source file. The median doesn't change with store size. Deeper stores
cost more because more folders are created. At 1M the p99 grows and
single adds reach 0.3 s; this looks like file system stalls (see the
cache note under [Limits](#limits)). `add` doesn't depend on folder size:
it was 250 µs with 100 000 files in the folder.

### exists, get, remove: folder size is what counts

The same file names in one folder ([`grow/grow.md`](grow/grow.md)):

| Files in the folder | exists p50 | iteration of the store | iteration peak RSS |
|---|---|---|---|
| 100 | 66 µs | 1 ms | 42 MB |
| 1 000 | 441 µs | 13 ms | 41 MB |
| 10 000 | 4.4 ms | 138 ms | 48 MB |
| 100 000 | 62 ms | 1.5 s | 128 MB |

There is no cliff at 10 000. APFS copes, and the cost grows linearly
from the scan in `Store._files`. Measuring `exists`, and so `get` and
`remove`, from stored atoms (the samples land on busy folders more
often, as real lookups would):

| exists (stored atom), p50 / p99 | 10k | 100k | 1M |
|---|---|---|---|
| year (largest folder 13 257 at 1M) | 35 µs / 99 µs | 133 µs / 689 µs | 2.3 ms / 43 ms |
| month | 29 / 46 µs | 38 / 242 µs | 470 µs / 12 ms |
| day | 27 / 47 µs | 33 / 236 µs | 253 µs / 10 ms |
| hour (largest folder 194) | 32 / 44 µs | 32 / 41 µs | 217 µs / 1.9 ms |

At 1M even the hour store slows down, though its folders are tiny. The
run has about 1.9M files and folders, far more than the 252 000 the
kernel keeps cached (`kern.maxvnodes`), so a first lookup often reads
metadata from disk. The test for atoms that aren't stored ran right
after, in the same folders, and stays at 18 µs p50 in the hour store.
The same will happen to any store larger than that cache.

In the prototype, the exact-name check ([`adapt/adapt.md`](adapt/adapt.md),
column `exists_probe`) takes 7–12 µs p50 in every layout, against
35–367 µs for the scan. Note that `exists(atom, "csv")` scans too, even
though the full name is known.

### Iteration

| Store | 1M: atoms/s | time | folders / files | peak RSS | first atom after |
|---|---|---|---|---|---|
| year | 63 980 | 3.9 s | 637 / 262 480 | 66 MB | 64 ms |
| month | 52 710 | 4.7 s | 6 104 / 262 601 | 50 MB | 3 ms |
| day | 18 006 | 13.9 s | 125 164 / 262 342 | 49 MB | 3 ms |
| hour | 7 433 | 33.6 s | 455 760 / 262 430 | 41 MB | 1 ms |

The rates are similar at 100k (66k, 51k, 24k and 14k atoms/s), so the
cost per folder is what grows. In the hour store, iteration slows from
14 000 atoms/s at 100k to 7 400 at 1M, probably the same metadata cache
effect. The first atom comes only after the whole first time partition
has been read and sorted (64 ms for a year partition here).

### Folders and disk

With strands under every time folder, the folder count is about
(time folders) × (ways in use). For each 1M-run store:

| Store | folders | largest folder | folders ≥ 1 000 files | disk / file sizes |
|---|---|---|---|---|
| year | 637 | 13 257 | 56 (3 ≥ 10 000) | 1 712 / 1 004 MB |
| month | 6 104 | 4 734 | 12 | 1 714 / 1 008 MB |
| day | 125 164 | 3 955 | 9 | 1 706 / 998 MB |
| hour | 455 760 | 194 | 0 | 1 717 / 1 009 MB |

Disk use is about 1.7× the files' size, because small files fill 4 KiB
blocks. Folders hardly count on APFS (`disk_mb` includes them). Deleting
the 1M run (`rmtree`, 1.9M entries) took 4.5 minutes. `AtomFolder.empty`
on a big store will be just as slow.

### Registry and search

| | 24 stores | 204 | 1 004 |
|---|---|---|---|
| `Store.search(root)` p50 | 3.3 ms | 28 ms | 137 ms |
| `AtomFolder.get_all()` p50 | 11 ms | 50 ms | 235 ms |
| `AtomFolder.ways()` p50 | 0.1 ms | 0.8 ms | 4 ms |
| `Store.named(way)` p50 | 0.26 ms | 0.31 ms | 0.30 ms |

Everything grows linearly and stays cheap. `search` doesn't descend into
stores, so the size of the stores doesn't matter. Its cost is the folders
*around* them, so the default root (the whole home folder) will cost
more on a full machine.

## Adaptive depth experiment

This was a prototype layout in this repo, not a mjooln change
(`src/mjooln_loadtest/adapt.py`). A leaf folder (time + strands) that
grows past a threshold is split into subfolders by the next time level,
and a hidden `.split` marker records that. A lookup follows the markers
from the base depth. The fixed depths ran through the same code, so the
comparison is like for like. The data was 200 000 files with bursty
times: 60% over 5 years, 20% on 10 busy days, 20% in one busy hour of
those days, with 3 ways.

| Layout | adds/s | splits | folders | leaf p50 / p99 / max | scan p50 / p99 | exact name p50 | iterate |
|---|---|---|---|---|---|---|---|
| fixed month | 6 736 | 0 | 495 | 569 / 5 601 / 5 613 | 367 µs / 3.2 ms | 7 µs | 2.7 s |
| fixed day | 6 518 | 0 | 14 684 | 18 / 49 / 4 535 | 46 µs / 2.6 ms | 7 µs | 3.0 s |
| fixed hour | 5 138 | 0 | 233 029 | 1 / 7 / 2 442 | 35 µs / 1.2 ms | 13 µs | 8.1 s |
| fixed minute | 3 864 | 0 | 590 407 | 1 / 13 / 58 | 38 µs / 0.3 ms | 12 µs | 23.4 s |
| adaptive month, 1 000 | 4 692 | 128 | 4 783 | 34 / 542 / 939 | 48 µs / 0.4 ms | 9 µs | 2.8 s |
| adaptive day, 1 000 | 5 685 | 50 | 16 604 | 21 / 97 / 794 | 40 µs / 0.3 ms | 7 µs | 3.0 s |
| adaptive day, 5 000 | 6 588 | 0 | 14 684 | 18 / 49 / 4 535 | 45 µs / 2.7 ms | 7 µs | 3.0 s |

What it shows:

- Adaptive day at a threshold of 1 000 does what it should. Leaves stay
  under 1 000 files and the p99 scan drops tenfold, for 13% more folders
  and the same iteration time. A fixed depth fine enough to bound the
  busy hour (minute) needs 40× the folders and iterates 8× slower.
- Splits cost little in total (5–12 s over 200 000 adds), but each one
  stalls one `add` while up to a threshold's worth of files move.
- An exact-name lookup gives most of the benefit without any of it: the
  largest fixed-month folder answers in 7 µs.

What it would cost in mjooln:

- **The path is no longer a function of the atom.** Today any tool can
  compute where an atom lives, and the iterator skips files that are
  "not where their atom puts them". With splits, the location depends
  on the store's history, and both of those rules have to change.
- **Concurrent writers need a lock.** The `O_EXCL` marker stops two
  splitters, but not a writer that saw no marker and then puts its file
  in the parent while a split moves files out. That file is lost to
  readers that trust `.split`. Fixing it needs a lock around add and
  split, or a recheck-and-move step after the split.
- **Crash recovery.** A crash mid-split leaves `.splitting` with files
  in both places. Readers can cope (the prototype looks in both), but
  something has to finish the split later.
- **Counting.** The threshold needs a file count per leaf. The prototype
  keeps it in memory, counted once per process. A real store needs a
  scan on every add (bounded by the threshold) or a counter file, which
  adds another thing to keep consistent.

**Recommendation:** don't build adaptive depth for 1.0. Instead:

1. Add exact-name lookups (below). Then folder size matters mainly for
   iteration and outside tools, not for lookups.
2. Keep fixed depth chosen at creation, with guidance: pick the depth
   where the expected files per way per period stay under about 1 000
   at the busy end. Roughly: below ~1 000 per year use `year`, below
   ~1 000 per month `month`, below ~1 000 per day `day` (the default),
   and finer only for high-rate data. Don't go finer than needed:
   iteration slows with every extra folder level.
3. Treat "change the depth of an existing store" (already listed as not
   implemented) as the escape hatch: an offline re-layout, not something
   that happens during writes.

## Follow-ups for mjooln

1. **Exact-name lookups (1.0, small).** When `extension` is given,
   `exists`/`get`/`remove` can check `<leaf>/<atom>.<ext>` with
   `os.path.lexists` instead of scanning (about 7 µs instead of
   0.5 µs × folder size). For `extension=None`, a scan is needed to find
   the files of an atom. Options: keep the scan but stop at the first
   match in `exists`, or document that the extension makes lookups fast.
2. **Depth guidance in the store README** (1.0, docs), from the table
   above.
3. **Iteration with time bounds** (already in the backlog). The cost is
   per folder, so a bounded iterator that skips time folders outside the
   range would turn most queries from seconds into milliseconds. It
   would also cut the time to first atom, which now costs one whole
   partition.
4. **Strand folders under time folders** (layout question, before 1.0).
   They multiply folders: 1.7 per file in the 1M hour store. The other
   order (`<strands>/<time>`) gives far fewer folders per way and cheap
   iteration per way, but iterating in time order across ways would need
   a merge of the ways. This is worth a decision before 1.0, since it
   fixes the on-disk format.
5. **Bulk delete.** `empty` on a 1M-file store takes minutes. Consider
   logging progress, or rename-then-delete so the store is usable at once.
6. **Metrics hook** (long-term goal). This test had to time from outside;
   timings for add, lookup and split from inside would have been
   simpler.

## Limits

- **Warm cache only.** Clearing the file system cache needs `sudo purge`,
  which this account can't run. At 1M the metadata cache is overrun
  anyway, so those runs are partly cold.
- One process, no concurrent writers measured.
- The external HDD part was skipped (it needs a drive attached).
- Each size ran once (seed 1), with no repeats or error bars. Small
  differences (under about 20%) between runs aren't meaningful.
