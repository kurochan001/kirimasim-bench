# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of tools/check_lists.py: each check fails on a list that breaks it.

    python3 -m unittest discover -s tests
"""

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_lists", ROOT / "tools/check_lists.py")
check_lists = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_lists)

COMMIT = "0123456789abcdef0123456789abcdef01234567"
SHA = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

LOCK = """schema = 1

[tools.kirimasim]
kind = "kirimasim"
repository = "https://github.com/example/kirimasim.git"
tag = "v1"
commit = "{commit}"
version_pattern = 'kirimasim 1'

[tools.verilator]
kind = "verilator"
repository = "https://github.com/example/verilator.git"
tag = "v1"
commit = "{commit}"
version_pattern = 'Verilator 1'
"""

WORKLOADS = """schema = 1

[sources.kirimasim]
repository = "https://github.com/example/kirimasim.git"
commit = "{commit}"

[[cases]]
name = "a"
source = "kirimasim"
path = "bench/a.sv"
sha256 = "{sha}"
count = 10
class = "common"
expected = "a n=10 r=1"
expected_small = "a n=1 r=0"
skip = [{{ simulator = "verilator", reason = "two-state engine" }}]
"""

W4 = """schema = 1
kind = "rtlmeter"
name = "core"
design = "Core"
configuration = "default"
repository = "https://github.com/example/rtlmeter.git"
commit = "{commit}"
licence = "Apache-2.0"
pass_lines = ["TEST PASSED"]
descriptor_sha256 = "{sha}"
post_hook = {{ path = "tests/post.bash", sha256 = "{sha}" }}
top = "tb"
main_clock = "tb.clk"
verilog_defines = []
verilator_arguments = []

[[options]]
simulator = "kirimasim"
arguments = ["--timescale=1ns/1ps"]
reason = "a reason"

[[skip]]
simulator = "verilator"
reason = "a reason"

[[origin]]
repository = "https://github.com/example/core.git"
commit = "{commit}"
licences = ["LICENSE"]

[[licence_files]]
path = "LICENSE"
sha256 = "{sha}"

[[tests]]
name = "sort"
count = 5
expected_cycles = 100
cycles_small = 10
files = [{{ path = "tests/sort/p.hex", sha256 = "{sha}" }}]

[[sources]]
path = "src/core.v"
sha256 = "{sha}"
"""


class CheckListsTests(unittest.TestCase):
    def tree(self, directory, change=None):
        """Write a valid pair of lists, then apply change(name, text) to each file."""
        files = {"simulators/lock.toml": LOCK.format(commit=COMMIT),
                 "workloads/w1.toml": WORKLOADS.format(commit=COMMIT, sha=SHA)}
        for name, text in files.items():
            text = change(name, text) if change else text
            if text is not None:
                path = directory / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
        return check_lists.check(directory, fetch_files=False)

    def assert_problem(self, change, expected):
        with tempfile.TemporaryDirectory() as directory:
            problems = self.tree(Path(directory), change)[0]
        self.assertTrue(any(expected in message for _, message in problems), (expected, problems))

    def test_a_valid_pair_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(self.tree(Path(directory)), ([], 2, 1, 0, (0, 0)))

    def test_1_both_files_exist(self):
        self.assert_problem(lambda n, t: None if n.endswith("lock.toml") else t, "the file does not exist")

    def test_2_the_fields_of_the_lock_file(self):
        self.assert_problem(lambda n, t: t.replace("version_pattern = 'kirimasim 1'\n", "")
                            if n.endswith("lock.toml") else t, "tools.kirimasim.version_pattern is missing")
        self.assert_problem(lambda n, t: t.replace("commit = \"" + COMMIT + "\"", "commit = \"abc\"", 1)
                            if n.endswith("lock.toml") else t, "tools.kirimasim.commit is not 40 lowercase hex digits")
        self.assert_problem(lambda n, t: t.replace("https://github.com/example/verilator.git", "https://example.com/v")
                            if n.endswith("lock.toml") else t, "tools.verilator.repository is not a GitHub")
        self.assert_problem(lambda n, t: t.replace("tag = \"v1\"", "")
                            if n.endswith("lock.toml") else t, "tools.kirimasim has neither a tag nor a ref")

    def test_2b_a_cargo_lock_is_checked_by_sha256(self):
        content = b"# Cargo.lock\n"
        digest = hashlib.sha256(content).hexdigest()
        entry = f'cargo_lock = "tool.Cargo.lock"\ncargo_lock_sha256 = "{digest}"\n'

        def change(name, text):
            return text + entry if name.endswith("lock.toml") else text

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "simulators").mkdir()
            (root / "simulators/tool.Cargo.lock").write_bytes(content)
            self.assertEqual(self.tree(root, change)[0], [])
            (root / "simulators/tool.Cargo.lock").write_bytes(content + b"changed\n")
            problems = self.tree(root, change)[0]
        self.assertTrue(any("cargo_lock_sha256 does not match" in m for _, m in problems), problems)
        self.assert_problem(change, "tools.verilator.cargo_lock names tool.Cargo.lock, which does not exist")
        self.assert_problem(lambda n, t: t + 'cargo_lock = "../x.lock"\n' if n.endswith("lock.toml") else t,
                            "tools.verilator.cargo_lock is not a file name")

    def test_3_the_fields_of_the_workloads(self):
        self.assert_problem(lambda n, t: t.replace('name = "a"', 'name = "b"')
                            if n.endswith("w1.toml") else t, 'cases[1] (b).expected does not start with "b "')
        self.assert_problem(lambda n, t: t.replace('source = "kirimasim"', 'source = "suite"')
                            if n.endswith("w1.toml") else t, 'source "suite" is not in sources')
        self.assert_problem(lambda n, t: t.replace("count = 10", "count = 0")
                            if n.endswith("w1.toml") else t, "count is not a positive integer")
        self.assert_problem(lambda n, t: t.replace(SHA, "abc")
                            if n.endswith("w1.toml") else t, "sha256 is not 64 lowercase hex digits")
        self.assert_problem(lambda n, t: t.replace('class = "common"', 'class = "wide"')
                            if n.endswith("w1.toml") else t, "class is 'wide'")
        self.assert_problem(lambda n, t: t.replace('path = "bench/a.sv"', 'path = "../a.sv"')
                            if n.endswith("w1.toml") else t, "path is not a path inside the source")
        self.assert_problem(lambda n, t: t.replace('simulator = "verilator"', 'simulator = "lyra"')
                            if n.endswith("w1.toml") else t, "skip names lyra")

    def test_4_a_duplicate_case_name_fails(self):
        self.assert_problem(lambda n, t: t + t[t.index("[[cases]]"):] if n.endswith("w1.toml") else t,
                            "name is used twice")

    def w4_problems(self, *texts):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "workloads/w4").mkdir(parents=True)
            for index, text in enumerate(texts):
                (root / f"workloads/w4/list{index}.toml").write_text(text, encoding="utf-8")
            return self.tree(root)

    def test_6_a_valid_w4_list_passes(self):
        result = self.w4_problems(W4.format(commit=COMMIT, sha=SHA))
        self.assertEqual((result[0], result[4]), ([], (1, 1)))

    def test_7_the_fields_of_a_w4_list(self):
        valid = W4.format(commit=COMMIT, sha=SHA)
        for old, new, expected in (
                ('kind = "rtlmeter"', 'kind = "processor"', "kind is 'processor'"),
                ('name = "core"', 'name = "Core-1"', "name is not lowercase"),
                ('simulator = "kirimasim"', 'simulator = "lyra"', "options[1] names lyra"),
                ('simulator = "verilator"', 'simulator = "lyra"', "skip[1] names lyra"),
                ('reason = "a reason"\n\n[[skip]]', '\n[[skip]]', "options[1] needs a simulator and a reason"),
                ("count = 5", "count = 0", "tests[1] (sort).count is not a positive integer"),
                ("cycles_small = 10", "cycles_small = -1", "cycles_small is not a count of cycles"),
                ("expected_cycles = 100", "expected_cycles = 0", "expected_cycles is not a positive integer"),
                ('path = "src/core.v"', 'path = "../core.v"', "sources[1].path is not a path inside the design"),
                ('pass_lines = ["TEST PASSED"]', "pass_lines = []", "pass_lines is not a list of lines"),
                (f'descriptor_sha256 = "{SHA}"', 'descriptor_sha256 = "abc"', "descriptor_sha256 is not 64")):
            with self.subTest(expected=expected):
                problems = self.w4_problems(valid.replace(old, new, 1))[0]
                self.assertTrue(any(expected in message for _, message in problems), (expected, problems))
        problems = self.w4_problems(valid[:valid.index("[[tests]]")] + valid[valid.index("[[sources]]"):])[0]
        self.assertTrue(any("tests is missing or empty" in m for _, m in problems), problems)

    def test_7b_the_cpp_files_of_a_w4_list(self):
        """Stage 3 (docs/notes/rtlmeter-stage3-proposal.md, S4): C++ files are checked as the others are."""
        valid = W4.format(commit=COMMIT, sha=SHA)
        cpp = (f'\n[[cpp_includes]]\npath = "src/model.h"\nsha256 = "{SHA}"\n'
               f'\n[[cpp_sources]]\npath = "src/model.cpp"\nsha256 = "{SHA}"\n')
        with_cpp = valid.replace("verilator_arguments = []\n", 'verilator_arguments = []\ncpp_defines = ["FAST=1"]\n') + cpp
        self.assertEqual(self.w4_problems(with_cpp)[0], [])
        head, tail = with_cpp.split("[[cpp_sources]]")
        for changed, expected in (
                (head + "[[cpp_sources]]" + tail.replace("src/model.cpp", "/src/model.cpp"),
                 "cpp_sources[1].path is not a path inside"),
                (head + "[[cpp_sources]]" + tail.replace(SHA, "x"), "cpp_sources[1].sha256 is not 64"),
                (with_cpp.replace('cpp_defines = ["FAST=1"]', "cpp_defines = [1]"), "cpp_defines is not a list of defines"),
                (head.rstrip("\n") + "\n", "cpp_includes is given without cpp_sources")):
            with self.subTest(expected=expected):
                problems = self.w4_problems(changed)[0]
                self.assertTrue(any(expected in message for _, message in problems), (expected, problems))

    def test_8_two_w4_lists_cannot_share_a_name(self):
        valid = W4.format(commit=COMMIT, sha=SHA)
        problems = self.w4_problems(valid, valid)[0]
        self.assertTrue(any("the name core is used by another list" in m for _, m in problems), problems)

    def test_5_urls_and_digests(self):
        self.assertEqual(check_lists.raw_url("https://github.com/a/b.git", COMMIT, "bench/x.sv"),
                         f"https://raw.githubusercontent.com/a/b/{COMMIT}/bench/x.sv")
        case = {"name": "a", "sha256": hashlib.sha256(b"x").hexdigest()}
        self.assertIsNone(check_lists.digest_problem(case, b"x"))
        self.assertIn("and the list says", check_lists.digest_problem(case, b"y"))


if __name__ == "__main__":
    unittest.main()
