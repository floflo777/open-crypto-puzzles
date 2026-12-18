#!/usr/bin/env python3
"""Derive the private key of a puzzle hit and sweep the balance out.

Usage:
  python3 tools/send_hit.py --mnemonic "w1 w2 ... wN" --path 44,60,0,0,0 [--dry]

Queries balance/nonce/gasPrice over RPC, signs a legacy EIP-155 tx sending
the full balance (minus gas) to --to, prints the tx hash. --dry signs but
does not send.
"""
import argparse
import json
import urllib.request

from bip_utils import Bip39SeedGenerator, Bip44, Bip44Changes, Bip44Coins
from coincurve import PrivateKey

RPCS = ["https://eth.llamarpc.com", "https://rpc.ankr.com/eth",
        "https://ethereum-rpc.publicnode.com", "https://cloudflare-eth.com"]
GAS = 21000
CHAIN_ID = 1

try:
    from Crypto.Hash import keccak as _pk_keccak

    def _keccak(data):
        return _pk_keccak.new(digest_bits=256, data=data).digest()
except ImportError:  # pragma: no cover - pure-python fallback
    _RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a,
           0x8000000080008000, 0x000000000000808b, 0x0000000080000001,
           0x8000000080008081, 0x8000000000008009, 0x000000000000008a,
           0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
           0x000000008000808b, 0x800000000000008b, 0x8000000000008089,
           0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
           0x000000000000800a, 0x800000008000000a, 0x8000000080008081,
           0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
    _SEQ = [1, 3, 6, 10, 15, 21, 28, 36, 45, 55, 2, 14, 27, 41, 56, 8,
            25, 43, 62, 18, 39, 61, 20, 44]
    _SRC = [(1, 0), (0, 2), (2, 1), (1, 2), (2, 3), (3, 3), (3, 0), (0, 1),
            (1, 3), (3, 1), (1, 4), (4, 4), (4, 0), (0, 3), (3, 4), (4, 3),
            (3, 2), (2, 2), (2, 0), (0, 4), (4, 2), (2, 4), (4, 1), (1, 1)]
    _ROT = [[0] * 5 for _ in range(5)]
    for (_x, _y), _r in zip(_SRC, _SEQ):
        _ROT[_y][_x] = _r

    def _rotl(v, n):
        return ((v << n) | (v >> (64 - n))) & 0xFFFFFFFFFFFFFFFF

    def _keccak(data):
        rate = 136
        padded = bytearray(data)
        padded.append(0x01)
        while len(padded) % rate:
            padded.append(0)
        padded[-1] |= 0x80
        st = [[0] * 5 for _ in range(5)]
        for off in range(0, len(padded), rate):
            for x in range(rate // 8):
                st[x % 5][x // 5] ^= int.from_bytes(
                    padded[off + x * 8:off + x * 8 + 8], "little")
            for rnd in range(24):
                c = [st[x][0] ^ st[x][1] ^ st[x][2] ^ st[x][3] ^ st[x][4]
                     for x in range(5)]
                for x in range(5):
                    d = c[x - 1] ^ _rotl(c[(x + 1) % 5], 1)
                    for y in range(5):
                        st[x][y] ^= d
                b = [[0] * 5 for _ in range(5)]
                for x in range(5):
                    for y in range(5):
                        b[y][(2 * x + 3 * y) % 5] = _rotl(st[x][y], _ROT[y][x])
                for x in range(5):
                    for y in range(5):
                        st[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y])
                st[0][0] ^= _RC[rnd]
        out = bytearray()
        for y in range(5):
            for x in range(5):
                out += st[x][y].to_bytes(8, "little")
        return bytes(out[:32])

if _keccak(b"") != bytes.fromhex(
        "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"):
    raise RuntimeError("keccak self-test failed")


def rlp(item):
    if isinstance(item, int):
        item = b"" if item == 0 else item.to_bytes((item.bit_length() + 7) // 8, "big")
    if isinstance(item, str):
        item = bytes.fromhex(item[2:] if item.startswith("0x") else item)
    if isinstance(item, (bytes, bytearray)):
        b = bytes(item)
        if len(b) == 1 and b[0] < 0x80:
            return b
        return _rlp_len(len(b), 0x80) + b
    enc = b"".join(rlp(x) for x in item)
    return _rlp_len(len(enc), 0xC0) + enc


def _rlp_len(n, off):
    if n < 56:
        return bytes([off + n])
    ln = (n.bit_length() + 7) // 8
    return bytes([off + 0x37 + ln]) + n.to_bytes(ln, "big")


def _post(url, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "User-Agent": "guntis-hit-sweeper/1.0"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def rpc(method, params):
    err = None
    for url in RPCS:
        try:
            res = _post(url, {"jsonrpc": "2.0", "id": 1,
                              "method": method, "params": params})
            if "result" in res:
                return res["result"]
            err = res.get("error")
        except Exception as e:  # noqa: BLE001 - try next endpoint
            err = e
    raise RuntimeError("rpc failed: %s" % err)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mnemonic", required=True)
    ap.add_argument("--path", default="44,60,0,0,0")
    ap.add_argument("--to", default="0x5D3F4d16f61c13DCc1E4e2329475C3a317f2Fc3e")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    idx = [int(x) for x in args.path.split(",")]
    seed = Bip39SeedGenerator(args.mnemonic.strip()).Generate()
    ctx = Bip44.FromSeed(seed, Bip44Coins.ETHEREUM)
    change = Bip44Changes.CHAIN_EXT if idx[3] == 0 else Bip44Changes.CHAIN_INT
    node = ctx.Purpose().Coin().Account(idx[2]).Change(change).AddressIndex(idx[4])
    priv = PrivateKey(bytes(node.PrivateKey().Raw()))
    addr = node.PublicKey().ToAddress()

    balance = int(rpc("eth_getBalance", [addr, "latest"]), 16)
    nonce = int(rpc("eth_getTransactionCount", [addr, "pending"]), 16)
    gp = int(rpc("eth_gasPrice", []), 16)
    fee = GAS * gp
    value = balance - fee
    print("addr     %s" % addr)
    print("balance  %d wei" % balance)
    print("nonce    %d" % nonce)
    print("gasPrice %d" % gp)
    print("value    %d wei (fee %d)" % (value, fee))
    if value < 0:
        print("balance below gas; nothing to send")
        return

    body_tx = [nonce, gp, GAS, args.to, value, b"", CHAIN_ID, 0, 0]
    h = _keccak(rlp(body_tx))
    full = priv.sign_recoverable(h, hasher=None)
    recid = full[64]
    r = int.from_bytes(full[:32], "big")
    s = int.from_bytes(full[32:64], "big")
    v = recid + CHAIN_ID * 2 + 35
    signed = rlp([nonce, gp, GAS, args.to, value, b"", v, r, s])
    txhash = "0x" + _keccak(signed).hex()
    print("txhash   %s" % txhash)
    if args.dry:
        print("dry run; not sent")
        return
    payload = {"jsonrpc": "2.0", "id": 1,
               "method": "eth_sendRawTransaction",
               "params": ["0x" + signed.hex()]}
    err = None
    for url in RPCS:
        try:
            res = _post(url, payload)
            if "result" in res:
                print("sent     %s" % res["result"])
                err = None
                break
            err = res.get("error")
        except Exception as e:  # noqa: BLE001
            err = e
    if err:
        print("send failed: %s" % err)


if __name__ == "__main__":
    main()