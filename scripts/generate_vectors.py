#!/usr/bin/env python3
"""Independent codec oracle: stdout JSON by default; --check never writes files.

This script deliberately does not import the CallSigner package. It computes
surface payloads with integer/bit-string operations rather than the package's
stream converter. Its checksum follows the mathematical polynomial in BIP350.
Every seed below is public test data, never a production key.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
from pathlib import Path
import struct
import sys
from uuid import UUID


def oracle_checksum(hrp: str, value: bytes) -> str:
    alphabet = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    bits = f"{int.from_bytes(value, 'big'):0128b}" + "00"
    data = [int(bits[start:start + 5], 2) for start in range(0, 130, 5)]
    polynomial = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    expanded = [ord(char) // 32 for char in hrp] + [0] + [ord(char) % 32 for char in hrp]
    remainder = 1
    for symbol in expanded + data + [0, 0, 0, 0, 0, 0]:
        carry, low = divmod(remainder, 1 << 25)
        remainder = low * 32 ^ symbol
        for power, divisor in enumerate(polynomial):
            if carry // (1 << power) % 2:
                remainder ^= divisor
    remainder ^= 0x2BC830A3
    return "".join(alphabet[remainder // (1 << shift) % 32] for shift in range(25, -1, -5))


def oracle_payloads(value: bytes) -> dict[str, str]:
    consonants = "bdfghjklmnprstvz"
    vowels = "aiou"
    base32 = "ybndrfg8ejkmcpqxot1uwisza345h769"
    emoji = "🐝🐢🐬🦊🐙🦉🌵🌻🍎🍋🎈🎲🚀⚓🔑💡"
    quintets = []
    for start in range(0, 16, 2):
        word = int.from_bytes(value[start:start + 2], "big")
        layout = ((consonants, 12, 4), (vowels, 10, 2), (consonants, 6, 4),
                  (vowels, 4, 2), (consonants, 0, 4))
        quintets.append("".join(table[word // (1 << shift) % (1 << width)]
                               for table, shift, width in layout))
    bit_string = f"{int.from_bytes(value, 'big'):0128b}" + "00"
    return {
        "v": "-".join(quintets),
        "b": "".join(base32[int(bit_string[start:start + 5], 2)] for start in range(0, 130, 5)),
        "e": "".join(emoji[int(nibble, 16)] for nibble in value.hex()),
    }


def generate() -> dict:
    seed = bytes(range(32))
    first_id = "01890f3e-2a10-7cc0-98c4-dc0c0c07398f"
    inputs = (
        ("baseline", seed, first_id, "cogsec", 1),
        ("different-epoch", seed, first_id, "cogsec", 7),
        ("different-namespace", seed, first_id, "mesh", 1),
        ("upper-bound-context", seed, "ffffffff-ffff-7fff-bfff-ffffffffffff", "a" * 32, 4294967295),
        ("different-seed-and-identity", bytes(reversed(range(32))),
         "00000000-0000-7000-8000-000000000001", "a", 1),
    )
    cases = []
    for name, public_seed, canonical_id, namespace, epoch in inputs:
        namespace_bytes = namespace.encode("ascii")
        message = (b"CallSigner\x00\x4d\x30\x00derive\x00" + struct.pack(">B", len(namespace_bytes))
                   + namespace_bytes + struct.pack(">I", epoch) + UUID(canonical_id).bytes)
        digest = hmac.new(public_seed, message, hashlib.sha256).digest()
        value = digest[:16]
        if value == bytes(16) or value == bytes([255]) * 16:
            raise RuntimeError("public fixture unexpectedly produced a reserved value")
        payloads = oracle_payloads(value)
        codes = {}
        for surface, payload in payloads.items():
            hrp = f"cs1:{namespace}:{epoch}:{surface}"
            codes[surface] = f"{hrp}:{payload}:{oracle_checksum(hrp, value)}"
        cases.append({
            "name": name,
            "seed_hex": public_seed.hex(),
            "canonical_id": canonical_id,
            "namespace": namespace,
            "epoch": epoch,
            "message_hex": message.hex(),
            "hmac_sha256_hex": digest.hex(),
            "value_hex": value.hex(),
            "payloads": payloads,
            "codes": codes,
        })
    return {
        "format": "callsigner-codec-vectors",
        "version": 1,
        "warning": "PUBLIC TEST SEEDS: never use these seeds for real identities.",
        "cases": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the committed fixture without changing it")
    args = parser.parse_args()
    expected = (json.dumps(generate(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.check:
        target = Path(__file__).resolve().parents[1] / "vectors" / "codec-v1.json"
        try:
            actual = target.read_bytes()
        except OSError:
            print("The committed codec vector fixture is missing or unreadable.", file=sys.stderr)
            return 1
        if actual != expected:
            print("The committed codec vector fixture differs from the independent oracle.", file=sys.stderr)
            return 1
        print("CallSigner deterministic codec vectors match the independent oracle.")
        return 0
    sys.stdout.buffer.write(expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
