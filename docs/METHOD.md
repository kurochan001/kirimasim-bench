# The method

[日本語](METHOD.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

How a session measures, and what its tables show. The reasons are in the principles of the [plan](PLAN.md) and in the [review of 2026-12-24](notes/plan-review-2026-12-24.md); the commands are in the [user manual](USER_MANUAL.md). `tools/run_session.py` holds the code that every runner shares.

![The method. A warm-up run with +n=1 starts the program. Then --runs times, a run with +n=1 and a run with +n=N. The medians of each are taken, and the simulation time is the difference. The order of the tools rotates from one design to the next.](diagrams/method.svg)

## Modes

A mode is one way to run a simulator: its options, the number of values of a bit, and the number of threads. The modes are in `simulators/lock.toml`, and each is a column of the tables. The mode with a tool's own name runs the tool's defaults. A tool has at most one more set of options for speed, taken from its own documents and the same for every design.

Four-state modes, two-state modes, and two-state modes with several threads have tables of their own.

## Before the runs

1. The version line of each program is compared with `version_pattern` of the lock file. A session stops if they differ. `--any-version` goes on, and the results say so. Lyra prints no version, so the results say that its version is not confirmed.
2. The SHA-256 of each program is recorded, with the CPU, the cores, the memory, the OS, the C++ compilers and the options.
3. On Linux, the one-thread runs are fixed to one core with `taskset`. The runner takes the core with the highest frequency that is not core 0, or the one that `--core` names. macOS has no such command, so the session records how many cores of each kind there are.

## One design on one mode

1. The build runs once and is timed apart. kirimasim's native modes compile in a first run with a count of 1, and that run is their build.
2. The runner waits, for at most 10 minutes, until the one-minute load is no more than half of the logical CPUs.
3. The program runs once with a count of 1, as a warm-up that is not used.
4. The program runs with a count of 1 and then with the full count, five times by default.
5. Every run must end with exit code 0 and print the expected line. W4 also compares the number of clock cycles. The first run that fails ends the case.

The time of the work is the median of the runs with the count, less the median of the runs with 1. Starting the program and reading the design drop out.

The order of the modes changes from one design to the next. W2 has one design and keeps the order of the lock file.

## The counts

A case may have two counts, each with its own expected line. The larger one is for the simulators that compile the design into a program, which are the modes with `speed = "fast"`; the smaller one is for the others. The first table therefore shows the seconds for a fixed amount of work: a million steps in W1, a thousand rounds or ten iterations in W2, a thousand units in W3, and a thousand clock cycles in W4.

A count is chosen so that the difference is longer than one second on the fastest simulator that uses it, and a run is shorter than ten minutes on the slowest one. XiangShan in W4 is the exception, because its run with a count of 1 already takes longer on some simulators.

## The tables

| Table | What it shows |
| --- | --- |
| Seconds for the work | The difference of the medians, on the scale of the fixed amount of work, and in brackets the fastest and the slowest run |
| Seconds of a run with a count of 1 | The start: the program, the design and the first unit of work |
| Seconds of the build | One build |
| Computed seconds | A build and then 1, 10 and 100 runs, one after another. Each run has the smaller count of the case, for every mode |
| Largest memory of a run | The median of the runs with the count |
| Largest memory of the build | One build |

- `too short` stands for a difference under one second. Such a cell has no time, and it gives no ratio.
- `*` marks a cell whose slowest and fastest runs differ by more than 10% of the median run.
- `fails (stage)` and `skipped` stand for a case with no time. `results.json` has the reason.

## Memory

On Linux, the runner reads `/proc` every 10 milliseconds. It keeps the peak of the main process, or the largest sum of the main process and the processes below it, whichever is larger. This counts the C++ compiler that a build starts, and the solver z3 that Verilator's programs start. A short peak between two readings can be missed.

On macOS, the value is the largest single process, not a sum. So the memory columns of the two systems do not compare.

## The status of a session

| Status | Meaning |
| --- | --- |
| `ok` | Every part ran, and the machine was quiet |
| `incomplete` | The session stopped before its last part, and keeps the parts that finished |
| `exploratory` | The load passed the limit before or after a timed run. No figure or comparison uses the session |
| `withdrawn` | The maintainer found it wrong; `reason` says why |

## Comparing two sessions

Seconds from two sessions do not compare, even on one machine. On 2026-12-23 kirimasim measured the same Icarus and Verilator files as on 2026-12-12, and they took 7.4% and 7.0% longer. So Icarus Verilog and Verilator stay at one commit and run in every session as controls. A trend over releases shows the ratio to a control of the same session.

## What the method does not show

- Several runs at the same time, as a regression makes them.
- The cost of waveform files, coverage or assertions.
- Why a simulator is fast or slow.
