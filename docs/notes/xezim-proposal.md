# Xezim proposal: adding Xezim to the simulators

[日本語](xezim-proposal.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Written on 2026-12-12, at the maintainer's request to add Xezim to the simulators. It read Xezim's README, `LICENSE`, `docs/building.md`, `docs/command-line.md`, the sections on running, the design cache and native compilation of `docs/user-guide.md`, and `Cargo.toml`, at the tag `0.11.7`, and the data that GitHub gives for its repositories. No source code of Xezim was read, and Xezim was not built or run. Nothing is implemented.

## What Xezim is

- An open-source SystemVerilog simulator written in Rust, at <https://github.com/aionhw/xezim>. The repository `vibeic/xezim` merges from it; this proposal uses `aionhw/xezim`.
- Its licence is Apache-2.0: `LICENSE` is the text of the Apache License 2.0 with no added terms, and GitHub reports `Apache-2.0` for it and for its front end, xezim-core (read on 2026-12-12). The clean-room rule does not forbid reading it.
- The newest release is `0.11.7`, of 2026-11-22: commit `76251c0944e711b69c714ae98bee1e0fe636d98d`, annotated tag object `31674d0ec44e99320411f601113645d058073cbb`. Releases came about every one or two weeks since October. Its `main` moves every day; it was at `d79a26a4fd0f` on 2026-12-11.
- It reads, elaborates and simulates in one command. It compiles processes to bytecode and runs most logic on two-state executors, which fall back to four-state evaluation wherever `x` and `z` appear, so its results are those of a four-state simulator.
- It is built with `cargo build --release`. It needs Rust 1.100 or newer, Clang and the LLVM archive tools, and network access to fetch xezim-core, which `Cargo.toml` pins at `ebd7886043e8`. The repository has no `Cargo.lock`, which its `.gitignore` leaves out, and no `rust-toolchain.toml`, so the versions of the other crates are chosen when it is built.
- Its own CI builds it on Ubuntu, and a DPI job builds it on macOS.
- Five facts matter here. `--max-time` stops a run after 100 ms of simulated time by default. A design cache is on by default, in `~/.cache/xezim/designs`. `--compile -o` writes an elaborated design to a file that a later run reads. A profile-guided build (`scripts/build-pgo.sh`) and a JIT (`--features jit`) are optional. The documents name no `--version` option.

## Points to decide

### P1: the pin

- A: the release tag `0.11.7`, with its commit and tag object, as Icarus, Verilator and kirimasim are pinned. Recommended: it is a release, and a later session can move the pin by a small change.
- B: the head of `main`, as Lyra is pinned. It has the newest speed work, but it is no release.

### P2: the build

- A: a plain `cargo build --release`, with no optional feature. Recommended: it is Xezim's default build, as the other simulators run with their defaults.
- B: the profile-guided build, which Xezim's documents call the build to benchmark with. It trains on designs bundled with Xezim, adds minutes to the build, and its gain depends on the design. It could be a second column later, by a proposal.
- The JIT and native compilation are not used at first. Xezim's own measurements show that they help some designs and slow others.

### P3: the crates and the Rust toolchain

- A: build once, keep the generated `Cargo.lock` as `simulators/xezim.Cargo.lock`, build with `--locked` from then on, and pin the Rust version in CI. Recommended: every build then uses the same crates, and the session records the Rust version.
- B: let each build choose the crates, and record only the SHA-256 of the generated `Cargo.lock` in the session.

### P4: how a run is made

- A: one command per run, from the sources, with `--no-cache`, as kirimasim is run: `xezim --no-cache --max-time 1000s -s <top> <files> +n=<N>`. Reading and elaborating the design is in every run, and the difference from the run with `+n=1` takes it out. There is no build column. Recommended: it is the way Xezim is meant to be used, and nothing is kept between runs or outside the session.
- B: the same command with the design cache in the work folder of the session (`--cache-dir`). The warm-up run fills the cache, and the later runs skip the elaboration.
- C: `--compile -o` as the build step, timed apart, and each run reads the compiled file. It gives a build column, but whether a compiled file takes plusargs and runs as fast as the sources is not confirmed.

### P5: the time limit

- Every run passes `--max-time 1000s`. Recommended: W2 may run 100,000,000 cycles of 10 ns, which is 1 s of simulated time and beyond the default of 100 ms, and every testbench ends itself with `$finish`.
- Whether `--max-time 1000s` is accepted and costs nothing is not confirmed; the first `--check` shows it.

### P6: the tables and the workloads

- Xezim goes in the four-state table. It runs all 28 cases of W1, the three four-state cases included, and W2.
- A case that fails the first check gets a `skip` entry with its reason, as Lyra's three cases have. The designs and the expected lines are not changed.
- W2 passes Xezim the same files and plusargs as the other simulators, with `-s top`. Whether the W2 RTL, whose files have mixed time scales, needs a timescale option is not confirmed.

### P7: the version

- If the built program prints its version, `version_pattern` matches `0.11.7`. If it does not, the runner records the commit, as it does for Lyra. The first build shows which applies.

### P8: CI

- A job `xezim` on Ubuntu 24.04 and macOS 26 installs the pinned Rust and Clang, builds Xezim with a cache keyed by the commit, the `Cargo.lock` and the Rust version, and runs W1 once with `--check`. The Ubuntu job also runs W2 once. Recommended.
- How long the build takes on GitHub's runners is not confirmed. If the job passes its limit of 120 minutes, the W2 step moves to a session on the maintainer's machine.

### P9: dependencies

- Xezim at the pin of P1, with xezim-core at the revision that its `Cargo.toml` pins, and the crates of P3.
- A Rust toolchain of version 1.100 or newer, installed with rustup.
- Clang and the LLVM tools: Homebrew's `llvm` on macOS, and the `clang` and `llvm` packages on Ubuntu.

Each one is approved by the maintainer before it is used.

## What it changes in the plan

- The table "Simulators to start with" gets a row for Xezim: four-state, built from a pinned release, Apache-2.0.
- M2 gets a third part, M2c: Xezim on W1 and W2. The README names Xezim among the simulators.
- The first measured W2 session does not wait for Xezim; a later session adds it ([W2 rerun proposal](m2b-rerun-proposal.md)).

## What M2c does first

1. Pin Xezim in `simulators/lock.toml`, with the `Cargo.lock` of P3.
2. Add `simulators/xezim.py`, the Xezim model of `tools/run_w2.py`, and their tests.
3. Add the CI job, and record the cases that fail as skips.
4. Change the plan, the README and the user manual.

## Not confirmed

- Whether Xezim `0.11.7` builds on macOS arm64 and on x86-64 Linux with the pinned Rust. Its own CI suggests both.
- Whether it passes the 28 cases of W1 and the W2 check.
- Whether it has a `--version` option, and whether `--max-time 1000s` is accepted.
- How long its build takes on GitHub's runners.
- Rust is not installed on the macOS machine where this proposal was written; it is needed before Xezim can be built there.

## Decision of 2026-12-12

The maintainer approved every recommendation on 2026-12-12: Xezim joins the simulators, pinned at the release `0.11.7`, built with a plain `cargo build --release` and a kept `Cargo.lock`, run from the sources with `--no-cache` and `--max-time 1000s`, in the four-state table, with the CI job and the dependencies of P9. M2c starts now.

M2c is implemented. On a macOS arm64 machine, Xezim `0.11.7` built with Rust 1.100.1 and Homebrew's LLVM, and its `Cargo.lock` is kept as `simulators/xezim.Cargo.lock`. The program has no `--version`; `-V` prints `xezim version 0.11.7`. `--max-time 1000s` is accepted. It passes 27 of the 28 W1 cases; `gate_udp` is recorded as a skip, because Xezim drops the `maj3` instances whose input `x[(g + 5) % 32]` it does not resolve. It passes the W2 check, and its count=1000 line is the expected one. The first run of the CI job remains.
