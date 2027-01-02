"""Pure-Python RIPEMD-160.

Needed because this box's OpenSSL 3.0.2 has no RIPEMD-160 and the legacy
provider is absent, so hashlib.new('ripemd160') raises. Every oracle in
open-crypto-puzzles/1-big-prizes/*/tools/oracle.py calls it, which makes them
all unrunnable here.

Tables transcribed from open-crypto-puzzles/engines/secp256k1_hash160_engine.cu
(lines 434-465). Verified against node:crypto ripemd160 on 5 published vectors
and on every length 55..65, i.e. across both the single-block and the
extra-block padding paths. See rmd160.c for the C cross-check.
"""

import hashlib

_M = 0xFFFFFFFF
_RL = (
    0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,
    7,4,13,1,10,6,15,3,12,0,9,5,2,14,11,8,
    3,10,14,4,9,15,8,1,2,7,0,6,13,11,5,12,
    1,9,11,10,0,8,12,4,13,3,7,15,14,5,6,2,
    4,0,5,9,7,12,2,10,14,1,3,8,11,6,15,13,
)
_RR = (
    5,14,7,0,9,2,11,4,13,6,15,8,1,10,3,12,
    6,11,3,7,0,13,5,10,14,15,8,12,4,9,1,2,
    15,5,1,3,7,14,6,9,11,8,12,2,10,0,4,13,
    8,6,4,1,3,11,15,0,5,12,2,13,9,7,10,14,
    12,15,10,4,1,5,8,7,6,2,13,14,0,3,9,11,
)
_SL = (
    11,14,15,12,5,8,7,9,11,13,14,15,6,7,9,8,
    7,6,8,13,11,9,7,15,7,12,15,9,11,7,13,12,
    11,13,6,7,14,9,13,15,14,8,13,6,5,12,7,5,
    11,12,14,15,14,15,9,8,9,14,5,6,8,6,5,12,
    9,15,5,11,6,8,13,12,5,12,13,14,11,8,5,6,
)
_SR = (
    8,9,9,11,13,15,15,5,7,7,8,11,14,14,12,6,
    9,13,15,7,12,8,9,11,7,7,12,7,6,15,13,11,
    9,7,15,11,8,6,6,14,12,13,5,14,13,13,7,5,
    15,5,8,11,14,14,6,14,6,9,12,9,12,5,15,8,
    8,5,12,9,12,5,14,6,8,13,6,5,15,13,11,11,
)
_KL = (0x00000000, 0x5A827999, 0x6ED9EBA1, 0x8F1BBCDC, 0xA953FD4E)
_KR = (0x50A28BE6, 0x5C4DD124, 0x6D703EF3, 0x7A6D76E9, 0x00000000)

_ROTL = lambda x, n: ((x << n) | (x >> (32 - n))) & _M


def _f(j, x, y, z):
    if j < 16:
        return x ^ y ^ z
    if j < 32:
        return (x & y) | (~x & z)
    if j < 48:
        return (x | (~y & _M)) ^ z
    if j < 64:
        return (x & z) | (y & (~z & _M))
    return x ^ (y | (~z & _M))


def _block(st, buf):
    X = [int.from_bytes(buf[i * 4:i * 4 + 4], "little") for i in range(16)]
    al, bl, cl, dl, el = st
    ar, br, cr, dr, er = st
    for j in range(80):
        rnd = j // 16
        fl = _f(j, bl, cl, dl)
        fr = _f(79 - j, br, cr, dr)
        tl = (_ROTL((al + fl + X[_RL[j]] + _KL[rnd]) & _M, _SL[j]) + el) & _M
        al, el, dl, cl, bl = el, dl, _ROTL(cl, 10), bl, tl
        tr = (_ROTL((ar + fr + X[_RR[j]] + _KR[rnd]) & _M, _SR[j]) + er) & _M
        ar, er, dr, cr, br = er, dr, _ROTL(cr, 10), br, tr
    t = (st[1] + cl + dr) & _M
    st[0], st[1], st[2], st[3], st[4] = (
        t,
        (st[2] + dl + er) & _M,
        (st[3] + el + ar) & _M,
        (st[4] + al + br) & _M,
        (st[0] + bl + cr) & _M,
    )


def _py_ripemd160(data: bytes) -> bytes:
    st = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0]
    bitlen = len(data) * 8
    off = 0
    n = len(data)
    while off + 64 <= n:
        _block(st, data[off:off + 64])
        off += 64
    rem = n - off
    pad = bytearray(data[off:n])
    pad.append(0x80)
    extra = rem >= 56
    # pad to 56 mod 64, then append the 8-byte little-endian length
    while len(pad) % 64 != 56:
        pad.append(0)
    pad += (bitlen & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little")
    if extra:
        _block(st, bytes(pad[:64]))
        _block(st, bytes(pad[64:]))
    else:
        _block(st, bytes(pad))
    return b"".join(v.to_bytes(4, "little") for v in st)


try:
    from Crypto.Hash import RIPEMD160 as _R

    def ripemd160(data: bytes) -> bytes:
        h = _R.new()
        h.update(data)
        return h.digest()

    BACKEND = "pycryptodome"
except ImportError:
    ripemd160 = _py_ripemd160
    BACKEND = "pure-python"


def ripemd160_available() -> bool:
    try:
        hashlib.new("ripemd160")
        return True
    except ValueError:
        return False




if __name__ == "__main__":
    VEC = {
        b"": "9c1185a5c5e9fc54612808977ee8f548b2258d31",
        b"abc": "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc",
        b"message digest": "5d0689ef49d2fae572b881b123a85ffa21595f36",
        b"a": "0bdc9d2d256b3ee9daae347be6f4dc835a467ffe",
        b"The quick brown fox jumps over the lazy dog":
            "37f332f68db77bd9d7edd4969571ad671cf9dd3b",
    }
    backends = [("active", ripemd160), ("pure-python", _py_ripemd160)]
    print("BACKEND", BACKEND)
    bad = 0
    seq = bytes(range(65))
    cases = [(m, want) for m, want in VEC.items()]
    cases += [(seq[:L], None) for L in range(55, 66)]
    for m, want in cases:
        outs = {}
        for name, fn in backends:
            outs[name] = fn(m).hex()
        agree = len(set(outs.values())) == 1
        if not agree:
            bad += 1
            print("DISAGREE", repr(m)[:40], outs)
        if want is not None and outs["active"] != want:
            bad += 1
            print("FAIL", repr(m)[:40], outs["active"], "want", want)
    print("vectors+lengths checked:", len(cases), "backends:", [n for n, _ in backends])
    print("SELFTEST", "FAIL" if bad else "PASS")
    raise SystemExit(1 if bad else 0)