#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Build the M2b firmware and its 32-bit-word $readmemh image.

The firmware is built for RV32I with a pinned RISC-V GCC, linked at
0x00100000, and converted to little-endian 32-bit words for the testbench's
$readmemh. The manifest records the commands and the SHA-256 of the sources
and the image; it records no timing.

    python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAM_BYTES = 256 * 1024
BASE = 0x00100000
ORIGIN = 0x00100080


def binary_to_hex(data: bytes) -> str:
    """The bytes as 32-bit little-endian words, one per line, padded with zeroes."""
    data += b"\0" * (-len(data) % 4)
    return "".join(f"{int.from_bytes(data[offset:offset + 4], 'little'):08x}\n"
                   for offset in range(0, len(data), 4))


def objcopy_of(gcc: str) -> str:
    """riscv64-unknown-elf-gcc -> riscv64-unknown-elf-objcopy."""
    if not gcc.endswith("gcc"):
        raise ValueError(f"cannot derive objcopy from {gcc}; give --objcopy")
    return gcc[:-3] + "objcopy"


def pad_image(data: bytes, base: int = BASE, origin: int = ORIGIN) -> bytes:
    """The image as it is read at base, with zeroes before the linked origin."""
    padding = origin - base
    if padding < 0:
        raise ValueError(f"origin {origin:#x} is below base {base:#x}")
    return b"\0" * padding + data


def image_size_problem(data: bytes, base: int = BASE, origin: int = ORIGIN) -> str | None:
    if len(pad_image(data, base, origin)) > RAM_BYTES:
        return f"the image is {len(pad_image(data, base, origin))} bytes, and the RAM is {RAM_BYTES} bytes"
    return None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(gcc: str, objcopy: str, source: Path, out: Path, base: int = BASE, origin: int = ORIGIN) -> dict:
    source, out = source.resolve(), out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    elf, binary, image = out / "firmware.elf", out / "firmware.bin", out / "ram.hex"
    map_file = out / "firmware.map"
    start, main, linker = source / "start.S", source / "main.c", source / "linker.ld"
    compile_command = [gcc, "-march=rv32i", "-mabi=ilp32", "-nostdlib", "-O2", "-ffreestanding",
                       "-fno-builtin", f"-Wl,-T,{linker}", f"-Wl,-Map,{map_file}", "-o", str(elf),
                       str(start), str(main), "-lgcc"]
    objcopy_command = [objcopy, "-O", "binary", str(elf), str(binary)]
    subprocess.run(compile_command, check=True)
    subprocess.run(objcopy_command, check=True)
    raw = binary.read_bytes()
    problem = image_size_problem(raw, base, origin)
    if problem is not None:
        raise SystemExit(problem)
    data = pad_image(raw, base, origin)
    image.write_text(binary_to_hex(data), encoding="ascii")
    manifest = {"schema": 1, "image": image.name, "image_sha256": sha256(image),
                "base": base, "origin": origin,
                "sources": {name: sha256(source / name) for name in ("start.S", "main.c", "linker.ld")},
                "commands": [compile_command, objcopy_command]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest


def verify(out: Path, source: Path, base: int = BASE, origin: int = ORIGIN) -> dict:
    """Check an existing image against the manifest written by build()."""
    out = out.resolve()
    manifest_path = out / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"{manifest_path} does not exist; build the firmware first or omit --no-build")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"{manifest_path}: cannot read the manifest: {error}") from error
    if manifest.get("schema") != 1 or manifest.get("image") != "ram.hex":
        raise SystemExit(f"{manifest_path}: unsupported manifest")
    if manifest.get("base") != base or manifest.get("origin") != origin:
        raise SystemExit(f"{manifest_path}: image base or origin differs from the workload")
    expected_sources = {name: sha256(source.resolve() / name) for name in ("start.S", "main.c", "linker.ld")}
    if manifest.get("sources") != expected_sources:
        raise SystemExit(f"{manifest_path}: firmware sources differ from the recorded build")
    image = out / "ram.hex"
    if not image.is_file():
        raise SystemExit(f"{image} does not exist; build the firmware first or omit --no-build")
    if manifest.get("image_sha256") != sha256(image):
        raise SystemExit(f"{image}: SHA-256 differs from the recorded build")
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gcc", default="riscv64-unknown-elf-gcc", help="the RISC-V GCC")
    parser.add_argument("--objcopy", help="the matching objcopy (default: derived from --gcc)")
    parser.add_argument("--source", type=Path, default=ROOT / "workloads/w2/firmware", help="the firmware sources")
    parser.add_argument("--out", type=Path, default=ROOT / "workloads/w2/build", help="where the image is written")
    args = parser.parse_args(argv)
    objcopy = args.objcopy or objcopy_of(args.gcc)
    manifest = build(args.gcc, objcopy, args.source, args.out)
    print(f"{manifest['image']}: {manifest['image_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
