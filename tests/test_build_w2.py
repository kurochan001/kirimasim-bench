# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the M2b image builder: word order, padding and size.

    python3 -m unittest discover -s tests
"""

import importlib.util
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


if __name__ == "__main__":
    unittest.main()
