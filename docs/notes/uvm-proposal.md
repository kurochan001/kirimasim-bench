# Proposal: UVM testbenches as workload W3

[日本語](uvm-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-24, at the maintainer's request to measure the simulators with UVM too. It read the plan and the runners, kirimasim's performance pages and its records of `spi_avip`, the runners and results of kirimasim-uvm-tests, and the performance page of kirima-uvm. Nothing is implemented here. A trial outside this repository is described below.

## Why now

The plan of 2026-12-07 left W3 until enough of the simulators run UVM. [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) records that they now do:

| Simulator | Tests that match | Measured |
| --- | --- | --- |
| kirimasim 0.6.2 | 2,277 of 2,826 | 2026-12-17, UVM 2020.3.2 |
| Verilator 5.054 | 2,350 of 2,818 | 2026-12-14, UVM 2020.3.2 |
| Xezim, a commit after 0.11.7 | 2,244 of 2,826 | 2026-12-17, UVM 2020.3.2 |
| Lyra, another commit than the pinned one | 2,359 of 2,826 | 2026-12-05, UVM 2020.3.1 |
| Icarus Verilog 13.0, the pinned commit | None of 2,826 | 2026-12-05, UVM 2020.3.1 |

- W1, W2 and W4 hardly use what a UVM testbench spends its time on: classes, strings, queues, and many processes that wait for each other. A ranking on them says little about UVM.
- kirimasim has kept its UVM comparison with other simulators open. On `spi_avip`, kirimasim and Xezim ended at the same time with the same counts in the scoreboard, but they had sent different data, so no ratio was given ([record](https://github.com/kurochan001/kirimasim/blob/main/docs/measurements/2026-12-14/p7-spi-reference/summary.md)). A testbench with a fixed stimulus removes that obstacle.

## The trial of 2026-12-24

An AI assistant wrote one testbench with the seven cases of U2, outside this repository, and ran it on x86-64 Linux with UVM 2020.3.1 and `UVM_NO_DPI`. The machine could not reach accellera.org, so 2020.3.2 was not tried. It was not the maintainer's machine, so no timing is given.

- The simulators were the release of kirimasim 0.7.1, Verilator 5.054 built from the pinned commit, and Xezim 0.11.7 from the pinned commit. Xezim was built with an older Rust and less optimization than the lock file asks for, which is enough to compare lines and not times.
- With counts of 1, 100 and 2,000, the six cases with a fixed stimulus printed the same line on all three, with the hash of the data and, for `uvm_bus` and `uvm_ral`, the end time. kirimasim and Verilator also agreed on five of them with counts from 10,000 to 100,000; `uvm_empty` has no work to repeat.
- `uvm_rand` succeeded in every call on all three, and each simulator drew different values.
- kirimasim printed the same line from source and from a saved design. For `uvm_bus` it did so in its native mode and its two-state mode too.

## Points to decide

### U1: where the testbenches come from

- A: our own, in `workloads/w3/`. Recommended: each takes a work count and prints one result line, as the designs of W1 do, and they are small enough to read.
- B: the tests of kirimasim-uvm-tests. Each checks one rule and ends at once, and none takes a work count.
- C: `spi_avip`, as kirimasim uses it. It is a real environment, but its stimulus comes from `randomize`, so the simulators do different work (U3). It stays good for comparing one simulator with its own earlier versions.

### U2: the cases of stage 1

| Case | What it uses | One unit of work | The result line has |
| --- | --- | --- | --- |
| `uvm_empty` | The package, `run_test` and the phases, and nothing of ours | None: it shows the cost of starting UVM | The number of UVM errors |
| `uvm_bus` | A sequence, sequencer, driver, monitor, analysis port and scoreboard, on a small register file | One bus transfer | The transfers seen, the mismatches, a hash of the data, and the end time |
| `uvm_ral` | A register model of 64 registers with an adapter, on the same bus | One register read or write | The same as `uvm_bus` |
| `uvm_config` | Lookups in the configuration database, among settings with wildcards | One lookup | A hash of the values found |
| `uvm_objects` | Creation by the factory, copy, compare, pack and unpack of an item | One item | A hash of the items |
| `uvm_reports` | Messages that the verbosity filters out, and one in ten that is printed | One message | The number of messages printed |
| `uvm_rand` | `randomize` of an item with four constraints | One call | The number of calls that succeeded |

- A: these seven. Two show a whole testbench, and the others show which part of the library a simulator is slow in. Recommended.
- B: only `uvm_empty`, `uvm_bus` and `uvm_ral`. It is less work, and a slow result gives no hint of the reason.

### U3: the stimulus

- A: a small generator written in the testbench gives the stimulus of six cases, so that every simulator sends the same data and prints the same hash. `uvm_rand` gets a table of its own. Its line has the number of calls that succeeded and met the constraints when checked again, and not the values. This is an exception to principle 3, because the simulators do not draw the same values. Recommended.
- B: `randomize` everywhere, with the same seed. The trial shows that the values differ even so.
- C: the same as A without `uvm_rand`. It leaves out a part that a constrained-random regression depends on.

### U4: the library

- A: Accellera UVM 2020.3.2, unchanged, with `UVM_NO_DPI`. It is fetched from accellera.org and checked by SHA-256, `4664ac015f23c72106dd785906aa874d70932ea63f74b85de1e32fa5339c15eb`, as the lock files of kirimasim-uvm-tests and kirimasim-uvm-template have it. Every simulator reads the same files, and no copy that comes with a simulator is used. Recommended: the series uses this version, and one library keeps the comparison about the simulators.
- B: UVM 2020.3.1 from its GitHub commit. The runners can already fetch files from a commit, but it is the older version.

The lock file gains a table for libraries. The library is not copied here. kirimasim-uvm-tests records its licence as Apache-2.0; its `LICENSE` file is read before use.

### U5: what is reported

Every build of a UVM testbench compiles the library too, so a short test is mostly preparation. One number would hide that.

- A: four numbers for each case, all from the runs that the runner makes already. Recommended.
  1. The build, once.
  2. The start: a run with a count of 1. For `uvm_empty` it is the only time.
  3. The seconds for 1,000 units of work, from the difference that W1 uses.
  4. A computed time for a regression, the build plus 1, 10 and 100 runs one after another (R8 of the [review](plan-review-2026-12-24.md)).
- B: only the difference, as in W1.

The largest memory of the build and of a run stand beside them.

### U6: the simulators

- A: kirimasim, Verilator, Xezim and Lyra. kirimasim has two modes here: from source on every run, and from a saved design, with the saving counted as its build. Icarus Verilog is a recorded skip, because the pinned version matched none of those tests. The fork iverilog-uvm, which matched 2,249 tests, comes by a proposal of its own after the first session; it falls under the clean-room rule, as Icarus does. Recommended.
- B: the same, with iverilog-uvm from the start.

### U7: the counts and the checks

- The counts follow R3 of the review: the fastest simulator needs at least 1 second for the difference, and the slowest stays under 10 minutes for a run. They are set from one `--record` run of each simulator on the maintainer's machine.
- A run counts only if the exit code is 0, the line is the expected one, and the report server counted no `UVM_ERROR` and no `UVM_FATAL`.
- An expected line is committed only after two simulators have printed it.
- All seven cases are in one build, and `+UVM_TESTNAME` chooses one. A simulator that compiles the library compiles it once in CI.
- CI runs every case with a count of 1, in a leg of its own on Ubuntu.

Recommended as written.

### U8: the stages

- Stage 1: the seven cases above.
- Stage 2: a whole environment. The candidate is the one of [kirimasim-uvm-template](https://github.com/kurochan001/kirimasim-uvm-template): APB, AXI4 and interrupt agents, a register model, a C++ reference model through DPI-C, assertions and coverage. It needs a mode with a fixed stimulus, and whether any simulator but kirimasim runs it is not confirmed.
- Stage 3: two libraries on one simulator, Accellera's and the compatible mode of [Kirima UVM](https://github.com/kurochan001/kirima-uvm), with the cases of stage 1. Its performance page plans four combinations of library and simulator, and this gives them one method. It starts when Kirima UVM has a change for speed to measure. Its table is never mixed with the one that compares simulators.

Recommended: approve stage 1 now, and decide stages 2 and 3 after its first session.

## What it changes in the plan

- W3 and M6 in the [plan](../PLAN.md) are rewritten in the same change, and marked as proposed.
- On approval, principle 3 gains the exception of U3, and the layout gains `workloads/w3/`, `workloads/w3.toml` and `tools/run_w3.py`.

## Not confirmed

- The seven cases with UVM 2020.3.2, and with the versions that R7 would pin.
- Lyra on the seven cases; it was not built for the trial. A check on the maintainer's Linux machine will show it.
- How long Verilator needs to compile the library on GitHub's runners, and how much memory. The first CI run will show it.
- The memory of `uvm_rand` on Verilator. The program starts the solver z3 as a child process, which the runner does not count today (R8).
- Whether the cost of one unit is the same at every count. Two counts on one simulator will show it.

## Decisions of 2026-12-24

The maintainer approved every recommended choice on 2026-12-24: A of U1 to U6, U7 as written, and stage 1 of U8. Stages 2 and 3 are decided after the first session of stage 1.

What the implementation settled, within those choices:

- The testbench lets one nanosecond pass after every hundredth unit in the four cases that have nothing to wait for. Without it, kirimasim 0.7.1 stops `uvm_config` at its limit of instructions in one time step, between 10,000 and 50,000 lookups.
- The counts of U7 are a first choice from single runs on another machine than the maintainer's. The first session shows whether they fit.
- `uvm_rand` on Verilator needs the program z3, which CI installs from Ubuntu's packages.
