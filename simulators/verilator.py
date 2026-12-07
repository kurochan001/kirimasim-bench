# Copyright (c) 2026 The kirimasim Authors
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""The adapter of Verilator (docs/notes/m0-proposal.md, P4).

The build and the command follow kirimasim's tools/bench.py, which is under
the same licence.

Verilator is verilator --binary --timing with its default C++ options, then
the built program. It is a two-state engine, so the four-state cases skip it.
The build is timed once, apart from the runs.
"""

from pathlib import Path

NAME = "verilator"
DISPLAY = "Verilator"
VERSION_OPTION = "--version"


def build(exe: str, design, work) -> list[list[str]]:
    return [[exe, "--binary", "--timing", "-Wno-fatal", "-Wno-lint", "-Wno-style",
             "--build-jobs", "0", "-Mdir", str(Path(work) / "obj"), "--prefix", "Vbench", str(design)]]


def command(exe: str, design, work, n: int) -> list[str]:
    return [str(Path(work) / "obj" / "Vbench"), f"+n={n}"]


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)
