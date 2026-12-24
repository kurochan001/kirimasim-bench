# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the W4 runner: the inputs and commands of each simulator, the
result line and cycle count, and a session with a fake simulator.

    python3 -m unittest discover -s tests
"""

import contextlib
import ctypes
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_w4", ROOT / "tools/run_w4.py")
run_w4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_w4)

INFO = {"machine": {"cpu": "c", "cores": 1, "memory_gib": 1, "os": "o", "load_average": [0]}, "runs": 1,
        "timeout_seconds": 30, "load_limit": 1000, "core": None, "tools": {}}


def mode(name="kirimasim", **changes):
    base = {"tool": name, "display": name, "state": 4, "threads": 1, "speed": "slow", "options": []}
    return SimpleNamespace(name=name, **{**base, **changes})

COMMIT = "fedcba9876543210fedcba9876543210fedcba98"

# A fake simulator: it prints what a RTLMeter testbench and the counter print.
FAKE = """#!{python}
import sys
if '--version' in sys.argv:
    print('Fake 1')
    sys.exit(0)
n = next((int(a.split('=')[1]) for a in sys.argv if a.startswith('+iterations=')), None)
if n is not None:
    print('Iterations: %d' % n)
print('TEST PASSED')
print('rtlmeter_cycles %d' % ({cycles}))
"""


def entry(folder: Path, path: str) -> dict:
    target = folder / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(path + "\n", encoding="utf-8")
    return {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}


def design(root: Path, cycles: str = "50 if n is None else 100 + 10 * n") -> tuple[dict, Path, Path]:
    """A list, a cache that holds its files, and a fake kirimasim."""
    cache = root / "cache"
    folder = cache / "Core" / COMMIT
    config = {"schema": 1, "kind": "rtlmeter", "name": "core", "design": "Core", "configuration": "default",
              "repository": "https://github.com/verilator/rtlmeter.git", "commit": COMMIT,
              "licence": "Apache-2.0", "pass_lines": ["TEST PASSED"], "descriptor_sha256": "d" * 64,
              "top": "tb", "main_clock": "tb.clk", "verilog_defines": ["WIDTH=32"],
              "defines": [{"name": "VERILATOR", "reason": "r"}],
              "options": [{"simulator": "kirimasim", "arguments": ["--timescale=1ns/1ps"], "reason": "r"}],
              "post_hook": entry(folder, "tests/post.bash"),
              "licence_files": [entry(folder, "LICENSE-core")],
              "sources": [entry(folder, "src/defs.h"), entry(folder, "src/core.v")],
              "includes": [entry(folder, "src/inc/a.vh"), entry(folder, "src/inc/b.vh"),
                           entry(folder, "src/cfg/c.vh")],
              "tests": [{"name": "hello", "expected_cycles": 50, "files": [entry(folder, "tests/hello/program.hex")]},
                        {"name": "sort", "count": 20, "expected_cycles": 300, "cycles_small": 110,
                         "arguments": ["+quiet"], "files": [entry(folder, "tests/sort/program.hex")]}]}
    path = root / "core.toml"
    path.write_text("schema = 1\n", encoding="utf-8")
    config["path"] = path
    fake = root / "fake-kirimasim"
    fake.write_text(FAKE.format(python=sys.executable, cycles=cycles), encoding="utf-8")
    fake.chmod(0o755)
    return config, cache, fake


class ModelTests(unittest.TestCase):
    def test_inputs_hold_the_list_s_files_folders_and_defines(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            folder = cache / "Core" / COMMIT
            given = run_w4.inputs(config, folder)
        self.assertEqual(given.sources, [str(folder / "src/defs.h"), str(folder / "src/core.v"), str(run_w4.COUNTER)])
        self.assertEqual(given.includes, [f"-I{folder / 'src/inc'}", f"-I{folder / 'src/cfg'}", f"-I{run_w4.RTL}"])
        self.assertEqual(given.defines, ["-DWIDTH=32", "-DVERILATOR", "-D__RTLMETER_MAIN_CLOCK=tb.clk"])

    def test_each_simulator_has_its_build_and_run_command(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            given = run_w4.inputs(config, cache / "Core" / COMMIT)
            work = Path(directory) / "work"
            steps, start = run_w4.model("kirimasim", "/k/kirimasim", config, given, work)
            self.assertIsNone(steps)
            self.assertEqual(start[:4], ["/k/kirimasim", "--top=tb", "--single-unit", "--timescale=1ns/1ps"])
            steps, start = run_w4.model("icarus", "/i/bin/iverilog", config, given, work)
            self.assertEqual(steps[0][:5], ["/i/bin/iverilog", "-g2012", "-s", "tb", "-o"])
            self.assertNotIn("--timescale=1ns/1ps", steps[0])
            self.assertEqual(start, ["/i/bin/vvp", "-n", str(work / "image.vvp")])
            steps, start = run_w4.model("verilator", "verilator", config, given, work, None, ["--threads", "4"])
            self.assertIn("-Wno-fatal", steps[0])
            self.assertEqual(steps[0][3:5], ["--threads", "4"])
            self.assertEqual(start, [str(work / "obj" / "Vtb")])
            steps, start = run_w4.model("xezim", "xezim", config, given, work)
            self.assertIsNone(steps)
            self.assertEqual(start[-1], str(run_w4.COUNTER))
            steps, start = run_w4.model("lyra", "/l/lyra", config, given, work)
            self.assertEqual(steps[0][:5], ["/l/lyra", "build", "--top", "tb", "--single-unit"])
            self.assertIn(f"-I{run_w4.RTL}", steps[0])
            self.assertIn("-D__RTLMETER_MAIN_CLOCK=tb.clk", steps[0])
            self.assertEqual(steps[0][-1], str(run_w4.COUNTER))
            self.assertEqual(start, [str(work / "program")])
            with self.assertRaises(SystemExit):
                run_w4.model("other", "x", config, given, work)

    def test_cpp_files_reach_each_simulator_as_its_documents_describe(self):
        """Stage 3 (docs/notes/rtlmeter-stage3-proposal.md, S3 A)."""
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            folder = cache / "Core" / COMMIT
            config.update(cpp_sources=[entry(folder, "src/dpi/a.cpp"), entry(folder, "src/dpi/b.cpp")],
                          cpp_includes=[entry(folder, "src/dpi/a.h")], cpp_defines=["FAST=1"])
            given = run_w4.inputs(config, folder)
            sources = [str(folder / "src/dpi/a.cpp"), str(folder / "src/dpi/b.cpp")]
            flags = [f"-I{folder / 'src/dpi'}", "-DFAST=1"]
            self.assertEqual((given.cpp_sources, given.cpp_flags), (sources, flags))
            self.assertIn(config["cpp_sources"][0], run_w4.entries_of(config))
            work = Path(directory) / "work"
            steps, start = run_w4.model("kirimasim", "/k/kirimasim", config, given, work, "/k/include")
            stem = str(work / "libdpi")
            self.assertEqual(start[-2:], ["-sv_lib", stem])
            self.assertEqual(steps[0][1:5], ["-shared", "-fPIC", "-std=c++17", "-O2"])
            self.assertEqual(steps[0][-len(sources):], sources)
            self.assertIn("-I/k/include", steps[0])
            self.assertTrue(set(flags) <= set(steps[0]))
            steps, _ = run_w4.model("verilator", "verilator", config, given, work)
            self.assertEqual(steps[0][-2:], sources)
            self.assertIn(["-CFLAGS", "-DFAST=1"], [steps[0][i:i + 2] for i in range(len(steps[0]))])
            _, start = run_w4.model("xezim", "xezim", config, given, work)
            self.assertEqual(start[-2:], sources)
            self.assertIn(" ".join(flags), start)
            steps, _ = run_w4.model("lyra", "/l/lyra", config, given, work)
            self.assertIn(["--dpi-link", sources[1]], [steps[0][i:i + 2] for i in range(len(steps[0]))])

    @unittest.skipIf(shutil.which(os.environ.get("CXX") or "c++") is None, "no C++ compiler")
    def test_the_dpi_library_is_built_and_can_be_called(self):
        """A small C++ file of our own, built by the step that kirimasim's runs use."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "inc").mkdir()
            (root / "inc/offset.h").write_text("#define OFFSET (BASE + 1)\n", encoding="utf-8")
            (root / "add.cpp").write_text('#include "offset.h"\nextern "C" int add(int a, int b) '
                                          "{ return a + b + OFFSET; }\n", encoding="utf-8")
            given = run_w4.inputs({"top": "t", "main_clock": "t.clk", "sources": [],
                                   "cpp_sources": [{"path": "add.cpp"}], "cpp_includes": [{"path": "inc/offset.h"}],
                                   "cpp_defines": ["BASE=10"]}, root)
            step, stem = run_w4.dpi_library(given, root, None)
            result = run_w4.RUN_SESSION.run_command(step, root, 120)
            self.assertEqual(result["exit_code"], 0, result["stderr"])
            library = ctypes.CDLL(stem + (".dylib" if sys.platform == "darwin" else ".so"))
            self.assertEqual(library.add(2, 3), 16)

    def test_plusargs_put_the_count_first(self):
        self.assertEqual(run_w4.plusargs({"count": 5, "arguments": ["+quiet"]}, 1), ["+iterations=1", "+quiet"])
        self.assertEqual(run_w4.plusargs({"name": "hello"}, 1), [])

    def test_a_test_s_files_are_copied_by_name(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            work = Path(directory) / "work"
            work.mkdir()
            run_w4.stage(config["tests"][1], cache / "Core" / COMMIT, work)
            self.assertEqual((work / "program.hex").read_text(encoding="utf-8"), "tests/sort/program.hex\n")


class LineTests(unittest.TestCase):
    def test_the_line_has_the_count_the_testbench_read_and_the_pass(self):
        self.assertEqual(run_w4.make_line("Iterations: 7\nx TEST PASSED y\n", "c_sort", ["TEST PASSED"]),
                         "c_sort n=7 pass=1")
        self.assertEqual(run_w4.make_line("Iterations: 7\nTEST FAILED\n", "c_sort", ["TEST PASSED"]),
                         "c_sort n=7 pass=0")
        self.assertEqual(run_w4.make_line("TEST PASSED\n", "c_hello", ["TEST PASSED"]), "c_hello pass=1")
        self.assertEqual(run_w4.make_line("A\n", "c", ["A", "B"]), "c pass=0")

    def test_the_cycle_count_is_the_counter_s_last_line(self):
        self.assertEqual(run_w4.cycles_of("rtlmeter_cycles 5\nrtlmeter_cycles 12\n"), 12)
        self.assertIsNone(run_w4.cycles_of("TEST PASSED\n"))

    def test_verilator_must_match_and_the_others_may_differ_by_one(self):
        self.assertIsNone(run_w4.cycles_problem("verilator", 100, 100))
        self.assertIn("expected 100", run_w4.cycles_problem("verilator", 101, 100))
        self.assertIsNone(run_w4.cycles_problem("xezim", 99, 100))
        self.assertIn("within 1", run_w4.cycles_problem("xezim", 98, 100))
        self.assertEqual(run_w4.cycles_problem("icarus", None, 100), "no cycle count")

    def test_cases_are_named_after_the_list_and_the_test(self):
        with tempfile.TemporaryDirectory() as directory:
            config, _, _ = design(Path(directory))
        cases = run_w4.cases_of([config], set())
        self.assertEqual([c["name"] for c in cases], ["core_hello", "core_sort"])
        self.assertEqual((cases[0]["count"], cases[0]["expected_small"]), (None, "core_hello pass=1"))
        self.assertEqual((cases[1]["expected"], cases[1]["expected_small"]), ("core_sort n=20 pass=1",
                                                                            "core_sort n=1 pass=1"))
        self.assertEqual([c["name"] for c in run_w4.cases_of([config], {"core_sort"})], ["core_sort"])


class FetchTests(unittest.TestCase):
    def test_cached_files_are_checked_without_fetching(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            self.assertEqual(run_w4.fetch_design(config, cache), (cache / "Core" / COMMIT).resolve())
            (cache / "Core" / COMMIT / "src/core.v").write_text("changed\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                run_w4.fetch_design(config, cache)

    def test_a_fetch_writes_a_partial_file_of_its_own(self):
        """Two runs that share the cache, such as one per simulator, do not write the same file."""
        content = b"module m; endmodule\n"
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "src/m.v"
            target.parent.mkdir()
            other = target.with_name("m.v.1.partial")
            other.write_bytes(b"another run's\n")
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = content
            with mock.patch.object(run_w4.urllib.request, "urlopen", return_value=response):
                problem = run_w4.fetch_one("https://example.com/m.v", target, hashlib.sha256(content).hexdigest())
            self.assertIsNone(problem)
            self.assertEqual(sorted(p.name for p in target.parent.iterdir()), ["m.v", "m.v.1.partial"])
            self.assertEqual(other.read_bytes(), b"another run's\n")

    def test_a_refused_download_is_tried_again(self):
        def refused(code):
            return urllib.error.HTTPError("https://example.com/m.v", code, "no", {}, None)
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b"m"
        with mock.patch.object(run_w4.time, "sleep") as slept:
            with mock.patch.object(run_w4.urllib.request, "urlopen", side_effect=[refused(429), refused(503), response]):
                self.assertEqual(run_w4.download("https://example.com/m.v", (1, 2, 3)), b"m")
            self.assertEqual([call.args[0] for call in slept.call_args_list], [1, 2])
            with mock.patch.object(run_w4.urllib.request, "urlopen", side_effect=refused(404)) as opened:
                with self.assertRaises(urllib.error.HTTPError):
                    run_w4.download("https://example.com/m.v", (1, 2, 3))
            self.assertEqual(opened.call_count, 1)
            with mock.patch.object(run_w4.urllib.request, "urlopen", side_effect=refused(429)) as opened:
                with self.assertRaises(urllib.error.HTTPError):
                    run_w4.download("https://example.com/m.v", (1, 2, 3))
            self.assertEqual(opened.call_count, 4)

    def test_raw_url(self):
        self.assertEqual(run_w4.raw_url("https://github.com/a/b.git", "c", "designs/X/f.v"),
                         "https://raw.githubusercontent.com/a/b/c/designs/X/f.v")


class RunTests(unittest.TestCase):
    def run_check(self, cycles: str, check: bool = True, counts: str = "one", slow: bool = False):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, fake = design(Path(directory), cycles)
            if slow:
                config["tests"][1].update({"count_slow": 5, "cycles_slow": 150})
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = run_w4.check_or_record([config], run_w4.cases_of([config], set()), [mode()],
                                                {"kirimasim": str(fake)}, cache, 30, check, counts)
        return status, out.getvalue(), err.getvalue()

    def test_check_compares_the_line_and_the_cycles(self):
        status, out, err = self.run_check("50 if n is None else 100 + 10 * n")
        self.assertEqual(status, 0, err)
        self.assertIn("core_sort: kirimasim: core_sort n=1 pass=1 cycles=110", out)

    def test_check_fails_on_a_wrong_cycle_count(self):
        status, _, err = self.run_check("50 if n is None else 200")
        self.assertEqual(status, 1)
        self.assertIn("200 cycles, expected 110", err)

    def test_record_prints_without_comparing(self):
        status, out, _ = self.run_check("50 if n is None else 200", check=False)
        self.assertEqual(status, 0)
        self.assertIn("cycles=200 (expected 110)", out)

    def test_record_full_uses_the_count_of_the_mode_s_speed(self):
        cycles = "50 if n is None else 100 + 10 * n"
        self.assertIn("n=20 pass=1 cycles=300 (expected 300)", self.run_check(cycles, False, "full")[1])
        self.assertIn("n=5 pass=1 cycles=150 (expected 150)", self.run_check(cycles, False, "full", True)[1])
        self.assertIn("n=5 pass=1 cycles=150 (expected 150)", self.run_check(cycles, False, "slow", True)[1])

    def test_a_skipped_simulator_is_not_run(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, _ = design(Path(directory))
            config["skip"] = [{"simulator": "kirimasim", "reason": "a reason"}]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = run_w4.check_or_record([config], run_w4.cases_of([config], set()), [mode()],
                                                {"kirimasim": "/does/not/exist"}, cache, 30, True)
        self.assertEqual(status, 0)
        self.assertIn("core_sort: kirimasim: skipped (a reason)", out.getvalue())

    def measure(self, cycles: str, slow: bool = False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config, cache, fake = design(root, cycles)
            config["notice"] = "A notice."
            if slow:
                config["tests"][1].update({"count_slow": 5, "cycles_slow": 150})
            out = root / "out"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                status = run_w4.measure_session([config], run_w4.cases_of([config], set()), [mode()],
                                                {"kirimasim": str(fake)}, cache, INFO, out)
            document = json.loads((out / "results.json").read_text(encoding="utf-8"))
            summary = (out / "summary.md").read_text(encoding="utf-8")
        return status, document, summary

    def test_measure_session_times_the_tests_with_a_count(self):
        status, document, summary = self.measure("50 if n is None else 100 + 10 * n")
        self.assertEqual(status, 0)
        self.assertEqual(document["status"], "ok")
        self.assertEqual(document["counts"], {"core_sort": 20})
        record = document["results"]["kirimasim"]["core_sort"]
        self.assertNotIn("error", record)
        self.assertEqual([r["cycles"] for r in record["runs"]["large"]], [300])
        self.assertEqual(document["workload"]["lists"]["core"]["commit"], COMMIT)
        self.assertTrue(summary.startswith("A notice.\n\n## Four-state simulators\n"))
        self.assertEqual((record["count"], record["units"]), (20, 190))
        self.assertIn("| core_sort | 1,000 cycles | 20 | too short |", summary)

    def test_a_smaller_count_has_cycles_of_its_own(self):
        status, document, summary = self.measure("50 if n is None else 100 + 10 * n", slow=True)
        self.assertEqual(status, 0)
        record = document["results"]["kirimasim"]["core_sort"]
        self.assertEqual((record["count"], record["units"]), (5, 40))
        self.assertIn("| core_sort | 1,000 cycles | 5 | too short |", summary)

    def test_measure_session_marks_a_wrong_cycle_count(self):
        status, document, _ = self.measure("50 if n is None else 110 if n == 1 else 290")
        self.assertEqual(status, 1)
        record = document["results"]["kirimasim"]["core_sort"]
        self.assertEqual((record["stage"], record["error"]), ("cycles", "290 cycles, expected 300 within 1"))

    def test_measure_session_needs_recorded_small_cycles(self):
        with tempfile.TemporaryDirectory() as directory:
            config, cache, fake = design(Path(directory))
            config["tests"][1]["cycles_small"] = 0
            with self.assertRaises(SystemExit):
                run_w4.measure_session([config], run_w4.cases_of([config], set()), [mode()],
                                       {"kirimasim": str(fake)}, cache, INFO, Path(directory) / "out")


class ListsTests(unittest.TestCase):
    def test_every_list_loads_and_has_its_small_cycles_recorded(self):
        paths = sorted((ROOT / "workloads/w4").glob("*.toml"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path.name):
                config = run_w4.load_list(path)
                self.assertEqual(config["name"], path.stem)
                for test in config["tests"]:
                    if "count" in test:
                        self.assertGreater(test["cycles_small"], 0)

    def test_the_counter_names_the_clock_by_a_plain_path(self):
        text = run_w4.COUNTER.read_text(encoding="utf-8")
        self.assertIn("module __rtlmeter_utils;", text)
        self.assertNotIn("$root", text.split("module __rtlmeter_utils;", 1)[1])
        include = (run_w4.RTL / "__rtlmeter_top_include.vh").read_text(encoding="utf-8")
        self.assertIn("__rtlmeter_utils __rtlmeter_utils_u();", include)


if __name__ == "__main__":
    unittest.main()
