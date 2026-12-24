# User manual

[日本語](USER_MANUAL.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

How to run a session of kirimasim-bench and commit its results. The [plan](PLAN.md) gives the purpose and the principles, the [method](METHOD.md) says how a session measures, and [CONTRIBUTING](../CONTRIBUTING.md) has the rules of the repository.

## What you need

- Python 3.11 or later, and git. The runners and their checks use only the standard library.
- The simulators, at the versions of `simulators/lock.toml`. The runner builds each design for a simulator; it does not build the simulator itself.
- A C++ compiler, for Verilator, Lyra and kirimasim's native modes. Lyra uses `clang++`.
- For W2, `riscv64-unknown-elf-gcc`. For W3 on Verilator, the program z3.

## Get the simulators

`simulators/lock.toml` has the commit of each tool and, as `build`, the command of its optimized build. Use that build for a session: another one may be much slower. Leave out what you do not want to measure.

### kirimasim

Fetch the archive for your machine from the page of the pinned release, `kirimasim-0.7.1-linux-x86_64.tar.gz` or `kirimasim-0.7.1-macos-arm64.tar.gz`, compare its SHA-256 with the lock file, and extract it. The program is `bin/kirimasim`.

### Icarus Verilog and Verilator

```sh
git clone https://github.com/steveicarus/iverilog.git
cd iverilog
git checkout dfeee909ed9f20b4870dd93423156c0170c0e1ff
sh autoconf.sh
./configure --prefix="$HOME/tools/iverilog"
make CFLAGS="-g -O2 -std=gnu17"
make install
```

```sh
git clone https://github.com/verilator/verilator.git
cd verilator
git checkout bbb60a403932a9f695cb6ff001ceb73de6ad9234
autoconf
./configure --prefix="$HOME/tools/verilator"
make -j8
make install
```

The runner takes `vvp` and `verilator_bin` from the directory of `iverilog` and `verilator`.

### Xezim

Xezim is built with the Rust version and the `Cargo.lock` that the lock file names, so that every build uses the same crates. It needs Clang and the LLVM tools on `PATH`; on macOS, put Homebrew's `llvm` first. The last command prints `xezim version 0.11.8`.

```sh
rustup toolchain install 1.100.1 --profile minimal
git clone https://github.com/aionhw/xezim.git
cd xezim
git checkout 535e2ee81fd1dc5cd2fd7abe6e623cc8d768b46e
cp /path/to/kirimasim-bench/simulators/xezim.Cargo.lock Cargo.lock
cargo +1.100.1 build --release --locked
target/release/xezim -V
```

### Lyra

Lyra runs only on x86-64 Linux. `-c opt` matters: without it, Bazel makes a build that is not optimized. Run the program where Bazel left it, because it needs the files beside it.

```sh
git clone https://github.com/hankhsu1996/lyra.git
cd lyra
git checkout b36e07b9f1e09be7b7e32c52105b9262fa35cb72
bazel build -c opt //:lyra
```

The program is `bazel-bin/lyra`.

## Before a session

1. `python3 tools/check_lists.py` fetches the designs of W1 into `.cache/workloads` and checks every SHA-256. A file that differs stops it.
2. `python3 tools/local_ci.py` checks the copyright and licence lines, ruff at the version that `requirements-dev.txt` pins, the tests, the fields of the lock file and the lists, and the documents.
3. Run the workload with `--check` and `--mode all` once. It keeps no timing, and shows a missing compiler or a wrong path before the long run.
4. Leave the machine alone until the session ends: no other build, test or heavy program. On a laptop, use the power supply.

## Run a session of W1

The folder of a session is `results/<YYYY-MM-DD>-<os>-<arch>`.

```sh
python3 tools/run_session.py \
  --exe kirimasim=/path/to/kirimasim \
  --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --exe xezim=/path/to/xezim \
  --mode all --out results/<date>-linux-x86_64
```

The runner writes `results.json` and `summary.md` after each design, so a session that stops keeps what it has. Commit both files as they are. A simulator without `--exe` is not run.

The [note on the first W1 sessions](notes/w1-first-session.md) goes through the whole procedure once.

## The processor (W2)

W2 is Ibex running a program. The [W2 README](../workloads/w2/README.md) has the firmware, the memory map and the testbench.

```sh
python3 tools/run_w2.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator \
  --mode all --measure --out results/<date>-linux-x86_64-w2
```

- `--check` runs once with a count of 1 and compares the line; CI uses this. `--record` prints the line without comparing it.
- `--config workloads/w2-coremark.toml` runs the case `ibex_coremark`. CoreMark is a trademark of EEMBC; the numbers of this case are the seconds of simulators, not CoreMark scores. Its session has a folder of its own, which ends in `-w2-coremark`.
- The runner writes its files after each mode.

## UVM (W3)

W3 is seven UVM cases with one library, Accellera UVM 2020.3.2. The [W3 README](../workloads/w3/README.md) describes them.

```sh
python3 tools/run_w3.py \
  --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator \
  --exe xezim=/path/to/xezim \
  --mode all --measure --out results/<date>-linux-x86_64-w3
```

- The runner fetches the library from accellera.org and checks it. `--uvm <folder>` names a copy that you fetched by hand.
- Every mode is built once, before the first case.
- `--check` and `--record` work as in W2.

## Processors from RTLMeter (W4)

W4 runs designs, testbenches and prebuilt programs of Verilator's RTLMeter, fetched at a pinned commit and checked by SHA-256. The [W4 README](../workloads/w4/README.md) has the designs, the options of each simulator and the skips. No RISC-V toolchain is needed.

```sh
python3 tools/run_w4.py \
  --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim \
  --mode all --measure --out results/<date>-linux-x86_64-w4
```

- `--list workloads/w4/<design>.toml` chooses designs, and `--only <case>` cases, such as `xuantie_c906_memcpy`. One design at a time is a good start.
- Verilator uses RTLMeter's count, and the other simulators a smaller one where the list has it. The [trial of 2026-12-13](notes/w4-full-count-trial-2026-12-13.md) shows why: on a loaded machine, one run of XuanTie-E902 at RTLMeter's count took kirimasim 6:21:16.
- `--check` runs every test once, with `+iterations=1` where it has a count, and compares the line and the cycle count; CI uses this. `--record` prints them. With `--record`, `--full` uses the count of each mode, and `--slow` the smaller count for every mode.
- The `dhry` tests of the VeeR cores and `dhry_mt` of VeeR-EH2 run Dhrystone 2.1, and `dhry` of XiangShan Dhrystone 2.2; only the simulators' seconds and memory are reported, never DMIPS or another Dhrystone figure.
- XiangShan and Vortex call C++ files through DPI-C. For kirimasim the runner builds them into a shared library with `$CXX`, else `c++`; a C++ file that includes `svdpi.h` needs `--dpi-include kirimasim=<folder>`, which is `include` in kirimasim's release.

## Options

Every runner has these options.

| Option | Meaning | Default |
| --- | --- | --- |
| `--exe NAME=PATH` | A simulator and its executable; repeat it | None |
| `--mode NAME ...` | The modes of `simulators/lock.toml` to run, or `all` | The one with each tool's name |
| `--runs N` | Runs with each count | 5 |
| `--core N` | The core for one-thread runs on Linux, or `none` | The fastest core that is not core 0 |
| `--any-version` | Measure a program that is not the pinned version, and say so in the results | Off |
| `--check` | One run with a count of 1 for each case, without timing | Off |
| `--record` | Print the lines without comparing them | Off |
| `--only NAME ...` | Only those cases; W2 has one | All |
| `--timeout S` | Seconds for one build or run | 600; 3600 to measure W2 and W4, and in W3 |
| `--cache DIR` | Where the files are fetched | A folder of `.cache` |

## What a session records

| Part | What it holds |
| --- | --- |
| `results.json` | The schema, the SHA-256 of the lock file and of the list, the status, the machine, the tools, the modes, and every run with its seconds, memory, load and line |
| `summary.md` | The tables of the session, made from `results.json` |

- The machine is its CPU model, cores, memory, OS and compilers. No host name or user name is kept.
- Commands and diagnostics hold names such as `${WORK}`, `${CACHE}` and `${HOME}` in place of the directories of the machine.
- The [method](METHOD.md) lists the values of `status`. A session found wrong is marked, not rewritten: change it to `withdrawn` and add `reason`.

## Not confirmed

- How long a whole session takes on a quiet machine; the first sessions will show it.
- Whether every simulator prints the `expected` lines with the full counts: CI checks a count of 1 only. The first sessions will tell.
