"""GPU driver: invalid corners and a multi-path recheck of the purchased spaces.

The enumerations are imported unchanged from tools/sweep_reading_order.py,
tools/sweep_coins.py and tools/sweep_postword.py, so the spaces, the layouts
and the witness protocol are the ones the ledger already trusts; derivation
runs on the CUDA engine of engines/bip39pass_eth.py instead of the CPU
oracle. Each worker process owns whole units, generates bit-packed candidate
rows with numpy, pushes them to the GPU in chunks and reconstructs every hit
through cpu_eth_addr before believing it. The first chunk of every shard
witnesses itself: its first row is re-derived on the CPU, the GPU target is
pointed at that address, and the identical chunk must return it.

    python3 tools/gpu_corners.py --kat
    python3 tools/gpu_corners.py --bench
    python3 tools/gpu_corners.py --selftest
    python3 tools/gpu_corners.py --run --corner all --workers 12 --deadline 15
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import itertools
import json
import multiprocessing
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.dirname(HERE)
ENGINES = os.environ.get("GUNTIS_ENGINES",
                         os.path.join(FOLDER, "..", "..", "engines"))
for p in (HERE, ENGINES):
    if p not in sys.path:
        sys.path.insert(0, p)

import sweep_reading_order as sro
import sweep_coins as sc
import bip39pass_eth as be

TARGET = sro.TARGET_ADDRESS
TARGET_HEX = TARGET[2:].lower()
SHIFT = sro.SHIFT
WORDS, INDEX_OF = sro.load_wordlist(be.wordlist_path())
PRE, MID, FREE, ORDER = sro.load_pool(
    os.path.join(FOLDER, "data", "reading-order-pool.json"))
WORDS_JSON = os.path.join(FOLDER, "data", "video-onscreen-words.json")
ONSCREEN = json.load(open(WORDS_JSON))["onscreen_not_in_pool"]

CHUNK = 1 << 20
DEFAULT_PATHS = ["0"]
ONSCREEN_PATHS = ["0", "1", "2", "1h", "2h"]


def parse_paths(strs):
    return [be.parse_path("m/44'/60'/%s'/0/0" % s.rstrip("h")) if s.endswith("h")
            else be.parse_path("m/44'/60'/0'/%s" % s) for s in strs]
ALL_PATHS = ["0", "1", "2", "1h", "2h"]


def run_fast(lib, rows):
    n = rows.shape[0]
    flat = (ctypes.c_int * (n * 12)).from_buffer(rows)
    return lib.bip39pass_run_eth_batch(flat, n)


def gate_ok(acc):
    return (hashlib.sha256(((acc >> 4) & sro.ENT_MASK).to_bytes(16, "big"))
            .digest()[0] >> 4) == (acc & 0xF)


def base_anchor():
    return ((INDEX_OF["dutch"] << SHIFT[sro.DUTCH])
            + (INDEX_OF["fog"] << SHIFT[sro.FOG])
            + (INDEX_OF["parrot"] << SHIFT[sro.PARROT]))


def accs_ro1(bset):
    """Yield chunks of accs: every arrangement of one 3-word post set, no gate."""
    ordered4 = [INDEX_OF[w] for w in
                sorted(list(bset) + ["fiber"], key=lambda w: ORDER[w])]
    fork_i = INDEX_OF["fork"]
    anchor = base_anchor()
    buf = []
    for (k, m), rows in VSETS.items():
        if not rows:
            continue
        rarr = np.array(rows, dtype=object)
        for vpos, forks in LAY[(k, m)]:
            free_slots = vpos[:k] + vpos[k + 1:-1]
            pw = np.array([1 << SHIFT[p] for p in free_slots], dtype=object)
            for fslot, others in forks:
                base = anchor + (fork_i << SHIFT[fslot])
                for w4, p in zip(ordered4, others):
                    base += w4 << SHIFT[p]
                for x in (base + rarr.dot(pw)).tolist():
                    buf.append(x)
                    if len(buf) >= CHUNK:
                        yield buf
                        buf = []
    if buf:
        yield buf


def accs_post(bset, extras):
    """Yield chunks of accs: one extra post floater, no gate."""
    ordered3 = [INDEX_OF[w] for w in
                sorted(list(bset) + ["fiber"], key=lambda w: ORDER[w])]
    fork_i = INDEX_OF["fork"]
    anchor = base_anchor()
    buf = []
    for (k, m), rows in VSETS.items():
        if not rows:
            continue
        rarr = np.array(rows, dtype=object)
        for vpos, forks in LAY[(k, m)]:
            free_slots = vpos[:k] + vpos[k + 1:-1]
            pw = np.array([1 << SHIFT[p] for p in free_slots], dtype=object)
            for fslot, others in forks:
                for eslot in others:
                    rest = [p for p in others if p != eslot]
                    base = anchor + (fork_i << SHIFT[fslot])
                    for w3, p in zip(ordered3, rest):
                        base += w3 << SHIFT[p]
                    sh = SHIFT[eslot]
                    for e in extras:
                        b2 = base + (e << sh)
                        for x in (b2 + rarr.dot(pw)).tolist():
                            buf.append(x)
                            if len(buf) >= CHUNK:
                                yield buf
                                buf = []
    if buf:
        yield buf


def accs_coins(bset, coins_i):
    """Yield chunks of accs: one coin word per arrangement, no gate."""
    ordered4 = [INDEX_OF[w] for w in
                sorted(list(bset) + ["fiber"], key=lambda w: ORDER[w])]
    fork_i = INDEX_OF["fork"]
    anchor = base_anchor()
    buf = []
    for vpos, coin, pslots, rows in COIN_LAYS:
        rarr = np.array(rows, dtype=object)
        pw = np.array([1 << SHIFT[p] for p in pslots], dtype=object)
        post = [p for p in range(12)
                if p not in set(vpos) and p not in
                (sro.DUTCH, sro.FOG, sro.PARROT)]
        for fslot in post:
            others = [p for p in post if p != fslot]
            base = anchor + (fork_i << SHIFT[fslot])
            for w4, p in zip(ordered4, others[:4]):
                base += w4 << SHIFT[p]
            sh = SHIFT[coin]
            for ci in coins_i:
                b2 = base + (ci << sh)
                for x in (b2 + rarr.dot(pw)).tolist():
                    buf.append(x)
                    if len(buf) >= CHUNK:
                        yield buf
                        buf = []
    if buf:
        yield buf


_W = {}
VSETS = {}
LAY = {}
COIN_LAYS = []


def _init(paths, deadline=0.0):
    global VSETS, LAY, COIN_LAYS
    try:
        _W["lib"] = be.load()
        be.load_wordlist(_W["lib"], WORDS)
        be.set_target(_W["lib"], TARGET)
    except OSError:
        _W["lib"] = None
    _W["paths"] = parse_paths(paths)
    LAY = sro.build_layouts()
    VSETS = sro.video_sets(PRE, MID, INDEX_OF)
    COIN_LAYS = sc.build_rows(PRE, MID, INDEX_OF)
    _W["coins_i"] = [INDEX_OF[w] for w in sc.load_coins(WORDS_JSON, None)]
    _W["screen_i"] = [INDEX_OF[w] for w in ONSCREEN]
    _W["deadline"] = deadline * 3600


def _fill(accs, rows, gate):
    n = 0
    for acc in accs:
        if gate and not gate_ok(acc):
            continue
        row = rows[n]
        for p in range(12):
            row[p] = (acc >> SHIFT[p]) & 0x7FF
        n += 1
    return n


def _mnemonic(row):
    return " ".join(WORDS[row[p]] for p in range(12))


def _work(item):
    corner, idx, bset, extras, target, paths = item
    paths = parse_paths(paths)
    lib = _W["lib"]
    gate = corner == "onscreen"
    gen = {"ro1": lambda: accs_ro1(bset),
           "post": lambda: accs_post(bset, extras),
           "coins": lambda: accs_coins(bset, _W["coins_i"]),
           "onscreen": lambda: accs_coins(bset, _W["screen_i"])}[corner]()
    be.set_target(lib, target)
    t0 = time.time()
    rows = np.zeros((CHUNK, 12), dtype=np.int32)
    n_rows = 0
    hits = []
    witness = "NONE"
    first = True
    for accs in gen:
        n = _fill(accs, rows, gate)
        if not n:
            continue
        n_rows += n
        for pi, path in enumerate(paths):
            be.set_path(lib, path)
            r = run_fast(lib, rows[:n])
            if r >= 0:
                mn = _mnemonic(rows[r])
                if be.cpu_eth_addr(mn, path).hex() == target[2:].lower():
                    hits.append((pi, mn))
        if first:
            first = False
            mn0 = _mnemonic(rows[0])
            addr0 = "0x" + be.cpu_eth_addr(mn0, paths[0]).hex()
            be.set_path(lib, paths[0])
            be.set_target(lib, addr0)
            r0 = run_fast(lib, rows[:n])
            witness = "OK" if (r0 == 0 and _mnemonic(rows[0]) == mn0) else "FAIL"
            be.set_target(lib, target)
        if time.time() - t0 > _W["deadline"] and _W["deadline"]:
            return dict(corner=corner, idx=idx, rows=n_rows, seconds=time.time() - t0,
                        witness=witness, hits=hits, cut=True, paths=paths)
    return dict(corner=corner, idx=idx, rows=n_rows, seconds=time.time() - t0,
                witness=witness, hits=hits, cut=False, paths=paths)


def _items(corner, target, paths):
    if corner == "ro1":
        return [("ro1", i, b, (), target, paths)
                for i, b in enumerate(itertools.combinations(FREE, 3))]
    if corner == "post":
        out = []
        for w in ("hard", "minimum"):
            ex = (INDEX_OF[w],)
            out += [("post", i, b, ex, target, paths)
                    for i, b in enumerate(itertools.combinations(FREE, 2))]
        return out
    if corner == "coins":
        return [("coins", i, b, (), target, paths)
                for i, b in enumerate(itertools.combinations(FREE, 3))]
    return [("onscreen", i, b, (), target, paths)
            for i, b in enumerate(itertools.combinations(FREE, 3))]


def cmd_kat(args):
    lib = be.load()
    be.load_wordlist(lib, WORDS)
    be.set_target(lib, "0x9858effd232b4033e47d90003d41ec34ecaeda94")
    be.set_path(lib, be.parse_path("m/44'/60'/0'/0/0"))
    row = np.zeros((1, 12), dtype=np.int32)
    row[0, :11] = INDEX_OF["abandon"]
    row[0, 11] = INDEX_OF["about"]
    r = run_fast(lib, row)
    ok = r == 0
    print("canonical BIP-0039 vector matches on the GPU engine: %s"
          % ("OK" if ok else "FAIL (%d)" % r))
    return 0 if ok else 1


def cmd_bench(args):
    lib = be.load()
    be.load_wordlist(lib, WORDS)
    be.set_target(lib, TARGET)
    be.set_path(lib, be.parse_path("m/44'/60'/0'/0/0"))
    _init(DEFAULT_PATHS)
    _W["coins_i"] = [INDEX_OF[w] for w in sc.load_coins(WORDS_JSON, None)]
    _W["screen_i"] = [INDEX_OF[w] for w in ONSCREEN]
    _W["deadline"] = 0.0
    rows = np.zeros((CHUNK, 12), dtype=np.int32)
    total = 0
    t0 = time.time()
    for accs in itertools.islice(accs_ro1(FREE[:3]), args.chunks):
        n = _fill(accs, rows, False)
        run_fast(lib, rows[:n])
        total += n
    dt = time.time() - t0
    print("bench: %s rows in %.1fs = %.0f rows/s (generation+GPU)"
          % (format(total, ","), dt, total / dt))
    return 0


def cmd_selftest(args):
    ok = cmd_kat(args) == 0
    _init(DEFAULT_PATHS)
    _W["coins_i"] = [INDEX_OF[w] for w in sc.load_coins(WORDS_JSON, None)]
    _W["screen_i"] = [INDEX_OF[w] for w in ONSCREEN]
    _W["deadline"] = 0.0
    chunk = next(accs_ro1(FREE[:3]))
    g = sum(1 for a in chunk if gate_ok(a))
    n = len(chunk)
    part = abs(g / n - 1 / 16) < 0.004
    print("checksum gate passes %.4f on the first %s accs: %s"
          % (g / n, format(n, ","), "OK" if part else "FAIL"))
    ok = ok and part
    bset = FREE[:3]
    mn0 = _mnemonic(np.array([[(a >> SHIFT[p]) & 0x7FF for p in range(12)]
                              for a in chunk]))
    addr0 = sro._oracle().derive_address(mn0)
    res = _work(("ro1", 0, bset, (), addr0, DEFAULT_PATHS))
    part = res["hits"] and res["hits"][0][1] == mn0 and res["witness"] == "OK"
    print("planted candidate recovered through the GPU pipeline, shard "
          "witness OK: %s" % ("OK" if part else "FAIL"))
    ok = ok and part
    print("SELFTEST %s" % ("OK" if ok else "FAIL"))
    return 0 if ok else 1


def cmd_run(args):
    corners = (["ro1", "post", "coins", "onscreen"] if args.corner == "all"
               else args.corner.split(","))
    paths = args.paths.split(",") if args.paths else DEFAULT_PATHS
    opaths = args.paths.split(",") if args.paths else ONSCREEN_PATHS
    _init(paths)
    _W["coins_i"] = [INDEX_OF[w] for w in sc.load_coins(WORDS_JSON, None)]
    _W["screen_i"] = [INDEX_OF[w] for w in ONSCREEN]
    items = []
    for c in corners:
        items += _items(c, TARGET, opaths if c == "onscreen" else paths)
    print("corners %s: %d units, paths %s, deadline %.1fh"
          % (corners, len(items), opaths, args.deadline))
    res = open(args.results, "a", encoding="utf-8")
    hit = open(args.hits, "a", encoding="utf-8")
    res.write("corner\tunit\trows\tseconds\twitness\tcut\thits\n")
    tot = 0
    bad = 0
    started = time.time()
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(args.workers, initializer=_init,
                  initargs=(paths, args.deadline)) as pool:
        for r in pool.imap_unordered(_work, items, chunksize=1):
            tot += r["rows"]
            bad += r["witness"] != "OK"
            res.write("%s\t%d\t%d\t%.1f\t%s\t%s\t%d\n"
                      % (r["corner"], r["idx"], r["rows"], r["seconds"],
                         r["witness"], r["cut"], len(r["hits"])))
            res.flush()
            for pi, mn in r["hits"]:
                hit.write("%s\t%s\t%s\n" % (r["corner"], r["paths"][pi], mn))
                hit.flush()
            if time.time() - started > args.deadline * 3600 and args.deadline:
                pool.terminate()
                break
    res.close()
    hit.close()
    dt = time.time() - started
    print("DONE corners %s: %s rows in %.1fh, witness %s, %d hit(s), %.0f "
          "rows/s%s" % (corners, format(tot, ","), dt / 3600,
                        "all OK" if not bad else "%d FAIL" % bad,
                        sum(1 for l in open(args.hits) if "\t" in l),
                        tot / dt if dt else 0.0,
                        "" if not args.deadline or dt < args.deadline * 3600
                        else " (deadline cut)"))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description="GPU invalid-corner and "
                                             "multi-path driver")
    ap.add_argument("--corner", default="all")
    ap.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    ap.add_argument("--deadline", type=float, default=0.0)
    ap.add_argument("--paths", default="")
    ap.add_argument("--results", default=os.path.join(FOLDER, "gpu_results.tsv"))
    ap.add_argument("--hits", default=os.path.join(FOLDER, "gpu_hits.tsv"))
    ap.add_argument("--chunks", type=int, default=2)
    ap.add_argument("--kat", action="store_true")
    ap.add_argument("--bench", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()

    if args.kat:
        return cmd_kat(args)
    if args.bench:
        return cmd_bench(args)
    if args.selftest:
        return cmd_selftest(args)
    if args.run:
        return cmd_run(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())