# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Tests of tools/w4_list.py: the YAML reader, the combining of descriptors,
and the lists it writes.

    python3 -m unittest discover -s tests
"""

import contextlib
import hashlib
import importlib.util
import io
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("w4_list", ROOT / "tools/w4_list.py")
w4_list = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w4_list)

DESCRIPTOR = """\
# A descriptor in the style of RTLMeter's.
origin:
  - repository: https://github.com/example/core.git
    revision: 0123456789abcdef0123456789abcdef01234567
    licenses:
      - LICENSE-core

compile:
  verilogSourceFiles:
    - src/defs.h
    - src/core.v  # the core
  verilogIncludeFiles:
    - src/inc/a.vh
  verilogDefines:
    WIDTH: 32
  verilatorArgs: [ --autoflush,
    -Wno-WIDTH ]
  topModule: tb
  mainClock: tb.clk

execute:
  common:
    postHook: tests/post.bash
    args: [ +common ]
  tests:
    hello:
      files:
        - tests/hello/program.hex
      expectedCycles: 100
    sort:
      files:
        - tests/sort/program.hex
      args:
        - +iterations=50
      expectedCycles: 9000

configurations:
  small:
    compile:
      verilogIncludeFiles:
        - src/small/b.vh
      verilogDefines:
        SMALL: 1
    execute:
      tests:
        sort:
          args: [ +iterations=20 ]
          expectedCycles: 4000
        extra:
          files: [ tests/extra/program.hex ]
          expectedCycles: 7
"""

SETTINGS = """\
schema = 1
kind = "rtlmeter"
name = "core"
design = "Core"
configuration = "small"
repository = "https://github.com/verilator/rtlmeter.git"
commit = "{commit}"
licence = "Apache-2.0"
pass_lines = ["TEST PASSED"]
notice = "A notice."

[[defines]]
name = "VERILATOR"
reason = "A reason."

[[options]]
simulator = "kirimasim"
arguments = ["--timescale=1ns/1ps"]
reason = "Another reason."

[[skip]]
simulator = "icarus"
reason = "A third reason."

[[tests]]
name = "hello"

[[tests]]
name = "sort"
cycles_small = 321
count_slow = 5
cycles_slow = 400
"""

COMMIT = "fedcba9876543210fedcba9876543210fedcba98"
FILES = ["LICENSE-core", "src/defs.h", "src/core.v", "src/inc/a.vh", "src/small/b.vh", "tests/post.bash",
         "tests/hello/program.hex", "tests/sort/program.hex", "tests/extra/program.hex"]


def checkout(directory: Path) -> Path:
    design = directory / "designs" / "Core"
    for name in FILES:
        (design / name).parent.mkdir(parents=True, exist_ok=True)
        (design / name).write_text(name + "\n", encoding="utf-8")
    (design / "descriptor.yaml").write_text(DESCRIPTOR, encoding="utf-8")
    return directory


class YamlTests(unittest.TestCase):
    def test_the_descriptor_subset_is_read(self):
        data = w4_list.parse_yaml(DESCRIPTOR)
        self.assertEqual(data["origin"][0]["revision"], "0123456789abcdef0123456789abcdef01234567")
        self.assertEqual(data["origin"][0]["licenses"], ["LICENSE-core"])
        self.assertEqual(data["compile"]["verilogSourceFiles"], ["src/defs.h", "src/core.v"])
        self.assertEqual(data["compile"]["verilatorArgs"], ["--autoflush", "-Wno-WIDTH"])
        self.assertEqual(data["compile"]["verilogDefines"], {"WIDTH": 32})
        self.assertEqual(data["execute"]["tests"]["sort"]["args"], ["+iterations=50"])
        self.assertEqual(data["configurations"]["small"]["execute"]["tests"]["extra"]["files"],
                         ["tests/extra/program.hex"])

    def test_a_sequence_may_sit_at_its_key_s_indentation(self):
        self.assertEqual(w4_list.parse_yaml("a:\n- x\n- y\nb: 'q # r'\nc: \"s\"\n"),
                         {"a": ["x", "y"], "b": "q # r", "c": "s"})

    def test_a_key_may_have_blanks_before_its_colon(self):
        self.assertEqual(w4_list.parse_yaml("cppDefines:\n  LIMIT : 5\n"), {"cppDefines": {"LIMIT": 5}})

    def test_keys_may_start_with_a_digit(self):
        self.assertEqual(w4_list.parse_yaml("configurations:\n  1x1:\n    k: v\n"),
                         {"configurations": {"1x1": {"k": "v"}}})

    def test_yaml_beyond_the_subset_is_refused(self):
        for text in ("a: &x 1\n", "a: |\n  text\n", "a: [1, 2\n", "a: 1\na: 2\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                w4_list.parse_yaml(text)


class CombineTests(unittest.TestCase):
    def test_descriptors_combine_in_rtlmeter_s_order(self):
        compile, tests = w4_list.case_descriptors(w4_list.parse_yaml(DESCRIPTOR), "small")
        self.assertEqual(compile["verilogIncludeFiles"], ["src/inc/a.vh", "src/small/b.vh"])
        self.assertEqual(compile["verilogDefines"], {"WIDTH": 32, "SMALL": 1})
        self.assertEqual(list(tests), ["hello", "sort", "extra"])
        self.assertEqual(tests["sort"]["args"], ["+common", "+iterations=50", "+iterations=20"])
        self.assertEqual(tests["sort"]["expectedCycles"], 4000)
        self.assertEqual(tests["hello"]["postHook"], "tests/post.bash")

    def test_an_unknown_configuration_is_refused(self):
        with self.assertRaises(SystemExit):
            w4_list.case_descriptors(w4_list.parse_yaml(DESCRIPTOR), "large")
        compile, _ = w4_list.case_descriptors({"compile": {"topModule": "t"}, "execute": {}}, "default")
        self.assertEqual(compile, {"topModule": "t"})


class WriteTests(unittest.TestCase):
    def write(self, directory: Path) -> tuple[str, dict]:
        target = directory / "core.toml"
        target.write_text(SETTINGS.format(commit=COMMIT), encoding="utf-8")
        with mock.patch.object(w4_list, "checkout_commit", return_value=COMMIT), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(w4_list.main(["--rtlmeter", str(checkout(directory / "rtlmeter")), str(target)]), 0)
        text = target.read_text(encoding="utf-8")
        return text, tomllib.loads(text)

    def test_the_list_keeps_the_settings_and_takes_the_rest_from_the_descriptor(self):
        with tempfile.TemporaryDirectory() as directory:
            text, data = self.write(Path(directory))
        self.assertEqual(data["notice"], "A notice.")
        self.assertEqual(data["defines"], [{"name": "VERILATOR", "reason": "A reason."}])
        self.assertEqual(data["options"][0]["arguments"], ["--timescale=1ns/1ps"])
        self.assertEqual(data["skip"][0]["simulator"], "icarus")
        self.assertEqual(data["top"], "tb")
        self.assertEqual(data["main_clock"], "tb.clk")
        self.assertEqual(data["verilog_defines"], ["WIDTH=32", "SMALL=1"])
        self.assertEqual([t["name"] for t in data["tests"]], ["hello", "sort"])
        sort = data["tests"][1]
        self.assertEqual((sort["count"], sort["arguments"], sort["expected_cycles"], sort["cycles_small"]),
                         (20, ["+common"], 4000, 321))
        self.assertEqual((sort["count_slow"], sort["cycles_slow"]), (5, 400))
        self.assertNotIn("count", data["tests"][0])
        self.assertEqual(data["sources"][1], {"path": "src/core.v",
                                              "sha256": hashlib.sha256(b"src/core.v\n").hexdigest()})
        self.assertEqual([e["path"] for e in data["includes"]], ["src/inc/a.vh", "src/small/b.vh"])
        self.assertEqual(data["licence_files"][0]["path"], "LICENSE-core")
        self.assertEqual(data["descriptor_sha256"], hashlib.sha256(DESCRIPTOR.encode()).hexdigest())

    def test_writing_again_changes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            first, _ = self.write(Path(directory))
            with mock.patch.object(w4_list, "checkout_commit", return_value=COMMIT), \
                    contextlib.redirect_stdout(io.StringIO()):
                w4_list.main(["--rtlmeter", str(Path(directory) / "rtlmeter"), str(Path(directory) / "core.toml")])
            self.assertEqual((Path(directory) / "core.toml").read_text(encoding="utf-8"), first)

    def test_a_checkout_at_another_commit_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "core.toml"
            target.write_text(SETTINGS.format(commit=COMMIT), encoding="utf-8")
            with mock.patch.object(w4_list, "checkout_commit", return_value="0" * 40), \
                    self.assertRaises(SystemExit):
                w4_list.main(["--rtlmeter", str(checkout(Path(directory))), str(target)])

    def test_the_cpp_files_of_a_design_are_listed(self):
        """Stage 3 (docs/notes/rtlmeter-stage3-proposal.md, S4): the C++ files, with their SHA-256."""
        with tempfile.TemporaryDirectory() as directory:
            root = checkout(Path(directory))
            for name in ("src/model.cpp", "src/model.h"):
                (root / "designs/Core" / name).write_text(name + "\n", encoding="utf-8")
            descriptor = root / "designs/Core/descriptor.yaml"
            descriptor.write_text(DESCRIPTOR.replace("  topModule: tb\n", "  topModule: tb\n"
                                                     "  cppSourceFiles: [ src/model.cpp ]\n"
                                                     "  cppIncludeFiles: [ src/model.h ]\n"
                                                     "  cppDefines:\n    FAST: 1\n    QUIET:\n"), encoding="utf-8")
            settings = tomllib.loads(SETTINGS.format(commit=COMMIT))
            data = w4_list.describe(settings, root)
            listed = tomllib.loads(w4_list.render(settings, data))
        self.assertEqual(listed["cpp_sources"], [{"path": "src/model.cpp",
                                                  "sha256": hashlib.sha256(b"src/model.cpp\n").hexdigest()}])
        self.assertEqual([e["path"] for e in listed["cpp_includes"]], ["src/model.h"])
        self.assertEqual(listed["cpp_defines"], ["FAST=1", "QUIET"])

    def test_a_design_without_cpp_files_has_no_cpp_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            _, data = self.write(Path(directory))
        self.assertFalse({"cpp_sources", "cpp_includes", "cpp_defines"} & set(data))


class ListsTests(unittest.TestCase):
    def test_each_list_is_as_the_tool_writes_it(self):
        """The lists under workloads/w4/ render back to themselves from their own content."""
        for path in sorted((ROOT / "workloads/w4").glob("*.toml")):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                listed = tomllib.loads(text)
                data = {key: listed[key] for key in ("descriptor_sha256", "post_hook", "top", "main_clock",
                                                     "verilog_defines", "verilator_arguments", "origin",
                                                     "licence_files", "tests", "sources")}
                for key in ("includes", "cpp_includes", "cpp_sources", "cpp_defines"):
                    data[key] = listed.get(key, [])
                self.assertEqual(w4_list.render(listed, data), text)


if __name__ == "__main__":
    unittest.main()
