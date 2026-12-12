# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the M2b image builder: word order, padding and size.

    python3 -m unittest discover -s tests
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_w2", ROOT / "tools/build_w2.py")
build_w2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_w2)


class BuildW2Tests(unittest.TestCase):
    def test_words_are_little_endian(self):
        self.assertEqual(build_w2.binary_to_hex(b"\x01\x02\x03\x04"), "04030201\n")

    def test_a_short_last_word_is_padded(self):
        self.assertEqual(build_w2.binary_to_hex(b"\x01\x02\x03"), "00030201\n")

    def test_an_empty_image_is_empty(self):
        self.assertEqual(build_w2.binary_to_hex(b""), "")

    def test_objcopy_is_derived_from_gcc(self):
        self.assertEqual(build_w2.objcopy_of("riscv64-unknown-elf-gcc"), "riscv64-unknown-elf-objcopy")
        with self.assertRaises(ValueError):
            build_w2.objcopy_of("clang")

    def test_the_image_is_padded_to_the_core_origin(self):
        self.assertEqual(build_w2.pad_image(b"\x01\x02\x03\x04"), b"\0" * 0x80 + b"\x01\x02\x03\x04")
        with self.assertRaises(ValueError):
            build_w2.pad_image(b"x", base=0x100080, origin=0x100000)

    def test_the_image_must_fit_the_ram(self):
        self.assertIsNone(build_w2.image_size_problem(b"\0" * (build_w2.RAM_BYTES - 0x80)))
        self.assertIn("RAM", build_w2.image_size_problem(b"\0" * (build_w2.RAM_BYTES - 0x80 + 1)))

    def test_verify_accepts_the_recorded_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, out = root / "source", root / "out"
            source.mkdir()
            out.mkdir()
            for name in ("start.S", "main.c", "linker.ld"):
                (source / name).write_text(name, encoding="utf-8")
            (out / "ram.hex").write_text("00000000\n", encoding="ascii")
            manifest = {"schema": 1, "image": "ram.hex", "base": build_w2.BASE,
                        "origin": build_w2.ORIGIN,
                        "sources": {name: build_w2.sha256(source / name)
                                    for name in ("start.S", "main.c", "linker.ld")},
                        "image_sha256": build_w2.sha256(out / "ram.hex")}
            (out / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(build_w2.verify(out, source), manifest)

    def test_verify_rejects_stale_sources_and_images(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, out = root / "source", root / "out"
            source.mkdir()
            out.mkdir()
            for name in ("start.S", "main.c", "linker.ld"):
                (source / name).write_text(name, encoding="utf-8")
            (out / "ram.hex").write_text("00000000\n", encoding="ascii")
            manifest = {"schema": 1, "image": "ram.hex", "base": build_w2.BASE,
                        "origin": build_w2.ORIGIN,
                        "sources": {name: build_w2.sha256(source / name)
                                    for name in ("start.S", "main.c", "linker.ld")},
                        "image_sha256": build_w2.sha256(out / "ram.hex")}
            path = out / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            (source / "main.c").write_text("changed", encoding="utf-8")
            with self.assertRaises(SystemExit):
                build_w2.verify(out, source)
            (source / "main.c").write_text("main.c", encoding="utf-8")
            (out / "ram.hex").write_text("00000001\n", encoding="ascii")
            with self.assertRaises(SystemExit):
                build_w2.verify(out, source)

    def test_a_firmware_may_list_its_own_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            for name in ("start.S", "port.c", "port.h", "linker.ld"):
                (source / name).write_text(name, encoding="utf-8")
            compile, headers, linker = build_w2.inputs(source, [source / "start.S", source / "port.c"],
                                                       [source / "port.h"])
            self.assertEqual([p.name for p in compile], ["start.S", "port.c"])
            self.assertEqual(linker, source.resolve() / "linker.ld")
            digests = build_w2.source_digests(source, compile, headers)
            self.assertEqual(sorted(digests), ["linker.ld", "port.c", "port.h", "start.S"])
            (source / "main.c").write_text("main.c", encoding="utf-8")
            self.assertEqual(sorted(build_w2.source_digests(source)), ["linker.ld", "main.c", "start.S"])

    def test_verify_needs_a_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(SystemExit):
                build_w2.verify(root, root)


if __name__ == "__main__":
    unittest.main()
