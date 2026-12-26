"""Folder layout statistics for a store: folders and files per depth,
entries per folder, disk use. Reads the file system directly, not via
mjooln."""

import os
from pathlib import Path


def layout(folder: Path) -> dict:
    per_depth: dict[int, dict] = {}
    entries_per_folder: list[int] = []
    files_per_leaf: list[int] = []
    total_files = 0
    blocks = 0
    apparent = 0
    root = str(folder)

    stack = [(root, 0)]
    while stack:
        path, depth = stack.pop()
        n_files = n_dirs = 0
        with os.scandir(path) as it:
            for e in it:
                if e.name.startswith("."):
                    continue
                if e.is_dir(follow_symlinks=False):
                    n_dirs += 1
                    stack.append((e.path, depth + 1))
                else:
                    n_files += 1
                    st = e.stat(follow_symlinks=False)
                    blocks += st.st_blocks
                    apparent += st.st_size
        d = per_depth.setdefault(depth, {"depth": depth, "folders": 0, "files": 0})
        d["folders"] += 1
        d["files"] += n_files
        entries_per_folder.append(n_files + n_dirs)
        if n_files:
            files_per_leaf.append(n_files)
        total_files += n_files
        blocks += os.stat(path).st_blocks

    files_per_leaf.sort()
    entries_per_folder.sort()

    def pct(v: list[int], p: float) -> int:
        return v[min(len(v) - 1, int(p * len(v)))] if v else 0

    return {
        "files": total_files,
        "folders": sum(d["folders"] for d in per_depth.values()),
        "file_folders": len(files_per_leaf),
        "files_per_folder_p50": pct(files_per_leaf, 0.5),
        "files_per_folder_p99": pct(files_per_leaf, 0.99),
        "files_per_folder_max": files_per_leaf[-1] if files_per_leaf else 0,
        "folders_ge_1k": sum(1 for n in files_per_leaf if n >= 1000),
        "folders_ge_10k": sum(1 for n in files_per_leaf if n >= 10000),
        "max_entries": entries_per_folder[-1] if entries_per_folder else 0,
        "apparent_mb": round(apparent / 1e6, 1),
        "disk_mb": round(blocks * 512 / 1e6, 1),
        "per_depth": [per_depth[k] for k in sorted(per_depth)],
    }
