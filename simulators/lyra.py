# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""The adapter of Lyra (docs/notes/m2-proposal.md, M2a).

The build and the command follow kirimasim's tools/bench.py, which is under
the same licence.

Lyra builds a design into a native program and then runs it. It runs only on
x86-64 Linux, and it has no --version, so the runner records the commit of
the lock file. The options of a mode, such as -O3, go to the build.
"""

from pathlib import Path

NAME = "lyra"
DISPLAY = "Lyra"
VERSION_OPTION = None


def build(exe: str, design, work, options=()) -> list[list[str]]:
    program = Path(work) / "program"
    return [[exe, "build", *options, "--top", Path(design).stem, "--cache-dir", str(Path(work) / "cache"),
             "-o", str(program), str(design)]]


def command(exe: str, design, work, n: int, options=()) -> list[str]:
    return [str(Path(work) / "program"), f"+n={n}"]


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)
