# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of tools/run_session.py, with a fake simulator.

    python3 -m unittest discover -s tests
"""

import argparse
import hashlib
import importlib.util
import statistics
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_session", ROOT / "tools/run_session.py")
run_session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_session)

SCRIPT = "import sys\nn = int(sys.argv[1])\nprint(f'a n={n} r={n * 2}')\n"

# build_steps names a failed step by its program's file name, which on some
# machines is not "python", so the tests take the name from the interpreter.
PYTHON = Path(sys.executable).name


def result_line(stdout, name):
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)


def command(exe, design, work, n):
    return [sys.executable, "-c", SCRIPT, str(n)]


FAKE = SimpleNamespace(DISPLAY="Fake", VERSION_OPTION="--version", build=lambda exe, design, work: None,
                       command=command, result_line=result_line)


def case(**changes):
    base = {"name": "a", "count": 10, "class": "common",
            "expected": "a n=10 r=20", "expected_small": "a n=1 r=2"}
    base.update(changes)
    return base


class RunSessionTests(unittest.TestCase):
    def test_a_measured_case_has_its_runs_and_seconds(self):
        record = run_session.measure(FAKE, "fake", case(), Path("a.sv"), 2, 10)
        self.assertNotIn("error", record, record)
        self.assertEqual(len(record["runs"]["small"]), 2)
        self.assertEqual(len(record["runs"]["large"]), 2)
        self.assertEqual(record["runs"]["large"][0]["result_line"], "a n=10 r=20")
        self.assertEqual(record["base_seconds"], statistics.median(record["all_seconds"][0]))
        self.assertIsNotNone(record["simulation_seconds"])

    def test_a_wrong_result_line_fails_at_output(self):
        record = run_session.measure(FAKE, "fake", case(expected="a n=10 r=21"), Path("a.sv"), 1, 10)
        self.assertEqual((record["stage"], record["error"].split(",")[0]), ("output", "result line 'a n=10 r=20'"))

    def test_a_failing_run_fails_at_its_stage(self):
        failing = SimpleNamespace(**{**FAKE.__dict__,
                                     "command": lambda exe, design, work, n: [sys.executable, "-c",
                                                                              "import sys; sys.exit(3)"]})
        record = run_session.measure(failing, "fake", case(), Path("a.sv"), 1, 10)
        self.assertEqual((record["stage"], record["error"]), ("warmup", "exit code 3"))

    def test_a_failing_build_fails_at_build(self):
        builder = SimpleNamespace(**{**FAKE.__dict__,
                                     "build": lambda exe, design, work: [[sys.executable, "-c",
                                                                          "import sys; sys.exit(4)"]]})
        record = run_session.measure(builder, "fake", case(), Path("a.sv"), 1, 10)
        self.assertEqual((record["stage"], record["error"]), ("build", f"{PYTHON} exit code 4"))

    def test_check_case_keeps_the_build_diagnostics(self):
        builder = SimpleNamespace(**{**FAKE.__dict__,
                                     "build": lambda exe, design, work: [[sys.executable, "-c",
                                                                          "import sys; print('boom', file=sys.stderr); "
                                                                          "sys.exit(4)"]]})
        problem = run_session.check_case(builder, "fake", case(), Path("a.sv"), 10)
        self.assertIn(f"build: {PYTHON} exit code 4", problem)
        self.assertIn("boom", problem)

    def test_a_run_that_reaches_the_time_limit_fails(self):
        slow = SimpleNamespace(**{**FAKE.__dict__,
                                  "command": lambda exe, design, work, n: [sys.executable, "-c",
                                                                           "import time; time.sleep(5)"]})
        record = run_session.measure(slow, "fake", case(), Path("a.sv"), 1, 0.2)
        self.assertEqual(record["error"], "reached the time limit")

    def test_check_case_reads_the_small_line(self):
        self.assertIsNone(run_session.check_case(FAKE, "fake", case(), Path("a.sv"), 10))
        self.assertIn("expected 'a n=1 r=3'", run_session.check_case(FAKE, "fake", case(expected_small="a n=1 r=3"),
                                                                     Path("a.sv"), 10))

    def test_the_design_is_fetched_once_and_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            content = b"module a; endmodule\n"
            target = root / "s" / "bench" / "a.sv"
            target.parent.mkdir(parents=True)
            target.write_bytes(content)
            sources = {"s": {"repository": "https://github.com/a/b.git", "commit": "0" * 40}}
            found = run_session.design_file({"name": "a", "source": "s", "path": "bench/a.sv",
                                             "sha256": hashlib.sha256(content).hexdigest()}, sources, root)
            self.assertEqual(found, target.resolve())
            with self.assertRaises(SystemExit):
                run_session.design_file({"name": "a", "source": "s", "path": "bench/a.sv",
                                         "sha256": "0" * 64}, sources, root)

    def test_the_summary_names_the_cases_and_the_skips(self):
        info = {"machine": {"cpu": "CPU", "cores": 1, "memory_gib": 1, "os": "OS", "load_average": [0.0]},
                "runs": 5, "versions": {"fake": "Fake 1"}}
        results = {"fake": {"a": {"skipped": "two-state engine"}}}
        text = run_session.summary([case()], ["fake"], {"fake": FAKE}, results, info)
        self.assertIn("| a | common | 10 | skipped |", text)
        self.assertIn("- Fake: Fake 1", text)

    def test_the_adapters_and_the_exe_option_load(self):
        self.assertEqual(run_session.adapter("icarus").NAME, "icarus")
        self.assertEqual(run_session.parse_exe("icarus=/usr/bin/iverilog"), ("icarus", "/usr/bin/iverilog"))
        with self.assertRaises(argparse.ArgumentTypeError):
            run_session.parse_exe("icarus")


if __name__ == "__main__":
    unittest.main()
