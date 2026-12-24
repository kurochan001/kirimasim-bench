# Copyright (c) 2026 The kirimasim Authors
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""The adapter of Icarus Verilog (docs/notes/m0-proposal.md, P4).

The build and the command follow kirimasim's tools/bench.py, which is under
the same licence.

Icarus is iverilog -g2012, then vvp; vvp is taken from the directory of the
iverilog executable. The build is timed once, apart from the runs.
"""

from pathlib import Path

NAME = "icarus"
DISPLAY = "Icarus Verilog"
VERSION_OPTION = "-V"


def build(exe: str, design, work, options=()) -> list[list[str]]:
    return [[exe, "-g2012", *options, "-o", str(Path(work) / "bench.vvp"), str(design)]]


def command(exe: str, design, work, n: int, options=()) -> list[str]:
    return [str(Path(exe).with_name("vvp")), "-n", str(Path(work) / "bench.vvp"), f"+n={n}"]


def programs(exe: str) -> list[Path]:
    """The files whose SHA-256 a session records."""
    return [Path(exe), Path(exe).with_name("vvp")]


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)
