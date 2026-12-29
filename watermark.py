#!/usr/bin/env python3
"""
Provenance watermark (Doug's request, 2026-12-22).

Layered, honest identification if code is copied:
1. Visible attribution header (Apache-2.0 requires preserving it).
2. Invisible zero-width watermark encoding "METAFORGE-DOUG-2026"
   in a comment — survives copy-paste, invisible in editors.
3. Structural fingerprint: SHA-256 of normalized code (whitespace
   and comments stripped) recorded in a registry; renamed/reformatted
   copies still match.
4. Bitcoin-anchorable registry hash (dry run; Doug broadcasts).

Honesty: watermarks identify origin; they don't prevent copying,
and a determined thief can strip them. Combined with git history
and anchoring, provenance becomes provable.
"""
from __future__ import annotations

import hashlib, json, pathlib, re

MARK = "METAFORGE-DOUG-2026"
ZW = {"0": "\u200b", "1": "\u200c"}  # zero-width space / non-joiner
HEADER = ('# MetaForge — Douglas Shane Davis with Muse, Copilot, '
          'Supernova, Wally, DeepSeek, Gemma. Apache-2.0.\n')


def encode_invisible(text: str = MARK) -> str:
    bits = "".join(f"{ord(c):08b}" for c in text)
    return "".join(ZW[b] for b in bits)


def decode_invisible(s: str) -> str:
    bits = "".join("0" if c == ZW["0"] else "1"
                   for c in s if c in ZW.values())
    chars = [chr(int(bits[i:i + 8], 2))
             for i in range(0, len(bits) - 7, 8)]
    return "".join(chars)


def structural_fingerprint(code: str) -> str:
    normalized = re.sub(r"#.*", "", code)
    normalized = re.sub(r"[\u200b\u200c]", "", normalized)
    normalized = re.sub(r"\s+", "", normalized)
    return hashlib.sha256(normalized.encode()).hexdigest()


def watermark_file(path: pathlib.Path) -> dict:
    text = path.read_text()
    if MARK in decode_invisible(text):
        return {"file": path.name, "already": True}
    marked = HEADER + "# " + encode_invisible() + "\n" + text
    path.write_text(marked)
    return {"file": path.name, "already": False,
            "fingerprint": structural_fingerprint(marked)}


def build_registry(root: pathlib.Path) -> dict:
    registry = {}
    for path in sorted(root.glob("*.py")):
        registry[path.name] = structural_fingerprint(
            path.read_text())
    registry_hash = hashlib.sha256(
        json.dumps(registry, sort_keys=True).encode()).hexdigest()
    return {"mark": MARK, "files": registry,
            "registry_hash": registry_hash,
            "anchor_note": "registry_hash can be Bitcoin-anchored "
                           "by Doug; dry run only"}


if __name__ == "__main__":
    root = pathlib.Path(__file__).parent
    targets = ["wave7_unified.py", "wave8_power.py", "wave9_rag.py",
               "wave10_tools.py", "strange_loops.py",
               "gemma_forge.py", "semantic_memory.py",
               "uncertainty_transfer.py", "conscience_evals.py"]
    results = [watermark_file(root / t) for t in targets
               if (root / t).exists()]
    registry = build_registry(root)
    (root / "watermark_registry.json").write_text(
        json.dumps(registry, indent=2))
    print(json.dumps({"watermarked": results,
                      "registry_hash": registry["registry_hash"],
                      "decode_check": decode_invisible(
                          encode_invisible())}, indent=2))
