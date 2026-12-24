# Review of the plan, 2026-12-24

[日本語](plan-review-2026-12-24.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-24 at the maintainer's request to review the whole plan, add what is missing, correct what is wrong, and measure with UVM too. It read the plan, the runners, the lists, the notes and CI at `972fc39`, the branch `handoff/m2a-wsl2`, and the performance pages of kirimasim, kirimasim-uvm-tests and kirima-uvm. UVM has a [proposal of its own](uvm-proposal.md). Nothing of R1 to R9 is implemented.

## In short

- The direction holds: open-source simulators only, the same work, one method, results from the maintainer's machines.
- The largest gap is that no session has been measured, 17 days after the plan. Three workloads and five simulators are ready, and new designs were added faster than results.
- Several rules of the plan are not yet in the runners (R1, R2), and some counts cannot give a usable time (R3). It is better to settle these before the first session than after it.

## Corrected in the same change

- The plan said that nothing had been built or run. W1, W2 and W4 have been since 2026-12-07.
- W3 waited until enough simulators run UVM. They do now, so it is proposed instead of "later".
- The milestones had no state and no condition for being done, and the figure showed M2 waiting for Ibex's licence. The plan has a table now, and the figure is redrawn with M5 and M6.
- CONTRIBUTING said that there was no code. The README's status said "Planning". `results/README.md` said that the first W2 session was running; it was lost on 2026-12-08.
- The manual gave a limit of 10,800 seconds as its example for W4, for XiangShan. XuanTie-E902 took kirimasim 22,876 seconds in the trial of 2026-12-13.
- Lyra's mode was only a reference to another page. It is four-state for these designs, as kirimasim's record of 2026-12-01 found.

## Points to decide

### R1: the modes of a simulator, and its table

The plan lists three modes of kirimasim and two of Verilator. The adapters run one each: kirimasim's four-state VM, and Verilator with one thread. So no table compares kirimasim's native code with anything, and no two-state table has kirimasim. Principle 4 asks for one table per kind of engine. W4's summary does that; those of W1 and W2 put every simulator in one table.

- A: a simulator may have several named modes, each with its options and its state (`kirimasim`, `kirimasim-native`, `kirimasim-native-2state`, `verilator`, `verilator-threads`, `lyra`, `lyra-o3`). Every summary has a four-state and a two-state table, and Lyra goes in the four-state one. Recommended.
- B: only split the tables of W1 and W2, and leave the modes for later.

### R2: what a session checks and records

The lock file has a `version_pattern` for each tool, but no runner compares it with the program it is given, so a session could name one version and measure another. Principle 6 asks for the compiler and the options. The runners record neither the C++ compiler, which matters for Verilator, Lyra and kirimasim's native mode, nor the command of a run.

- A: `--measure` stops when a version does not match the lock, and `results.json` gains the C++ compiler, the SHA-256 of each executable, and the command of each run without private paths. Recommended.
- B: record them, and only warn.

### R3: a shortest time and a time budget

One count for all simulators is too small for the fast ones and too large for the slow ones.

- Too small: in kirimasim's measurement of 2026-12-12, with the counts of W1, the difference for Verilator was under 0.05 seconds in 15 of 22 designs, and negative in `nba_burst`.
- Too large: in the trial of W4 on 2026-12-13, one run of each case took kirimasim 14:56:34 in all and Icarus 9:27:14, on a loaded machine. Five runs would take about 75 and 47 hours.

The choices:

- A: a case may have two counts, each with its own expected line: one for compiled simulators and a smaller one for the others. The table shows the seconds for a fixed amount of work, such as 1,000 cycles, with the count beside it. A difference under 1 second is shown as "too short" and gives no ratio, and a count is chosen so that a run stays under 10 minutes. Principle 3 then says "the same work for each unit counted". Recommended.
- B: one count, and one run instead of five for the long cases. The short ones stay unusable.
- C: leave the counts as they are.

### R4: the load of the machine, and the spread

The runner reads the load once, before the session, and the summary shows medians only.

- A: read the one-minute load before and after each timed run. If it passes half of the logical CPUs, the session gets the status `exploratory`: it is kept, and no figure or comparison uses it. This is the rule of kirimasim's PERFORMANCE.md, 5.3. The summary also gives the smallest and largest time of each cell, and marks a cell whose range is over 10% of its median. Recommended.
- B: record the load and decide by hand.

### R5: the cores that a run uses

Some CPUs have cores of two speeds, or dies with caches of different sizes. The same program can then take a different time from one run to the next, only because of where it was placed.

- A: on Linux, a one-thread run is fixed to one named core with `taskset`, and the session records the core and its kind. On macOS, the session records how many cores of each kind there are. Recommended.
- B: leave the placement to the operating system, and rely on R4 to show the spread.

### R6: how the simulators are built, and with which options

CI and the notes build Lyra with `bazel build //:lyra`, which is Bazel's default mode and not the optimized one. kirimasim-uvm-tests saw one UVM test build in 510 seconds with that Lyra and in 95 seconds with one built by `bazel build -c opt`, under the same load. kirimasim's own comparisons used `-c opt`. The rerun of W2 that waits on the WSL2 machine would measure the slower build.

- A: the lock file states the build command of each tool, always the optimized build that its documentation gives, and CI and sessions use the same one. For the options of a run, each tool has at most two sets: its defaults, and the ones its documentation recommends for speed. A set is the same for every design. Recommended.
- B: only change Lyra's build.

### R7: versions, and how releases are compared

As of 2026-12-24, by `git ls-remote`:

| Tool | Pinned | Newest |
| --- | --- | --- |
| kirimasim | v0.6.1 | v0.7.1; the README on `main` already names 0.7.2, for which no tag was found |
| Icarus Verilog | v13_0 | v13_0 |
| Verilator | v5.054 | v5.054 |
| Lyra | `101094e077f9` | `b36e07b9f1e0`, the head of its repository |
| Xezim | 0.11.7 | 0.11.8 |

M3 plans a trend over kirimasim's releases, but seconds from two sessions do not compare. On 2026-12-23 kirimasim measured the same Icarus and Verilator files as on 2026-12-12, on the same machine, and they took 7.4% and 7.0% longer.

- A: the pins are updated in a commit of their own before a session, and CI passes with them. Each kirimasim release gets a session. Icarus and Verilator stay at one commit and run in every session as controls, and the trend shows the ratio to a control of the same session, never seconds across sessions. The first session uses the newest tagged kirimasim. Recommended.
- B: the first session uses the present pins, because CI has passed with them, and the rule starts with the second.

### R8: the time to a result, and memory

A user waits for the build and the runs together. For few runs, a simulator that starts at once can be ahead of one that compiles first, and for many runs the order can turn around. The tables show build and run apart, as principle 4 asks, and nothing shows them together. The runner also keeps no memory for a build, and counts only the main process of a run. A compiler or a constraint solver that runs as a child process is missed.

- A: each summary gains a computed table, build plus 1, 10 and 100 runs, marked as computed. Memory is recorded for builds as well as runs, with the child processes. Recommended.
- B: only the table.

### R9: the order of the work

- A: first R1, R2, R4 and R6 in the runners, with new pins. Then the first W1 session on each platform, with `docs/METHOD.md`. Then W2's rerun, stage 1 of UVM, and W4 with the counts of R3. M3 and M4 follow. The code of UVM stage 1 can be written beside the first sessions, because it needs no quiet machine. No other simulator or design is added before the first W1 session. Recommended.
- B: UVM first, then the sessions.

## Rules for a figure that sums up a table

M3 will want one number for a table. Until it proposes another rule, the review suggests these, which change nothing now:

- The geometric mean of the ratios, over the cases that every simulator of the table finished.
- The number of cases stands beside it, and so do the cases left out: failed, skipped or too short.
- W1, W2, W3 and W4 are never mixed into one number.

## Not confirmed

- Whether Lyra's build mode changes the time of a simulation, or only that of a build. Two builds of the pinned commit on one W1 case will show it.
- Whether macOS keeps a one-thread run on the performance cores. The spread of R4 will show it.
- How the memory of child processes is best read on Linux, and whether that works under WSL2.
- Whether the work of W2 and W4 is the same for each unit at both counts of R3. The cycle counts at the two counts will show it.
- Whether the W2 rerun has started on the WSL2 machine. Nothing newer than 2026-12-12 is on the branch.

## Decisions of 2026-12-24

The maintainer approved every recommended choice on 2026-12-24: A of R1 to R9. The rules for a figure that sums up a table stay suggestions for M3.

What the implementation settled, within those choices:

| Point | What was settled |
| --- | --- |
| R1 | The modes are tables of `simulators/lock.toml`. `--mode all` runs every mode, and without `--mode` a runner uses the one with each tool's name. Verilator with several threads has 4 of them, on W2 and W4 only, because the designs of W1 are small. kirimasim's native modes compile in their first run, which counts as their build |
| R2 | Lyra prints no version, so a session records its SHA-256 and says that the version is not confirmed. `--any-version` measures another version and says so in the results |
| R3 | W1 has new counts for both kinds of simulator, and W2 and W4 a smaller one for those that do not compile the design. The counts come from single runs, not from a session. A session that shows "too short" changes them |
| R4 | A session waits up to 10 minutes after a build until the load falls under the limit, because the build itself raises it |
| R5 | Without `--core`, the runner takes the core with the highest frequency that is not core 0. Runs with several threads are not fixed |
| R7 | kirimasim v0.7.1, Xezim 0.11.8 and Lyra `b36e07b9f1e0`. CI and sessions use the binary of kirimasim's release, as P6 of the [M0 proposal](m0-proposal.md) planned for the time when there is one |
| R8 | A run of the computed table has the smaller count of the case for every simulator, so that its columns compare |
