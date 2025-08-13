#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sort a preload file list by access order parsed from kernel logs.

Inputs
------
1) Access log file (e.g., dmesg lines with "inode=... file=...")
   Example lines:
   [ 2537.221120] lxc_file: [PF] pid=24394 comm=network inode=128292 offset=0x4a9000 addr=0x7b1f85a6e8 file=split_config.arm64_v8a.apk
   [ 2537.221159] lxc_file: [PF] pid=24394 comm=network inode=128292 offset=0x403000 addr=0x7b1f7b4808 file=split_config.arm64_v8a.apk
   [ 2537.221193] lxc_file: [PF] pid=24302 comm=com.ubercab inode=175646 offset=0x5cb6000 addr=0x7b3d4b99ec file=base.apk

2) Preload set file: a newline-separated list of absolute file paths on device.

Optional
--------
- An inode map file (two columns: "<inode> <abs_path>") to avoid adb calls.
- Or pass --build-inode-map to query each path via adb: `stat -c '%i %n'`.

Output
------
- Sorted preload list to stdout (or to --out path).
- Optional CSV with ranking rationale via --csv.

Usage
-----
python sort_preload_by_access.py --access access.log --preload preload.txt --out sorted.txt \
    --build-inode-map
# Or, if you already have an inode map file produced earlier:
python sort_preload_by_access.py --access access.log --preload preload.txt --inode-map inode_map.txt --out sorted.txt

Notes
-----
- Ordering is by the *first* occurrence of each file's inode in the access log.
- If inode is unavailable, falls back to basename order from access log; remaining keep original order.
- Works best when device and logs come from the same boot/session so inode numbers match.
"""

import argparse
import os
import re
import subprocess
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

LINE_RE = re.compile(r'inode=(\d+).*?file=([^\s]+)')

def parse_access_log(path: str) -> Tuple[Dict[int, int], Dict[str, int]]:
    """
    Returns:
        inode_first_idx: inode -> first index seen
        basename_first_idx: basename -> first index seen
    """
    inode_first_idx: Dict[int, int] = {}
    basename_first_idx: Dict[str, int] = {}
    idx = 0
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            m = LINE_RE.search(line)
            if not m:
                continue
            inode = int(m.group(1))
            fname = m.group(2)
            base = os.path.basename(fname)
            if inode not in inode_first_idx:
                inode_first_idx[inode] = idx
            if base not in basename_first_idx:
                basename_first_idx[base] = idx
            idx += 1
    return inode_first_idx, basename_first_idx

def read_preload_list(path: str) -> List[str]:
    out = []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith('#'):
                continue
            out.append(s)
    return out

def build_inode_map_with_adb(paths: List[str]) -> Dict[str, int]:
    """
    For each absolute path on device, get inode via adb stat.
    Returns: path -> inode
    """
    mapping: Dict[str, int] = {}
    for p in paths:
        # Quote the path for safety; rely on single quotes and escape single quotes inside (rare)
        q = p.replace("'", "'\"'\"'")
        cmd = ["adb", "shell", "su", "-c", f"stat -c '%i' '{q}'"]
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, text=True, timeout=5)
            inode_str = res.stdout.strip().splitlines()[-1].strip()
            inode = int(inode_str)
            mapping[p] = inode
        except Exception as e:
            # Leave unmapped; we'll fall back to basename
            sys.stderr.write(f"[warn] failed to stat inode for {p}: {e}\n")
    return mapping

def load_inode_map_file(path: str) -> Dict[str, int]:
    """
    Reads lines of form "<inode> <abs_path>"
    Reverse to path->inode mapping
    """
    mapping: Dict[str, int] = {}
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith('#'):
                continue
            parts = s.split(maxsplit=1)
            if len(parts) != 2:
                continue
            inode_s, fullpath = parts
            try:
                inode = int(inode_s)
                mapping[fullpath] = inode
            except ValueError:
                continue
    return mapping

def write_inode_map_file(path: str, mapping: Dict[str, int]) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        for p, inode in mapping.items():
            f.write(f"{inode} {p}\n")

def sort_preload(access_log: str,
                 preload_list: str,
                 out_path: Optional[str] = None,
                 csv_path: Optional[str] = None,
                 inode_map_file: Optional[str] = None,
                 build_inode_map: bool = False,
                 save_inode_map_to: Optional[str] = None) -> List[str]:
    inode_first_idx, basename_first_idx = parse_access_log(access_log)
    preload_paths = read_preload_list(preload_list)

    # Build or load path->inode mapping
    path_to_inode: Dict[str, int] = {}
    if inode_map_file:
        path_to_inode.update(load_inode_map_file(inode_map_file))
    if build_inode_map:
        # Fill missing only to avoid re-querying existing entries
        need = [p for p in preload_paths if p not in path_to_inode]
        newmap = build_inode_map_with_adb(need)
        path_to_inode.update(newmap)
        if save_inode_map_to:
            write_inode_map_file(save_inode_map_to, path_to_inode)

    # Compute keys
    LARGE = 10**12
    keys = []
    for i, p in enumerate(preload_paths):
        inode_idx = LARGE
        base_idx = LARGE
        inode_val = path_to_inode.get(p)
        if inode_val is not None:
            inode_idx = inode_first_idx.get(inode_val, LARGE)
        base = os.path.basename(p)
        base_idx = basename_first_idx.get(base, LARGE)
        key = (inode_idx, base_idx, i)  # strict precedence: inode order -> basename order -> original
        keys.append((key, p, inode_val))

    keys.sort(key=lambda t: t[0])
    sorted_paths = [p for _, p, _ in keys]

    # Write outputs
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as f:
            for p in sorted_paths:
                f.write(p + "\n")

    if csv_path:
        import csv
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(["path", "inode", "first_idx_by_inode", "first_idx_by_basename"])
            for key, p, inode_val in keys:
                inode_idx, base_idx, _ = key
                w.writerow([p, inode_val if inode_val is not None else "", None if inode_idx >= LARGE else inode_idx, None if base_idx >= LARGE else base_idx])

    return sorted_paths

def main():
    ap = argparse.ArgumentParser(description="Sort preload file list by access order inferred from kernel logs.")
    ap.add_argument("--access", required=True, help="Access log file containing lines with inode=... file=...")
    ap.add_argument("--preload", required=True, help="Preload file list (one absolute path per line)")
    ap.add_argument("--out", default=None, help="Write sorted preload list here (default: stdout only)")
    ap.add_argument("--csv", default=None, help="Optional CSV with ranking details")
    ap.add_argument("--inode-map", default=None, help="Optional file mapping '<inode> <path>'")
    ap.add_argument("--build-inode-map", action="store_true", help="Query device via adb to get inode for each preload path")
    ap.add_argument("--save-inode-map-to", default=None, help="If set, save/overwrite a '<inode> <path>' map file here")
    args = ap.parse_args()

    sorted_paths = sort_preload(
        access_log=args.access,
        preload_list=args.preload,
        out_path=args.out,
        csv_path=args.csv,
        inode_map_file=args.inode_map,
        build_inode_map=args.build_inode_map,
        save_inode_map_to=args.save_inode_map_to,
    )

    if not args.out:
        for p in sorted_paths:
            print(p)

if __name__ == "__main__":
    main()
