# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""The adapter of Xezim (docs/notes/xezim-proposal.md, M2c).

Xezim reads, elaborates and simulates a design in one command, so it has no
build step, and each run reads the design again; the runner takes that time
out with the difference from a run with +n=1 (P4). Its design cache is turned
off, so that nothing is kept between runs or outside the session. Its default
limit of 100 ms of simulated time is raised, because the testbenches end
themselves with $finish (P5).
"""

from pathlib import Path

NAME = "xezim"
DISPLAY = "Xezim"
VERSION_OPTION = "-V"
OPTIONS = ["--no-cache", "--max-time", "1000s"]


def build(exe: str, design, work, options=()):
    """No build step: Xezim reads the design on every run."""
    return None


def command(exe: str, design, work, n: int, options=()) -> list[str]:
    return [exe, *OPTIONS, *options, "-s", Path(design).stem, str(design), f"+n={n}"]


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)
