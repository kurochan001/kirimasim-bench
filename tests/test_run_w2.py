# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the M2b runner: source checks and the simulator commands.

    python3 -m unittest discover -s tests
"""

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_w2", ROOT / "tools/run_w2.py")
run_w2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_w2)


class RunW2Tests(unittest.TestCase):
    def test_raw_url(self):
        self.assertEqual(run_w2.raw_url("https://github.com/a/b.git", "c", "flow/x.v"),
                         "https://raw.githubusercontent.com/a/b/c/flow/x.v")

    def test_a_file_is_checked_by_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.v"
            path.write_bytes(b"x")
            run_w2.verify_file(path, hashlib.sha256(b"x").hexdigest())
            with self.assertRaises(SystemExit):
                run_w2.verify_file(path, "0" * 64)

    def test_cached_rtl_is_checked_without_fetching(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory)
            target = cache / "commit" / "x.v"
            target.parent.mkdir()
            target.write_bytes(b"x")
            config = {"source_commit": "commit", "source_repository": "https://github.com/a/b.git",
                      "source_prefix": "flow", "rtl": [{"path": "x.v", "sha256": hashlib.sha256(b"x").hexdigest()}]}
            self.assertEqual(run_w2.fetch_rtl(config, cache), [target.resolve()])

    def test_plusargs(self):
        self.assertEqual(run_w2.plusargs(Path("/x/ram.hex"), 7, 100),
                         ["+image=/x/ram.hex", "+n=7", "+cycles=100"])

    def test_each_simulator_has_its_build_and_run_command(self):
        config = {"top": "top"}
        testbench = Path("/x/tb.sv")
        rtl = [Path("/x/core.v")]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            image = Path("/x/ram.hex")
            steps, command = run_w2.model("kirimasim", "kirimasim", config, testbench, rtl, work, image, 7, 100)
            self.assertIsNone(steps)
            self.assertEqual(command[:4], ["kirimasim", "--single-unit", "/x/tb.sv", "/x/core.v"])
            self.assertEqual(command[-3:], ["+image=/x/ram.hex", "+n=7", "+cycles=100"])

            steps, command = run_w2.model("icarus", "/x/iverilog", config, testbench, rtl, work, image, 7, 100)
            self.assertEqual(steps[0][:3], ["/x/iverilog", "-g2012", "-s"])
            self.assertEqual(command[0], "/x/vvp")

            steps, command = run_w2.model("verilator", "/x/verilator", config, testbench, rtl, work, image, 7, 100)
            self.assertIn("--binary", steps[0])
            self.assertEqual(command[0].split("/")[-1], "Vtop")

            steps, command = run_w2.model("lyra", "/x/lyra", config, testbench, rtl, work, image, 7, 100)
            self.assertIn("--single-unit", steps[0])
            self.assertEqual(command[0].split("/")[-1], "program")

    def test_the_result_line_is_the_firmware_line(self):
        self.assertEqual(run_w2.result_line("note\nibex_sort n=1 crc=1 sum=2\nfirmware exit 0 cycles 9\n",
                                            "ibex_sort"), "ibex_sort n=1 crc=1 sum=2")


if __name__ == "__main__":
    unittest.main()
