#!/usr/bin/env python3
"""
door_sweep.py -- candidate sweep against the planted addresses (the third door).

Purpose:
    Streams a candidate file (one preimage per line) and tests every line under the
    six key constructions the creator's own funded addresses use (data/planted-addresses.csv):
    raw bytes padded left, raw bytes padded right, bit-reversed, byte-reversed,
    SHA-256, and SHA-256 of the bit-reversed bytes. Each 32-byte key becomes a
    secp256k1 key; its compressed and uncompressed P2PKH addresses are compared to the
    planted list (both forms of every funded address) plus the prize address.

Usage:
    python3 tools/door_sweep.py --file <candidates.txt> --workers 12 [--limit N]
    python3 tools/door_sweep.py --witness            # known preimages must re-appear
    python3 tools/door_sweep.py --file <c.txt> --out-dir <dir>   # hits.<rank>.tsv + rate lines

Witness rows (verified 2026-09-03, data/planted-addresses.csv):
    "causality"                 sha256  -> 1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ
    "gsmg.io/theseedisplanted"  raw     -> 148XH2YBmLr4oAJXQcG84FpNYoBmqnVPHQ
    "gsmg.io/theseedisplanted"  bitsrev -> 13HGhjkmKUkP8sk9k63BLmhkxRjy7uK4Rp

Dependencies: stdlib, coincurve, pycryptodome, base58.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import multiprocessing
import os
import sys
import time

import base58
from coincurve import PrivateKey
from Crypto.Hash import RIPEMD160

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "..", "data", "planted-addresses.csv")
PRIZE = "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe"

_BITREV = bytes(int(format(i, "08b")[::-1], 2) for i in range(256))

WITNESS = [
    ("causality", "sha256", "1Jqq37KkZEt4F3Dt6qXdtyiMEFBBdawbkJ"),
    ("gsmg.io/theseedisplanted", "raw", "148XH2YBmLr4oAJXQcG84FpNYoBmqnVPHQ"),
    ("gsmg.io/theseedisplanted", "bitsrev", "13HGhjkmKUkP8sk9k63BLmhkxRjy7uK4Rp"),
]


def bitrev(b: bytes) -> bytes:
    return bytes([_BITREV[x] for x in b[::-1]])


def hash160(k: bytes) -> bytes:
    return RIPEMD160.new(hashlib.sha256(k).digest()).digest()


def addr(k: bytes) -> tuple[str, str]:
    pk = PrivateKey(k)
    comp = pk.public_key.format(compressed=True)
    unc = pk.public_key.format(compressed=False)
    return (
        base58.b58encode_check(b"\x00" + hash160(comp)).decode(),
        base58.b58encode_check(b"\x00" + hash160(unc)).decode(),
    )


def keys_for(b: bytes) -> list[tuple[str, bytes]]:
    out = [("sha256", hashlib.sha256(b).digest()), ("sha_bitrev", hashlib.sha256(bitrev(b)).digest())]
    if len(b) <= 32:
        out += [
            ("raw", b.rjust(32, b"\x00")),
            ("raw_rev", b[::-1].rjust(32, b"\x00")),
            ("bitsrev", bitrev(b).rjust(32, b"\x00")),
            ("bitsrev_rev", bitrev(b)[::-1].rjust(32, b"\x00")),
        ]
    return out


def load_targets() -> dict[str, str]:
    t: dict[str, str] = {}
    with open(CSV, newline="") as f:
        rows = (ln for ln in f if not ln.startswith("#"))
        for row in csv.DictReader(rows):
            t[row["address"]] = "planted"
    t[PRIZE] = "prize"
    return t


def _init(targets: dict[str, str]):
    global _T
    _T = targets


def _work(args):
    rank, path, lo, hi, out = args
    hits = []
    t0 = time.time()
    n = 0
    with open(path, "rb") as f:
        for i, line in enumerate(f):
            if i < lo:
                continue
            if i >= hi:
                break
            b = line.rstrip(b"\n").rstrip(b"\r")
            if not b:
                continue
            n += 1
            for name, k in keys_for(b):
                c, u = addr(k)
                if c in _T:
                    hits.append(f"{i}\t{name}\t{c}\t{_T[c]}\t{b.decode('utf-8', 'replace')}")
                if u in _T:
                    hits.append(f"{i}\t{name}\t{u}\t{_T[u]}\t{b.decode('utf-8', 'replace')}")
            if n and n % 2_000_000 == 0:
                el = time.time() - t0
                print(f"[w{rank}] {n} lines {n / el:,.0f} lines/s", flush=True)
    with open(out, "a") as f:
        f.write("".join(h + "\n" for h in hits))
    return rank, n, time.time() - t0, len(hits)


def run(path: str, workers: int, limit: int | None, out_dir: str) -> None:
    targets = load_targets()
    os.makedirs(out_dir, exist_ok=True)
    total = sum(1 for _ in open(path, "rb"))
    if limit is not None:
        total = min(limit, total)
    chunk = (total + workers - 1) // workers
    jobs = [(r, path, r * chunk, min((r + 1) * chunk, total), os.path.join(out_dir, f"hits.{r}.tsv")) for r in range(workers)]
    for j in jobs:
        open(j[4], "w").close()
    ctx = multiprocessing.get_context("spawn")
    t0 = time.time()
    with ctx.Pool(workers, initializer=_init, initargs=(targets,)) as pool:
        for rank, n, el, nh in pool.imap_unordered(_work, jobs):
            print(f"worker {rank}: {n} lines in {el:.1f}s ({n / el:,.0f} lines/s), {nh} hits", flush=True)
    print(f"total {total} lines in {time.time() - t0:.1f}s", flush=True)


def witness() -> int:
    bad = 0
    for pre, name, want in WITNESS:
        b = pre.encode()
        got = None
        for cname, k in keys_for(b):
            c, u = addr(k)
            if c == want or u == want:
                got = cname
                break
        ok = got == name
        print(f"witness {pre!r} construction={name}: {'OK via ' + got if ok else 'FAIL (got ' + str(got) + ')'}")
        bad += 0 if ok else 1
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--witness", action="store_true")
    a = ap.parse_args()
    if a.witness:
        return 1 if witness() else 0
    if not a.file:
        ap.error("--file required")
    run(a.file, a.workers, a.limit, a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())