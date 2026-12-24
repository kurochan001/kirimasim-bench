# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the M2b runner: source checks and the simulator commands.

    python3 -m unittest discover -s tests
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_w2", ROOT / "tools/run_w2.py")
run_w2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_w2)

CONFIG = {"name": "ibex_sort", "top": "top", "source_commit": "c", "testbench_sha256": "t", "count": 2,
          "expected": "ibex_sort n=2", "expected_small": "ibex_sort n=1"}
INFO = {"machine": {"cpu": "c", "cores": 1, "memory_gib": 1, "os": "o", "load_average": [0]}, "runs": 1,
        "timeout_seconds": 10, "load_limit": 1000, "core": None, "tools": {}}
RECORD = {"count": 2, "simulation_seconds": 1.0, "base_seconds": 1.0, "whole_seconds": 2.0, "units": 1,
          "too_short": False, "build_seconds": None, "max_rss_mib": 1.0, "build_max_rss_mib": None}


def mode(name, **changes):
    base = {"tool": name, "display": name, "state": 4, "threads": 1, "speed": "slow", "options": []}
    return SimpleNamespace(name=name, **{**base, **changes})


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

            steps, command = run_w2.model("verilator", "/x/verilator", config, testbench, rtl, work, image, 7, 100,
                                          ["--threads", "4"])
            self.assertIn("--binary", steps[0])
            self.assertEqual(steps[0][3:5], ["--threads", "4"])
            self.assertEqual(command[0].split("/")[-1], "Vtop")

            steps, command = run_w2.model("lyra", "/x/lyra", config, testbench, rtl, work, image, 7, 100)
            self.assertIn("--single-unit", steps[0])
            self.assertEqual(command[0].split("/")[-1], "program")

            steps, command = run_w2.model("xezim", "/x/xezim", config, testbench, rtl, work, image, 7, 100)
            self.assertIsNone(steps)
            self.assertEqual(command[:7], ["/x/xezim", "--no-cache", "--max-time", "1000s", "-s", "top", "/x/tb.sv"])
            self.assertEqual(command[-3:], ["+image=/x/ram.hex", "+n=7", "+cycles=100"])

    def test_the_result_line_is_the_firmware_line(self):
        self.assertEqual(run_w2.result_line("note\nibex_sort n=1 crc=1 sum=2\nfirmware exit 0 cycles 9\n",
                                            "ibex_sort"), "ibex_sort n=1 crc=1 sum=2")

    def test_the_coremark_line_is_made_from_its_validation_lines(self):
        stdout = ("2K performance run parameters for coremark.\n"
                  "CoreMark Size    : 666\nTotal ticks      : 4099842\nTotal time (secs): 0\n"
                  "Iterations       : 10\nCompiler version : GCC16.2.0\n"
                  "seedcrc          : 0xe9f5\n[0]crclist       : 0xe714\n[0]crcmatrix     : 0x1fd7\n"
                  "[0]crcstate      : 0x8e3a\n[0]crcfinal      : 0xfcaf\n"
                  "Errors detected\n")
        self.assertEqual(run_w2.coremark_line(stdout, "ibex_coremark"),
                         "ibex_coremark n=10 seedcrc=e9f5 crclist=e714 crcmatrix=1fd7 "
                         "crcstate=8e3a crcfinal=fcaf")
        self.assertIsNone(run_w2.coremark_line(stdout.replace("[0]crcfinal", "x"), "ibex_coremark"))

    def test_the_line_reader_follows_the_workload(self):
        self.assertIs(run_w2.line_reader({}), run_w2.result_line)
        self.assertIs(run_w2.line_reader({"output": "coremark"}), run_w2.coremark_line)

    def test_no_score_is_kept_in_diagnostics(self):
        self.assertEqual(run_w2.without_scores("a\nIterations/Sec   : 5\nb\n"), "a\nb\n")

    def test_coremark_sources_are_the_port_and_the_fetched_core(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, cache = root / "port", root / "cache"
            source.mkdir()
            files = {}
            for name in ("start.S", "core_portme.c", "core_portme.h", "linker.ld"):
                (source / name).write_text(name, encoding="utf-8")
                files[name] = hashlib.sha256(name.encode()).hexdigest()
            core = cache / "commit"
            core.mkdir(parents=True)
            for name in ("core_main.c", "coremark.h"):
                (core / name).write_text(name, encoding="utf-8")
            config = {"firmware": {"files": [{"path": n, "sha256": d} for n, d in files.items()]},
                      "coremark": {"repository": "https://github.com/a/b.git", "commit": "commit",
                                   "files": [{"path": n, "sha256": hashlib.sha256(n.encode()).hexdigest()}
                                             for n in ("core_main.c", "coremark.h")]}}
            sources = run_w2.firmware_sources(config, source, cache)
            self.assertEqual([p.name for p in sources["compile"]], ["start.S", "core_portme.c", "core_main.c"])
            self.assertEqual([p.name for p in sources["headers"]], ["core_portme.h", "coremark.h"])
            self.assertEqual(sources["include"], [source, cache / "commit"])
            (source / "core_portme.c").write_text("changed", encoding="utf-8")
            with self.assertRaises(SystemExit):
                run_w2.firmware_sources(config, source, cache)

    def test_the_coremark_workload_lists_unchanged_core_files(self):
        import tomllib
        config = tomllib.loads((ROOT / "workloads/w2-coremark.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["name"], "ibex_coremark")
        self.assertEqual(config["output"], "coremark")
        self.assertEqual(config["coremark"]["commit"], "d5fad6bd094899101a4e5fd53af7298160ced6ab")
        self.assertEqual(sorted(entry["path"] for entry in config["coremark"]["files"]),
                         ["core_list_join.c", "core_main.c", "core_matrix.c", "core_state.c",
                          "core_util.c", "coremark.h"])
        w2 = tomllib.loads((ROOT / "workloads/w2.toml").read_text(encoding="utf-8"))
        for key in ("source_commit", "testbench", "testbench_sha256", "rtl", "image_base", "image_origin"):
            self.assertEqual(config[key], w2[key], key)
        source = ROOT / config["firmware"]["source"]
        for entry in config["firmware"]["files"]:
            run_w2.verify_file(source / entry["path"], entry["sha256"])

    def test_the_w2_adapter_uses_the_processor_model(self):
        adapter = run_w2.w2_adapter(mode("icarus"), {"top": "top"}, [Path("/x/core.v")], Path("/x/ram.hex"), 100)
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            self.assertIn("-g2012", adapter.build("/x/iverilog", Path("/x/tb.sv"), work)[0])
            self.assertEqual(adapter.command("/x/iverilog", Path("/x/tb.sv"), work, 7)[-2:],
                             ["+n=7", "+cycles=100"])
        native = run_w2.w2_adapter(mode("kirimasim-native", tool="kirimasim", options=["--cache-dir={work}/c"]),
                                   {"top": "top"}, [], Path("/x/ram.hex"), 100)
        self.assertEqual(native.command("k", Path("/x/tb.sv"), Path("/w"), 7)[:2], ["k", "--cache-dir=/w/c"])

    def test_the_case_has_the_counts_of_the_list_or_one_count(self):
        config = {**CONFIG, "count": 10, "expected": "ibex_sort n=10", "count_slow": 4,
                  "expected_slow": "ibex_sort n=4", "unit": "rounds", "per": 10}
        self.assertEqual(run_w2.case_of(config)["count_slow"], 4)
        single = run_w2.case_of(config, 4)
        self.assertEqual((single["count"], single["expected"]), (4, "ibex_sort n=4"))
        self.assertNotIn("count_slow", single)
        with self.assertRaisesRegex(SystemExit, "no expected line for a count of 5"):
            run_w2.case_of(config, 5)

    def session(self, root, modes, executables, **changes):
        """measure_session with files of its own, and what it wrote."""
        config = {**CONFIG, **changes}
        (root / "ram.hex").write_bytes(b"x")
        (root / "w2.toml").write_text("schema = 1\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return run_w2.measure_session(config, root / "w2.toml", root / "tb.sv", [root / "core.v"],
                                          root / "ram.hex", 100, run_w2.case_of(config), modes, executables, INFO,
                                          root / "out")

    def test_measure_session_writes_results_with_a_fake_simulator(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake = root / "fake-kirimasim"
            fake.write_text(f"#!{sys.executable}\n"
                            "import sys\n"
                            "n = next(int(a[3:]) for a in sys.argv if a.startswith('+n='))\n"
                            "print('ibex_sort n=' + str(n))\n", encoding="utf-8")
            fake.chmod(0o755)
            self.assertEqual(self.session(root, [mode("kirimasim")], {"kirimasim": str(fake)}), 0)
            document = json.loads((root / "out/results.json").read_text(encoding="utf-8"))
            summary = (root / "out/summary.md").read_text(encoding="utf-8")
        self.assertEqual((document["status"], document["workload"]["name"]), ("ok", "ibex_sort"))
        record = document["results"]["kirimasim"]["ibex_sort"]
        self.assertNotIn("error", record)
        self.assertEqual((record["count"], record["units"]), (2, 1))
        self.assertIn("## Four-state simulators", summary)

    def test_measure_session_keeps_each_finished_mode(self):
        """The second mode stops the session, as a restart of the machine would."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.object(run_w2.RUN_SESSION, "measure", side_effect=[RECORD, KeyboardInterrupt]), \
                    self.assertRaises(KeyboardInterrupt):
                self.session(root, [mode("verilator"), mode("icarus")], {"verilator": "a", "icarus": "b"})
            document = json.loads((root / "out/results.json").read_text(encoding="utf-8"))
            self.assertEqual((document["status"], list(document["results"])), ("incomplete", ["verilator"]))
            self.assertTrue((root / "out/summary.md").read_text(encoding="utf-8").startswith(
                "Incomplete session: 1 of 2 modes finished; not run yet: icarus."))
            self.assertEqual(sorted(p.name for p in (root / "out").iterdir()), ["results.json", "summary.md"])

    def test_measure_session_is_ok_when_every_mode_finished(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.object(run_w2.RUN_SESSION, "measure", return_value=RECORD):
                status = self.session(root, [mode("verilator"), mode("icarus")], {"verilator": "a", "icarus": "b"})
            document = json.loads((root / "out/results.json").read_text(encoding="utf-8"))
        self.assertEqual((status, document["status"]), (0, "ok"))
        self.assertEqual(list(document["results"]), ["verilator", "icarus"])

    def test_a_coremark_session_carries_the_notice_and_the_commit(self):
        failure = {"error": "exit code 1", "stage": "large",
                   "diagnostics": "Iterations/Sec   : 5\nTotal ticks      : 9\n"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.object(run_w2.RUN_SESSION, "measure", return_value=failure):
                status = self.session(root, [mode("verilator")], {"verilator": "a"},
                                      notice="CoreMark is a trademark of EEMBC.\n", coremark={"commit": "d5fad6bd"})
            document = json.loads((root / "out/results.json").read_text(encoding="utf-8"))
            summary = (root / "out/summary.md").read_text(encoding="utf-8")
        self.assertEqual(status, 1)
        self.assertEqual(document["workload"]["coremark_commit"], "d5fad6bd")
        self.assertNotIn("Iterations/Sec", json.dumps(document))
        self.assertTrue(summary.startswith("CoreMark is a trademark of EEMBC.\n\n"))

    def test_measure_session_keeps_an_existing_result(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "out").mkdir()
            result = root / "out/results.json"
            result.write_text("original\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                self.session(root, [], {})
            self.assertEqual(result.read_text(encoding="utf-8"), "original\n")

    def test_main_rejects_invalid_counts_and_runs(self):
        cases = [
            ["--exe", "kirimasim=x", "--record", "--count", "0"],
            ["--exe", "kirimasim=x", "--record", "--count", "4294967296"],
            ["--exe", "kirimasim=x", "--record", "--cycles", "0"],
            ["--exe", "kirimasim=x", "--record", "--cycles", "4294967296"],
            ["--exe", "kirimasim=x", "--record", "--timeout", "0"],
            ["--exe", "kirimasim=x", "--measure", "--runs", "0", "--out", "x"],
            ["--exe", "kirimasim=x", "--measure"],
            ["--exe", "kirimasim=x", "--measure", "--count", "1", "--out", "x"],
            ["--exe", "kirimasim=x", "--measure", "--count", "7", "--out", "x"],
            ["--exe", "kirimasim=x", "--mode", "verilator", "--record"],
            ["--exe", "kirimasim=x", "--exe", "kirimasim=y", "--record"],
            ["--exe", "unknown=x", "--record"],
            ["--exe", "kirimasim=x", "--check", "--count", "2"],
        ]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                run_w2.main(args)


if __name__ == "__main__":
    unittest.main()
