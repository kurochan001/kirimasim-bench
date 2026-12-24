# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the adapters under simulators/: the commands they build.

    python3 -m unittest discover -s tests
"""

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_session", ROOT / "tools/run_session.py")
run_session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_session)

DESIGN = Path("bench/design.sv")
WORK = Path("/tmp/work")


class AdapterTests(unittest.TestCase):
    def test_every_adapter_has_its_interface(self):
        for name, display in (("kirimasim", "kirimasim"), ("icarus", "Icarus Verilog"),
                              ("verilator", "Verilator"), ("lyra", "Lyra"),
                              ("xezim", "Xezim")):
            module = run_session.adapter(name)
            self.assertEqual((module.NAME, module.DISPLAY), (name, display))
            self.assertEqual(module.result_line("design n=1 r=0\nother\n", "design"), "design n=1 r=0")

    def test_kirimasim_reads_the_design_each_run(self):
        module = run_session.adapter("kirimasim")
        self.assertIsNone(module.build("kirimasim", DESIGN, WORK))
        self.assertEqual(module.command("kirimasim", DESIGN, WORK, 7), ["kirimasim", "bench/design.sv", "+n=7"])
        self.assertEqual(module.command("kirimasim", DESIGN, WORK, 7, ["--tier=native"])[:2],
                         ["kirimasim", "--tier=native"])

    def test_icarus_builds_then_runs_vvp(self):
        module = run_session.adapter("icarus")
        self.assertEqual(module.build("bin/iverilog", DESIGN, WORK)[0][:2], ["bin/iverilog", "-g2012"])
        self.assertEqual(module.command("bin/iverilog", DESIGN, WORK, 7),
                         ["bin/vvp", "-n", "/tmp/work/bench.vvp", "+n=7"])

    def test_verilator_builds_then_runs_the_program(self):
        module = run_session.adapter("verilator")
        self.assertIn("--binary", module.build("bin/verilator", DESIGN, WORK)[0])
        self.assertIn("--threads", module.build("bin/verilator", DESIGN, WORK, ["--threads", "4"])[0])
        self.assertEqual([p.name for p in module.programs("bin/verilator")], ["verilator", "verilator_bin"])
        self.assertEqual(module.command("bin/verilator", DESIGN, WORK, 7), ["/tmp/work/obj/Vbench", "+n=7"])

    def test_lyra_builds_then_runs_the_program(self):
        module = run_session.adapter("lyra")
        steps = module.build("bin/lyra", DESIGN, WORK)
        self.assertEqual(steps[0][:4], ["bin/lyra", "build", "--top", "design"])
        self.assertEqual(module.build("bin/lyra", DESIGN, WORK, ["-O3"])[0][:3], ["bin/lyra", "build", "-O3"])
        self.assertEqual(module.command("bin/lyra", DESIGN, WORK, 7), ["/tmp/work/program", "+n=7"])

    def test_xezim_reads_the_design_each_run_without_its_cache(self):
        module = run_session.adapter("xezim")
        self.assertIsNone(module.build("xezim", DESIGN, WORK))
        self.assertEqual(module.command("xezim", DESIGN, WORK, 7),
                         ["xezim", "--no-cache", "--max-time", "1000s", "-s", "design", "bench/design.sv", "+n=7"])

    def test_a_tool_without_version_records_its_commit(self):
        lock = {"tools": {"lyra": {"commit": "abc"}}}
        self.assertEqual(run_session.version_of("lyra", "lyra", run_session.adapter("lyra"), lock), "commit abc")

    def test_a_tool_with_version_records_the_first_line(self):
        adapter = SimpleNamespace(VERSION_OPTION="--version")
        self.assertTrue(run_session.version_of("python", sys.executable, adapter, {}).startswith("Python"))


if __name__ == "__main__":
    unittest.main()
