# Copyright (c) 2026 The kirimasim Authors
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""The adapter of kirimasim (docs/notes/m0-proposal.md, P4).

The build and the command follow kirimasim's tools/bench.py, which is under
the same licence.

kirimasim runs a design itself, so it has no build step, and each run reads
the design and starts the front end. The runner takes that time out with the
difference from a run with +n=1. The options of a mode, such as those of the
native mode, go before the design.
"""

NAME = "kirimasim"
DISPLAY = "kirimasim"
VERSION_OPTION = "--version"


def build(exe: str, design, work, options=()):
    """No build step: kirimasim reads the design on every run."""
    return None


def command(exe: str, design, work, n: int, options=()) -> list[str]:
    return [exe, *options, str(design), f"+n={n}"]


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)
