# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of the UVM runner: the library's check, the commands of each mode,
and a session with a fake simulator.

    python3 -m unittest discover -s tests
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tarfile
import tempfile
import tomllib
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_w3", ROOT / "tools/run_w3.py")
run_w3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_w3)

INFO = {"machine": {"cpu": "c", "cores": 1, "memory_gib": 1, "os": "o", "load_average": [0]}, "runs": 1,
        "timeout_seconds": 30, "load_limit": 1000, "core": None, "tools": {}}
CONFIG = {"testbench": "workloads/w3/uvm_cases.sv", "testbench_sha256": "t", "top": "uvm_cases",
          "timescale": "1ns/1ps", "defines": ["UVM_NO_DPI"],
          "skip": [{"simulator": "icarus", "reason": "a reason"}],
          "cases": [{"name": "uvm_empty", "expected_small": "uvm_empty n=1"},
                    {"name": "uvm_a", "unit": "calls", "per": 10, "count": 5, "expected": "uvm_a n=5",
                     "count_fast": 9, "expected_fast": "uvm_a n=9", "expected_small": "uvm_a n=1"},
                    {"name": "uvm_b", "table": "randomize", "unit": "calls", "per": 10, "count": 3,
                     "expected": "uvm_b n=3", "expected_small": "uvm_b n=1"}]}
FOUND = {"version": "1", "matches_lock": True}

FAKE = f"""#!{sys.executable}
import sys
words = dict(a[1:].split('=') for a in sys.argv if a.startswith('+') and '=' in a)
if '--dump-sir=1' in sys.argv:
    print('a design')
else:
    print('UVM_INFO', words['UVM_TESTNAME'])
    print(words['UVM_TESTNAME'] + ' n=' + words['n'])
"""


def mode(name="kirimasim", tool=None, **changes):
    base = {"tool": tool or name, "display": name, "state": 4, "threads": 1, "speed": "slow", "options": []}
    return SimpleNamespace(name=name, **{**base, **changes})


def archive(members: dict) -> bytes:
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as tar:
        for name, content in members.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(content)
            tar.addfile(entry, io.BytesIO(content))
    return data.getvalue()


class LibraryTests(unittest.TestCase):
    def pin(self, data: bytes, root: Path) -> dict:
        folder = run_w3.extract(data, root / "expected")
        content, files = run_w3.digest(folder)
        return {"version": "1", "archive": "https://example.com/uvm.gz", "files": files, "content_sha256": content,
                "archive_sha256": hashlib.sha256(data).hexdigest()}

    def test_the_library_is_fetched_once_and_checked(self):
        data = archive({"uvm-1/src/uvm_pkg.sv": b"package uvm_pkg; endpackage\n", "uvm-1/README": b"x\n"})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pin = self.pin(data, root)
            self.assertEqual(pin["files"], 2)
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = data
            with mock.patch.object(run_w3.urllib.request, "urlopen", return_value=response) as opened:
                folder, found = run_w3.library_folder(pin, root / "cache", None)
                self.assertEqual((folder, found["matches_lock"]), (root / "cache/1", True))
                run_w3.library_folder(pin, root / "cache", None)
                self.assertEqual(opened.call_count, 1)
                with self.assertRaisesRegex(SystemExit, "the lock file says"):
                    run_w3.library_folder({**pin, "archive_sha256": "0" * 64}, root / "other", None)
            (folder / "README").write_text("changed\n", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "is not UVM 1"):
                run_w3.library_folder(pin, root / "cache", None)
            _, found = run_w3.library_folder(pin, root / "cache", folder, any_version=True)
            self.assertFalse(found["matches_lock"])

    def test_an_unsafe_archive_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            for members in ({"../x": b""}, {"/x/y": b""}, {"a/x": b"", "b/y": b""}):
                with self.subTest(members=members), self.assertRaises(ValueError):
                    run_w3.extract(archive(members), Path(directory))


class ModelTests(unittest.TestCase):
    def test_every_mode_of_the_lock_file_has_a_model(self):
        lock = tomllib.loads((ROOT / "simulators/lock.toml").read_text(encoding="utf-8"))
        modes = run_w3.RUN_SESSION.modes_of(lock, dict.fromkeys(lock["tools"], "x"), ["all"], "w3")
        self.assertEqual([m.name for m in modes], ["kirimasim", "kirimasim-saved", "lyra", "xezim", "verilator"])
        library, work = Path("/uvm"), Path("/w")
        for one in modes:
            with self.subTest(mode=one.name):
                steps, start = run_w3.model(one, "/x/sim", CONFIG, library, work)
                words = " ".join(map(str, [*(steps[0][0] if one.name == "kirimasim-saved" else steps[0]
                                             if steps else []), *start]))
                for part in ("UVM_NO_DPI", "/uvm/src/uvm_pkg.sv", "workloads/w3/uvm_cases.sv", "1ns/1ps"):
                    self.assertIn(part, words)
                self.assertLess(words.index("uvm_pkg.sv"), words.index("uvm_cases.sv"))
        with self.assertRaises(SystemExit):
            run_w3.model(mode("other"), "x", CONFIG, library, work)

    def test_the_saved_design_is_written_by_the_build(self):
        steps, start = run_w3.model(mode("kirimasim-saved", "kirimasim"), "k", CONFIG, Path("/uvm"), Path("/w"))
        self.assertEqual((steps[0][0][-1], steps[0][1]), ("--dump-sir=1", Path("/w/design.sir")))
        self.assertEqual(start, ["k", "--load-sir=/w/design.sir"])

    def test_the_list_is_the_one_of_the_testbench(self):
        config = tomllib.loads((ROOT / "workloads/w3.toml").read_text(encoding="utf-8"))
        text = (ROOT / config["testbench"]).read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), config["testbench_sha256"])
        for case in config["cases"]:
            self.assertIn(f"class {case['name']} extends", text)
            for key in ("expected_small", "expected", "expected_fast"):
                if key in case:
                    self.assertTrue(case[key].endswith(" errors=0"), case[key])


class RunTests(unittest.TestCase):
    def fake(self, root: Path) -> dict:
        program = root / "sim"
        program.write_text(FAKE, encoding="utf-8")
        program.chmod(0o755)
        return {"kirimasim": str(program), "icarus": str(program)}

    def check(self, config, check=True, modes=None):
        with tempfile.TemporaryDirectory() as directory:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = run_w3.check_or_record(config, run_w3.cases_of(config, set()), modes or [mode()],
                                                self.fake(Path(directory)), Path("/uvm"), 30, check)
        return status, out.getvalue(), err.getvalue()

    def test_check_compares_the_lines_for_one(self):
        status, out, err = self.check(CONFIG)
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(out.splitlines()[1], "uvm_a: kirimasim: uvm_a n=1")
        wrong = {**CONFIG, "cases": [{"name": "uvm_a", "expected_small": "uvm_a n=2"}]}
        status, _, err = self.check(wrong)
        self.assertEqual(status, 1)
        self.assertIn("expected 'uvm_a n=2'", err)

    def test_record_prints_the_count_of_the_mode(self):
        self.assertIn("uvm_a n=5\n", self.check(CONFIG, check=False)[1])
        self.assertIn("uvm_a n=9\n", self.check(CONFIG, check=False, modes=[mode(speed="fast")])[1])

    def test_a_skip_of_the_list_holds_for_every_case(self):
        with mock.patch.object(run_w3, "model", return_value=(None, ["x"])):
            status, out, _ = self.check(CONFIG, modes=[mode("icarus")])
        self.assertEqual((status, out.count("skipped (a reason)")), (0, 3))

    def test_a_session_builds_once_and_has_a_table_for_randomize(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "w3.toml").write_text("schema = 1\n", encoding="utf-8")
            modes = [mode(), mode("kirimasim-saved", "kirimasim")]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                status = run_w3.measure_session(CONFIG, root / "w3.toml", run_w3.cases_of(CONFIG, set()), modes,
                                                self.fake(root), Path("/uvm"), FOUND, INFO, root / "out")
            document = json.loads((root / "out/results.json").read_text(encoding="utf-8"))
            summary = (root / "out/summary.md").read_text(encoding="utf-8")
        self.assertEqual((status, document["status"]), (0, "ok"))
        self.assertEqual(document["counts"], {"uvm_empty": None, "uvm_a": 5, "uvm_b": 3})
        saved = document["results"]["kirimasim-saved"]
        self.assertEqual(saved["uvm_a"]["build_seconds"], saved["uvm_b"]["build_seconds"])
        self.assertIsNone(document["results"]["kirimasim"]["uvm_a"]["build_seconds"])
        self.assertEqual([line for line in summary.splitlines() if line.startswith("## ")],
                         ["## Four-state simulators", "## Four-state simulators: randomize", "## The session"])
        self.assertIn("| uvm_a | 10 calls | 5 | too short | too short |", summary)
        self.assertNotIn("| uvm_empty | 1", summary.split("Seconds of a run")[0])


if __name__ == "__main__":
    unittest.main()
