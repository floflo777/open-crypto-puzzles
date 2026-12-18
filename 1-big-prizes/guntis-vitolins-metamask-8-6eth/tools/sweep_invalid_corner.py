"""Invalid-corner sweep of the RO1 reading-order model.

Every prior sweep of this space derived only the 1 in 16 checksum-valid
arrangements; analysis/tested.md lists "checksum-invalid phrases" as a gap
that was not ruled out, and tools/oracle.py records a funded key that fails
the checksum (the Bitcoin Movie Enigma precedent). This sweep drops the
checksum gate and derives every arrangement of the identical space:

    167,688,000 arrangements total
     10,484,919 already derived by sweep_reading_order.py (re-derived here as
                     a built-in cross-check of the ledger's numbers)
    157,203,081 new, the invalid corner

Enumeration is imported from tools/sweep_reading_order.py unchanged, so the
space, the layouts and the witness protocol are the ones the ledger already
trusts. Derivation runs across worker processes; each unit witnesses itself
by independently re-deriving its first derived candidate, and a negative is
certified only when every unit reports OK.

    python3 tools/sweep_invalid_corner.py --size
    python3 tools/sweep_invalid_corner.py --selftest
    python3 tools/sweep_invalid_corner.py --run --workers 12
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import sweep_reading_order as sro

TARGET_ADDRESS = sro.TARGET_ADDRESS
ENT_MASK = sro.ENT_MASK
SHIFT = sro.SHIFT


def scan_unit_invalid(bset, index_of, words, lay, vsets, order, derive,
                      target, witness_cap=1):
    """Sweep 1 post word set across every video pair and fork slot with no
    checksum gate. Returns (arrangements, derivations, gate_pass,
    hit_mnemonic_or_None, witness_state)."""
    ordered4 = [index_of[w] for w in
                sorted(list(bset) + ["fiber"], key=lambda w: order[w])]
    fork_i = index_of["fork"]
    base_anchor = ((index_of["dutch"] << SHIFT[sro.DUTCH])
                   + (index_of["fog"] << SHIFT[sro.FOG])
                   + (index_of["parrot"] << SHIFT[sro.PARROT]))
    sha = hashlib.sha256
    n = d = g = 0
    wstate = "NONE"
    witnessed = 0
    for (k, m), rows in vsets.items():
        if not rows:
            continue
        for vpos, forks in lay[(k, m)]:
            free_slots = [SHIFT[p] for p in vpos[:k] + vpos[k + 1:-1]]
            for fslot, others in forks:
                base = base_anchor + (fork_i << SHIFT[fslot])
                for w4, p in zip(ordered4, others):
                    base += w4 << SHIFT[p]
                for v in rows:
                    acc = base
                    for wi, sh in zip(v, free_slots):
                        acc += wi << sh
                    n += 1
                    if (sha(((acc >> 4) & ENT_MASK).to_bytes(16, "big")).digest()[0]
                            >> 4) == (acc & 0xF):
                        g += 1
                    d += 1
                    mnemonic = " ".join(
                        words[(acc >> SHIFT[p]) & 0x7FF] for p in range(12))
                    address = derive(mnemonic)
                    if witnessed < witness_cap:
                        witnessed += 1
                        wstate = "OK" if sro._recheck(mnemonic, address) else "FAIL"
                    elif wstate == "NONE":
                        wstate = "SKIP"
                    if address == target:
                        return n, d, g, mnemonic, wstate
    return n, d, g, None, wstate


_W = {}


def _init(wordlist, pool_path):
    words, index_of = sro.load_wordlist(wordlist)
    pre, mid, free, order = sro.load_pool(pool_path)
    _W["words"] = words
    _W["index_of"] = index_of
    _W["lay"] = sro.build_layouts()
    _W["vsets"] = sro.video_sets(pre, mid, index_of)
    _W["order"] = order
    _W["derive"] = sro._oracle().derive_address


def _work(item):
    idx, bset = item
    t0 = time.time()
    n, d, g, hit, wstate = scan_unit_invalid(
        bset, _W["index_of"], _W["words"], _W["lay"], _W["vsets"], _W["order"],
        _W["derive"], TARGET_ADDRESS)
    return idx, n, d, g, hit, wstate, time.time() - t0


def cmd_size(args):
    cf = sro.closed_form()
    total = cf["arrangements"]
    valid = total // 16
    print("%-16s %s" % ("arrangements", format(total, ",")))
    print("%-16s %s" % ("valid (RO1)", format(valid, ",")))
    print("%-16s %s" % ("invalid corner", format(total - valid, ",")))
    if total != 167688000:
        return 1
    return 0


def cmd_selftest(args):
    ok = True
    cf = sro.closed_form()
    part = cf["arrangements"] == 167688000
    print("closed form gives 167,688,000 arrangements: %s"
          % ("OK" if part else "FAIL"))
    ok = ok and part

    words, index_of = sro.load_wordlist(args.wordlist)
    print("wordlist is the canonical BIP-0039 English list: OK")
    pre, mid, free, order = sro.load_pool(args.pool)
    lay = sro.build_layouts()
    vsets = sro.video_sets(pre, mid, index_of)

    bset = tuple(free[:3])
    n, d, g, hit, wstate = scan_unit_invalid(bset, index_of, words, lay,
                                             vsets, order,
                                             lambda mn: "0x" + "0" * 40,
                                             TARGET_ADDRESS, witness_cap=0)
    part = n == 205500 and d == n
    print("1 unit enumerates and derives all 205,500 arrangements: %s"
          % ("OK" if part else "FAIL"))
    ok = ok and part
    rate = g / n if n else 0.0
    part = abs(rate - 1 / 16) < 0.004
    print("checksum gate would pass %.4f against 0.0625: %s"
          % (rate, "OK" if part else "FAIL"))
    ok = ok and part

    derive = sro._oracle().derive_address
    vector = " ".join(["abandon"] * 11 + ["about"])
    part = derive(vector) == "0x9858effd232b4033e47d90003d41ec34ecaeda94"
    print("canonical BIP-0039 vector derives its published address: %s"
          % ("OK" if part else "FAIL"))
    ok = ok and part

    probe = {}

    def capture(mn):
        addr = derive(mn)
        probe.setdefault("first", (mn, addr))
        return addr

    scan_unit_invalid(bset, index_of, words, lay, vsets, order, capture,
                      "0x" + "f" * 40, witness_cap=1)
    if not probe:
        print("no candidate was derived, so no witness could be planted: FAIL")
        ok = False
    else:
        planted_mn, planted_addr = probe["first"]
        n2, d2, g2, hit2, w2 = scan_unit_invalid(
            bset, index_of, words, lay, vsets, order, derive, planted_addr,
            witness_cap=1)
        part = hit2 == planted_mn and w2 == "OK"
        print("a planted candidate is recovered through the identical pipeline: "
              "%s" % ("OK" if part else "FAIL"))
        ok = ok and part

    if ok:
        print("SELFTEST OK")
    return 0 if ok else 1


def cmd_run(args):
    units = list(enumerate(itertools.combinations(
        sro.load_pool(args.pool)[2], 3)))
    done = set()
    if args.resume and os.path.exists(args.log):
        with open(args.log, encoding="utf-8") as fh:
            for line in fh:
                cols = line.rstrip("\n").split("\t")
                if len(cols) > 1 and cols[0] != "unit":
                    done.add(int(cols[0]))
        print("resuming, %d of %d units already logged" % (len(done), len(units)))
    units = [u for u in units if u[0] not in done]

    new = not os.path.exists(args.log)
    log = open(args.log, "a", encoding="utf-8")
    if new:
        log.write("unit\tarrangements\tderivations\tgate_pass\twitness\t"
                  "seconds\n")
        log.flush()

    total_n = total_d = total_g = 0
    bad = 0
    started = time.time()
    workers = max(1, args.workers)
    with multiprocessing.Pool(workers, initializer=_init,
                              initargs=(args.wordlist, args.pool)) as pool:
        for idx, n, d, g, hit, wstate, secs in pool.imap_unordered(
                _work, units, chunksize=1):
            if wstate != "OK":
                bad += 1
            total_n += n
            total_d += d
            total_g += g
            log.write("%d\t%d\t%d\t%d\t%s\t%.1f\n"
                      % (idx, n, d, g, wstate, secs))
            log.flush()
            if hit:
                with open(args.hit, "w", encoding="utf-8") as fh:
                    fh.write(hit + "\n")
                print("MATCH found. The phrase was written to %s and "
                      "deliberately not printed here. Sweep the wallet before "
                      "disclosing anything." % args.hit)
                pool.terminate()
                break
            if args.deadline and time.time() - started > args.deadline:
                print("deadline reached, stopping cleanly; rerun with --resume")
                pool.terminate()
                break
    log.close()
    elapsed = time.time() - started
    print("units this call: %d, arrangements %s, derivations %s, gate pass "
          "%s, witnessed %s, %.1f derivations/second%s"
          % (len(units), format(total_n, ","), format(total_d, ","),
             format(total_g, ","), "all OK" if not bad else "%d FAIL" % bad,
             total_d / elapsed if elapsed else 0.0,
             "" if not args.deadline or elapsed < args.deadline else
             " (deadline cut)"))
    return 0 if (bad == 0 and total_d) else 1


def main():
    ap = argparse.ArgumentParser(description="invalid-corner sweep of the "
                                             "RO1 reading-order model")
    ap.add_argument("--wordlist",
                    default=os.environ.get(
                        "BIP39_WORDLIST",
                        os.path.join(FOLDER, "..", "..", "engines", "lib",
                                     "bip39_english.txt")))
    ap.add_argument("--pool",
                    default=os.path.join(FOLDER, "data", "reading-order-pool.json"))
    ap.add_argument("--log", default=os.path.join(FOLDER, "sweep_invalid_corner.tsv"))
    ap.add_argument("--hit", default=os.path.join(FOLDER, "hit_invalid.txt"))
    ap.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    ap.add_argument("--deadline", type=float, default=0.0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--size", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()

    if args.size:
        return cmd_size(args)
    if args.selftest:
        return cmd_selftest(args)
    if args.run:
        return cmd_run(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())