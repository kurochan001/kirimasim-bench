# User manual

[日本語](USER_MANUAL.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

How to run a session of kirimasim-bench and commit its results. The [plan](PLAN.md) gives the purpose, the principles and the method, and [CONTRIBUTING](../CONTRIBUTING.md) the rules of the repository.

## What you need

- Python 3.11 or later, and git.
- kirimasim, Icarus Verilog and Verilator, built at the commits of `simulators/lock.toml`. The runner builds each design for a simulator; it does not build the simulator itself.
- For Icarus Verilog, `vvp` in the same directory as `iverilog`.
- For Xezim, the Rust version that `simulators/lock.toml` names, and Clang and the LLVM tools on `PATH`; see "Build Xezim".
- Nothing else: the runner and its checks use only the standard library.

## Build Xezim

Xezim is built from the tag of `simulators/lock.toml`, with the Rust version and the `Cargo.lock` that it names, so that every build uses the same crates. On macOS, put Homebrew's `llvm` first on `PATH`. The last command prints `xezim version 0.11.7`.

```sh
rustup toolchain install 1.100.1 --profile minimal
git clone https://github.com/aionhw/xezim.git
cd xezim
git checkout 76251c0944e711b69c714ae98bee1e0fe636d98d
cp /path/to/kirimasim-bench/simulators/xezim.Cargo.lock Cargo.lock
cargo +1.100.1 build --release --locked
target/release/xezim -V
```

## Before a session

1. `python3 tools/check_lists.py` fetches the 28 designs into `.cache/workloads`, checks every SHA-256 against `workloads/w1.toml`, and prints the numbers of tools and cases. A file that differs stops it.
2. `python3 tools/local_ci.py` checks the copyright and licence lines, ruff at the version that `requirements-dev.txt` pins, the tests, the fields of the lock file and the workload list, and the documents.

## Run a session

1. Choose the folder of the session: `results/<YYYY-MM-DD>-<os>-<arch>`, for example `results/2026-12-08-linux-x86_64`.
2. Give the executable of each simulator:

```sh
python3 tools/run_session.py \
  --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/bin/iverilog \
  --exe verilator=/path/to/bin/verilator \
  --out results/2026-12-08-linux-x86_64
```

3. The runner fetches each design once into `.cache/workloads`, builds it for each simulator, runs each count `--runs` times, and writes `results.json` and `summary.md` into the folder. Commit both files.

A simulator with no `--exe` is not run, and the summary names only the simulators that were. No timing from GitHub's runners is a result; the numbers come from the maintainer's machines.

![The method. A warm-up run with +n=1 starts the program. Then --runs times, a run with +n=1 and a run with +n=N. The medians of each are taken, and the simulation time is the difference. The order of the tools rotates from one design to the next.](diagrams/method.svg)

## Processor workload (W2)

W2 is the Ibex processor workload. Its firmware, testbench and runner are under `workloads/w2/`; the [W2 README](../workloads/w2/README.md) has the memory map and the build details.

```sh
python3 tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=/path/to/iverilog --exe verilator=/path/to/verilator \
  --measure --count 1000 --cycles 100000000 --runs 5 --timeout 7200 \
  --out results/<date>-linux-x86_64
```

- `--record` prints the result line without comparing it.
- `--check` runs once with `+n=1` and compares `expected_small`; CI uses this.
- `--measure` runs the warm-up and the timed pairs, and writes `results.json` and `summary.md`.
- Lyra runs only on x86-64 Linux; the WSL2 handoff branch carries its check and the first measured session.
- `--config workloads/w2-coremark.toml` runs the case `ibex_coremark`, with its default count of 10 iterations. CoreMark is a trademark of EEMBC; the numbers of this case are the seconds of simulators, not CoreMark scores (see the [W2 README](../workloads/w2/README.md)). Give its session a folder of its own, for example `results/<date>-linux-x86_64-coremark`.

## Processors from RTLMeter (W4)

W4 runs designs, testbenches and prebuilt programs of Verilator's RTLMeter, fetched at a pinned commit and checked by SHA-256. The design lists are under `workloads/w4/`; the [W4 README](../workloads/w4/README.md) has the designs, the options of each simulator and the skips. No RISC-V toolchain is needed.

```sh
python3 tools/run_w4.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim \
  --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

- `--record` runs every test once, a test with a count with `+iterations=1`, and prints its line and cycle count; `--record --full` uses RTLMeter's count.
- `--check` runs the same and compares the line and the cycle count; CI uses this.
- `--measure` times the tests that have a count, at RTLMeter's count, and writes `results.json` and `summary.md`, with the four-state and the two-state simulators in separate tables.
- `--list workloads/w4/<design>.toml` chooses designs, and `--only <case>` cases, such as `xuantie_c906_memcpy`.
- The `dhry` tests of the VeeR cores and `dhry_mt` of VeeR-EH2 run Dhrystone 2.1, and `dhry` of XiangShan Dhrystone 2.2; only the simulators' seconds and memory are reported, never DMIPS or another Dhrystone figure.
- XiangShan and Vortex call C++ files through DPI-C. For kirimasim the runner builds them into a shared library with `$CXX`, else `c++`; a C++ file that includes `svdpi.h` needs `--dpi-include kirimasim=<folder>`, the folder of kirimasim's own copy. The W4 README has the details.
- RTLMeter's counts are long for the four-state simulators. In the [trial of 2026-12-13](notes/w4-full-count-trial-2026-12-13.md), on a loaded machine, one run of XuanTie-E902 took kirimasim 6:21:16, and a session makes five. Choose cases with `--only`, and give a `--timeout` above the longest run, such as 36000 seconds. R3 of the [review](notes/plan-review-2026-12-24.md) proposes shorter counts for these simulators.

## What the runner records

| Part | What it holds |
| --- | --- |
| `results.json` | The schema, the SHA-256 of the lock file, the status, the machine, the versions and every run |
| `summary.md` | The tables of the session, made from `results.json` |
| `info.machine` | The CPU model, cores, memory, OS and load average; no host name or user name |

The diagnostics hold `${WORK}`, `${PROJECT_ROOT}` and `${HOME}` in place of the directories of the machine. `status` is `ok`, or `incomplete` for a W2 session that stopped before its last simulator; a session found wrong is marked, not rewritten: change it to `withdrawn` and add `reason`.

## Check without timing

```sh
python3 tools/run_session.py --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/bin/iverilog --exe verilator=/path/to/bin/verilator --check
```

Every case runs once with `+n=1` and must print its `expected_small` line. No timing is kept. CI runs this on Ubuntu 24.04 and macOS 26.

## Options

| Option | Meaning | Default |
| --- | --- | --- |
| `--exe NAME=PATH` | A simulator and its executable; repeat it | None |
| `--runs N` | Runs with each count | 5 |
| `--check` | One run with `+n=1` per case, without timing | Off |
| `--only NAME ...` | Only those cases | All |
| `--timeout S` | Seconds for one run | 600 |
| `--cache DIR` | Where the designs are fetched | `.cache/workloads` |

## Not confirmed

- How long a whole session takes on a quiet machine; the first sessions will show it.
- Whether every case prints its `expected` line with the full count on every pinned simulator: CI checks a count of 1 only. The first sessions will tell.
