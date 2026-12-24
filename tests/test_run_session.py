# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of tools/run_session.py, with a fake simulator.

    python3 -m unittest discover -s tests
"""

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import statistics
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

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
    base = {"name": "a", "count": 10, "class": "common", "unit": "steps", "per": 1000,
            "expected": "a n=10 r=20", "expected_small": "a n=1 r=2"}
    base.update(changes)
    return base


def mode(name="fake", **changes):
    base = {"tool": "fake", "display": name.capitalize(), "state": 4, "threads": 1, "speed": "slow", "options": []}
    base.update(changes)
    return SimpleNamespace(name=name, **base)


def info(**changes):
    base = {"machine": {"cpu": "CPU", "cores": 1, "memory_gib": 1, "os": "OS", "load_average": [0.0]},
            "runs": 5, "load_limit": 0.5, "core": None,
            "tools": {"fake": {"version": "Fake 1", "display": "Fake", "matches_lock": True}}}
    base.update(changes)
    return base


def times(small, large, count=10, build=None, **changes):
    """A record as measure makes it, from the seconds of its runs."""
    base, whole = statistics.median(small), statistics.median(large)
    return {"count": count, "build_seconds": build, "base_seconds": base, "whole_seconds": whole,
            "simulation_seconds": whole - base, "units": count - 1, "too_short": whole - base < 1,
            "spread": (max(large) - min(large)) / whole, "max_rss_mib": 5.0, "build_max_rss_mib": None,
            "runs": {"small": [{"seconds": s} for s in small], "large": [{"seconds": s} for s in large]}, **changes}


class RunSessionTests(unittest.TestCase):
    def test_a_measured_case_has_its_runs_and_seconds(self):
        record = run_session.measure(FAKE, "fake", case(), Path("a.sv"), 2, 10)
        self.assertNotIn("error", record, record)
        self.assertEqual(len(record["runs"]["small"]), 2)
        self.assertEqual(len(record["runs"]["large"]), 2)
        self.assertEqual(record["runs"]["large"][0]["result_line"], "a n=10 r=20")
        self.assertEqual(record["base_seconds"], statistics.median(r["seconds"] for r in record["runs"]["small"]))
        self.assertIsNotNone(record["simulation_seconds"])
        self.assertEqual((record["units"], record["too_short"], record["loaded"]), (9, True, False))
        self.assertEqual(record["commands"]["large"], [PYTHON, "-c", SCRIPT, "10"])
        self.assertIn("load_after", record["runs"]["small"][0])

    def test_a_failure_stops_the_runs(self):
        record = run_session.measure(FAKE, "fake", case(expected="a n=10 r=21"), Path("a.sv"), 5, 10)
        self.assertEqual([len(record["runs"][stage]) for stage in ("warmup", "small", "large")], [1, 1, 1])

    def test_a_case_without_a_count_times_only_its_start(self):
        record = run_session.measure(FAKE, "fake", case(count=None), Path("a.sv"), 2, 10)
        self.assertEqual(len(record["runs"]["small"]), 2)
        self.assertNotIn("simulation_seconds", record)
        self.assertGreater(record["base_seconds"], 0)

    def test_a_first_run_can_be_the_build(self):
        record = run_session.measure(FAKE, "fake", case(), Path("a.sv"), 1, 10, first_run_builds=True)
        self.assertEqual(record["build"]["steps"][0]["command"][-1], "1")
        self.assertGreater(record["build_seconds"], 0)

    def test_a_run_above_the_load_limit_marks_the_record(self):
        with mock.patch.object(run_session, "load_now", return_value=3.0), \
                mock.patch.object(run_session, "SETTLE", 0), \
                mock.patch.object(run_session, "settle", return_value=0.0):
            self.assertTrue(run_session.measure(FAKE, "fake", case(), Path("a.sv"), 1, 10, limit=2)["loaded"])
            self.assertFalse(run_session.measure(FAKE, "fake", case(), Path("a.sv"), 1, 10, limit=4)["loaded"])

    def test_settle_waits_for_the_load_of_a_build(self):
        with mock.patch.object(run_session, "load_now", side_effect=[9, 9, 1]), \
                mock.patch.object(run_session.time, "sleep") as sleep:
            run_session.settle(2, longest=100, pause=5)
        self.assertEqual(sleep.call_count, 2)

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
        text = run_session.summary([case()], [mode()], {"fake": {"a": {"skipped": "two-state engine"}}}, info())
        self.assertIn("| a | 1,000 steps | 10 | skipped |", text)
        self.assertIn("- Fake: Fake 1\n", text)

    def test_states_and_threads_have_tables_of_their_own(self):
        modes = [mode("four"), mode("two", state=2), mode("many", state=2, threads=4)]
        record = times([1.0], [11.0])
        text = run_session.summary([case()], modes, {m.name: {"a": record} for m in modes}, info())
        self.assertEqual([line for line in text.splitlines() if line.startswith("## ")],
                         ["## Four-state simulators", "## Two-state simulators",
                          "## Two-state simulators, several threads", "## The session"])

    def test_a_cell_has_the_time_of_the_work_and_its_range(self):
        # 10 seconds for 9 steps, on the scale of 1,000 steps.
        self.assertEqual(run_session.work_cell(times([1, 1, 1], [11, 11, 11]), case()), "1,111 (1,111 to 1,111)")
        self.assertTrue(run_session.work_cell(times([1, 1, 1], [10, 11, 12]), case()).endswith(" \\*"))
        self.assertEqual(run_session.work_cell(times([1], [1.5]), case()), "too short")
        self.assertEqual(run_session.work_cell({"error": "x", "stage": "build"}, case()), "fails (build)")
        self.assertEqual(run_session.work_cell(None, case()), "—")

    def test_two_counts_compare_by_the_work(self):
        both = case(count_fast=100, expected_fast="a n=100 r=200")
        self.assertEqual(run_session.counted(both, mode())["count"], 10)
        fast = run_session.counted(both, mode(speed="fast"))
        self.assertEqual((fast["count"], fast["expected"]), (100, "a n=100 r=200"))
        modes = [mode("slow", state=2), mode("fast", state=2, speed="fast")]
        records = {"slow": {"a": times([1], [10])}, "fast": {"a": times([1], [100], count=100)}}
        text = run_session.summary([both], modes, records, info())
        self.assertIn("| a | 1,000 steps | 10 and 100 | 1,000 (1,000 to 1,000) | 1,000 (1,000 to 1,000) |", text)

    def test_the_regression_table_is_computed_for_the_smallest_count(self):
        both = case(count_fast=100)
        # 2 seconds of build; a run of 10 steps takes 1 + 9 seconds in both modes.
        self.assertEqual(run_session.regression_cell(times([1], [10], build=2), both), "12.00 / 102.0 / 1,002")
        self.assertEqual(run_session.regression_cell(times([1], [100], count=100, build=2), both),
                         "12.00 / 102.0 / 1,002")

    def test_numbers_have_four_digits(self):
        self.assertEqual([run_session.number(v) for v in (0, 0.012345, 1.23456, 12345.6)],
                         ["0", "0.01235", "1.235", "12,346"])

    def test_the_modes_of_a_workload(self):
        lock = {"modes": {"a": {"tool": "a", "workloads": ["w1"]}, "a-fast": {"tool": "a", "workloads": ["w1", "w2"]},
                          "b": {"tool": "b", "workloads": ["w1"]}}}

        def names(wanted, workload="w1", tools=("a",)):
            return [m.name for m in run_session.modes_of(lock, dict.fromkeys(tools, "x"), wanted, workload)]
        self.assertEqual(names(None), ["a"])
        self.assertEqual(names(["all"]), ["a", "a-fast"])
        self.assertEqual(names(["all"], "w2", ("a", "b")), ["a-fast"])
        self.assertEqual(names(["a-fast", "a"]), ["a", "a-fast"])
        for wanted, workload in ((["b"], "w1"), (["a"], "w2"), (["c"], "w1"), (None, "w2")):
            with self.subTest(wanted=wanted, workload=workload), self.assertRaises(SystemExit):
                names(wanted, workload)

    def test_the_options_of_a_mode_name_the_work_folder(self):
        native = mode(options=["--cache-dir={work}/native"])
        self.assertEqual(run_session.options_of(native, Path("/w")), ["--cache-dir=/w/native"])

    def test_a_program_that_is_not_the_pinned_version_stops_a_session(self):
        with tempfile.TemporaryDirectory() as directory:
            program = Path(directory) / "sim"
            program.write_text(f"#!{sys.executable}\nprint('Fake 2')\n", encoding="utf-8")
            program.chmod(0o755)
            lock = {"tools": {"fake": {"version_pattern": "Fake 2", "commit": "c" * 40, "tag": "v1"}}}
            found = run_session.identify({"fake": str(program)}, {"fake": FAKE}, lock)
            self.assertEqual((found["fake"]["version"], found["fake"]["matches_lock"]), ("Fake 2", True))
            self.assertEqual(found["fake"]["sha256"]["sim"], hashlib.sha256(program.read_bytes()).hexdigest())
            lock["tools"]["fake"]["version_pattern"] = "Fake 1"
            with self.assertRaisesRegex(SystemExit, "pins v1"):
                run_session.identify({"fake": str(program)}, {"fake": FAKE}, lock)
            found = run_session.identify({"fake": str(program)}, {"fake": FAKE}, lock, any_version=True)
            self.assertFalse(found["fake"]["matches_lock"])
            silent = SimpleNamespace(**{**FAKE.__dict__, "VERSION_OPTION": None})
            found = run_session.identify({"fake": str(program)}, {"fake": silent}, lock)
            self.assertIsNone(found["fake"]["matches_lock"])
        text = run_session.summary([case()], [mode()], {}, info(tools=found))
        self.assertIn("which the program cannot confirm", text)

    def test_scrub_hides_the_folders_that_were_given(self):
        with mock.patch.dict(run_session.PRIVATE, clear=True):
            run_session.keep_private({"fake": "/opt/private/bin/sim", "other": "sim"}, Path("/data/cache"))
            self.assertEqual(run_session.shown(["/opt/private/bin/sim", "/opt/private/bin/x", "/data/cache/a.sv",
                                                "/w/obj"], Path("/w")),
                             ["sim", "${FAKE}/x", "${CACHE}/a.sv", "${WORK}/obj"])

    def test_a_step_can_write_its_output_to_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "design"
            build = run_session.build_steps([([sys.executable, "-c", "print('saved')"], target)], Path(directory), 10)
            self.assertNotIn("error", build)
            self.assertEqual(target.read_text(encoding="utf-8"), "saved\n")

    @unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("taskset"), "needs taskset")
    def test_a_run_can_be_fixed_to_a_core(self):
        core = run_session.choose_core(None)
        script = "import os; print(sorted(os.sched_getaffinity(0)))"
        result = run_session.run_command([sys.executable, "-c", script], Path("."), 10, core=core["core"])
        self.assertEqual(result["stdout"], f"[{core['core']}]\n")
        self.assertIsNone(run_session.choose_core("none"))
        with self.assertRaises(SystemExit):
            run_session.choose_core("99999")

    @unittest.skipUnless(sys.platform.startswith("linux"), "reads /proc")
    def test_the_memory_of_a_child_process_counts(self):
        child = "import time; block = bytearray(80 << 20); time.sleep(0.5)"
        # The child runs under another name, as a compiler or a solver does.
        with tempfile.TemporaryDirectory() as directory:
            solver = Path(directory) / "solver"
            solver.write_text(f"#!{sys.executable}\n{child}\n", encoding="utf-8")
            solver.chmod(0o755)
            parent = f"import subprocess; subprocess.run([{str(solver)!r}])"
            result = run_session.run_command([sys.executable, "-c", parent], Path("."), 10)
        self.assertGreater(result["max_rss_mib"], 80)

    @unittest.skipUnless(sys.platform.startswith("linux"), "reads /proc")
    def test_the_memory_of_a_script_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "simulator"
            script.write_text("#!/usr/bin/env bash\nsleep 0.3\n", encoding="utf-8")
            script.chmod(0o755)
            result = run_session.run_command([str(script)], Path("."), 10)
        self.assertGreater(result["max_rss_mib"], 0)

    def session(self, out, results, left=None):
        run_session.Session(out, {"name": "w1"}, info(), [mode()], ["A notice."]).write([case()], results, left)
        return json.loads((out / "results.json").read_text(encoding="utf-8")), (out / "summary.md").read_text(encoding="utf-8")

    def test_a_session_says_whether_it_is_complete_and_was_quiet(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "out"
            document, text = self.session(out, {"fake": {"a": times([1], [10])}})
            self.assertEqual((document["schema"], document["status"], document["counts"]), (2, "ok", {"a": 10}))
            self.assertTrue(text.startswith("A notice.\n\n## Four-state simulators\n"))
            document, text = self.session(out, {"fake": {"a": times([1], [10], loaded=True)}})
            self.assertEqual(document["status"], "exploratory")
            self.assertIn("Exploratory session: the load", text)
            document, text = self.session(out, {"fake": {"a": times([1], [10], loaded=True)}}, "1 of 2 cases finished")
            self.assertEqual(document["status"], "incomplete")
            self.assertIn("Incomplete session: 1 of 2 cases finished.", text)
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["results.json", "summary.md"])
            with self.assertRaises(SystemExit):
                run_session.Session.new_folder(out)

    def test_a_w1_session_from_the_command_line(self):
        """The whole of main, with a fake kirimasim, one case and no fetching."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            program = root / "bin/kirimasim"
            program.parent.mkdir()
            program.write_text(f"#!{sys.executable}\nimport sys\n"
                               "if '--version' in sys.argv:\n    print('kirimasim 0.0.0')\n    sys.exit(0)\n"
                               "n = int(sys.argv[-1][3:])\n"
                               "print({lines!r}[n])\n".format(lines=self.lines_of("nba_burst")), encoding="utf-8")
            program.chmod(0o755)
            arguments = ["--exe", f"kirimasim={program}", "--only", "nba_burst", "--runs", "1", "--out", str(root / "out")]
            with mock.patch.object(run_session, "design_file", return_value=Path("x.sv")), \
                    mock.patch.object(run_session, "settle", return_value=0.0), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(run_session.CHECK_LISTS.check(ROOT, fetch_files=False)[0], [])
                with self.assertRaisesRegex(SystemExit, "simulators/lock.toml pins"):
                    run_session.main(arguments)
                self.assertEqual(run_session.main([*arguments, "--any-version", "--mode", "kirimasim",
                                                   "kirimasim-native-2state"]), 0)
            text = (root / "out/results.json").read_text(encoding="utf-8")
            document = json.loads(text)
        self.assertEqual(list(document["results"]), ["kirimasim", "kirimasim-native-2state"])
        self.assertFalse(document["info"]["tools"]["kirimasim"]["matches_lock"])
        self.assertIn("--state=2", document["results"]["kirimasim-native-2state"]["nba_burst"]["commands"]["large"])
        self.assertNotIn(directory, text)

    @staticmethod
    def lines_of(name):
        cases = run_session.tomllib.loads((ROOT / "workloads/w1.toml").read_text(encoding="utf-8"))["cases"]
        found = next(c for c in cases if c["name"] == name)
        return {1: found["expected_small"], found["count"]: found["expected"]}

    def test_the_adapters_and_the_exe_option_load(self):
        self.assertEqual(run_session.adapter("icarus").NAME, "icarus")
        self.assertEqual(run_session.parse_exe("icarus=/usr/bin/iverilog"), ("icarus", "/usr/bin/iverilog"))
        with self.assertRaises(argparse.ArgumentTypeError):
            run_session.parse_exe("icarus")


if __name__ == "__main__":
    unittest.main()
