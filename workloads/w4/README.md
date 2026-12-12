# W4: processors from RTLMeter (M5)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the design lists of W4 and the cycle counter that its runs use ([proposal](../../docs/notes/rtlmeter-proposal.md), approved on 2026-12-12). The designs, their testbenches and their prebuilt programs come from Verilator's RTLMeter, <https://github.com/verilator/rtlmeter>, at `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0`. They are fetched from that commit and checked by SHA-256; no file of them is copied here.

## The designs of stage 1

| List | Design | Licence | Measured test | Count | Expected cycles |
| --- | --- | --- | --- | --- | --- |
| `xuantie_c906.toml` | XuanTie-C906 | Apache-2.0 | `memcpy` | 7,000 | 2,694,375 |
| `xuantie_c910.toml` | XuanTie-C910 | Apache-2.0 | `memcpy` | 900 | 232,771 |
| `veer_el2.toml` | VeeR-EL2, configuration `default` | Apache-2.0 | `dhry` | 17,500 | 5,984,259 |

- The count and the expected cycles are RTLMeter's own, from each descriptor.
- Each list also has the test `hello`, which takes no count and is only checked, never measured.
- The licence files that each descriptor names were read at the pinned commit on 2026-12-12: each is the Apache License 2.0. A search of the three design folders found no text of the GPL, the LGPL, the EUPL or the Solderpad licence. Each list names the design's origin repository and commit.

## The simulators

Checked on 2026-12-12 on a macOS arm64 machine, with `+iterations=1`, with kirimasim 0.6.1, a local Icarus Verilog 14.0 (devel) build, Verilator 5.054 and Xezim 0.11.7. On 2026-12-12 the Ubuntu CI passed the same check with the pinned Icarus 13.0, Verilator 5.054, kirimasim 0.6.1 and Xezim 0.11.7, with the same cycle counts, within the job's limit of 120 minutes.

| Design | kirimasim 0.6.1 | Icarus Verilog | Verilator | Xezim 0.11.7 |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | Runs | Runs | Runs | Runs |
| XuanTie-C910 | Runs, with `--timescale=1ns/100ps` | Runs | Runs | Runs |
| VeeR-EL2 | Skipped | Skipped | Runs | Runs |

- C910: only `tb.v` has a `` `timescale ``, and kirimasim stops when some design elements have one and others do not. The option gives the others the time scale of `tb.v`.
- VeeR-EL2 on kirimasim: the testbench reads the program with `$readmemh` into an associative array, which kirimasim 0.6.1 does not implement.
- VeeR-EL2 on Icarus: Icarus reports syntax errors at assignment patterns with `default:`, in a `localparam int` array of `el2_pic_ctrl.sv` and in the testbench.
- Lyra has no W4 model yet: which options it takes for include folders and defines is not confirmed.
- The cycle counts with `+iterations=1` agree within one cycle: C906 `memcpy` 19,222 on Verilator and Icarus and 19,221 on kirimasim and Xezim; C910 `memcpy` 10,197 and 10,196; VeeR-EL2 `dhry` 16,751 on both. At RTLMeter's counts Verilator gives `expectedCycles` exactly for all three.

## The lists

Each list holds the settings of kirimasim-bench and what RTLMeter's `descriptor.yaml` says, written into TOML so that no YAML package is needed (P4 A).

- Ours: the name, the design and its configuration, the pinned commit, the licence that was read, the pass lines of RTLMeter's `tests/post.bash`, a notice, the defines and options for each simulator with their reasons, the skips with theirs, the tests that are used, and the cycle counts recorded with `+iterations=1` (`cycles_small`).
- From the descriptor: its SHA-256, the top module and the main clock, the source and include files in order with their SHA-256, the defines, the licence files, the origin repositories, and for each test its count, its expected cycles and its program files.

`tools/w4_list.py` writes a list from a checkout of RTLMeter at the pinned commit, and keeps our settings. To move the pin, check out the new commit, change `commit` in the list, write it again and compare:

```sh
git clone --filter=blob:none --sparse https://github.com/verilator/rtlmeter.git rtlmeter
git -C rtlmeter checkout <commit>
git -C rtlmeter sparse-checkout add designs/XuanTie-C906
python3 tools/w4_list.py --rtlmeter rtlmeter workloads/w4/xuantie_c906.toml
```

`tools/check_lists.py` checks the fields of every list; without `--no-fetch` it also fetches each design's descriptor, licence files and `tests/post.bash`, and compares their SHA-256.

## The cycle counter

Every top module of RTLMeter includes `__rtlmeter_top_include.vh`, which instantiates `__rtlmeter_utils`. RTLMeter's own module reaches the main clock through a `$root` path, which Icarus Verilog does not accept. `rtl/__rtlmeter_utils.sv` is ours: it counts the rising edges of the main clock through the plain hierarchical name in the macro `__RTLMETER_MAIN_CLOCK`, such as `tb.clk`, and prints `rtlmeter_cycles <count>` when the simulation ends. `rtl/__rtlmeter_top_include.vh` instantiates it.

The count is not part of the result line. Each testbench ends with `$finish` after a delay that falls on a clock edge, and whether that edge is counted depends on the order of events in that time step, which IEEE 1800 leaves open (clause 4.7). So the runner asks Verilator for the exact count and the other simulators for the count within one cycle: RTLMeter's `expectedCycles` at RTLMeter's count, and `cycles_small` with `+iterations=1`.

## The result line

The testbenches print nothing that all designs share, so the runner makes the line from the output (P6 A): `<list>_<test> n=<count> pass=1`, where the count is the one the testbench printed as `Iterations: <count>`, and `pass=1` means that every pass line of the list is in the output, which is RTLMeter's own check. `hello` takes no count; its line is `<list>_hello pass=1`.

## The commands

The runner gives each simulator the same files, include folders and defines, with the defines `__RTLMETER_MAIN_CLOCK` and those of the list, and the folder `rtl/` for the counter:

- kirimasim: `--top=<top> --single-unit`, as in W2.
- Icarus Verilog: `iverilog -g2012 -s <top>`, then `vvp -n`.
- Verilator: `--binary --timing --threads 1 -Wno-fatal`, as in W1 and W2. The descriptor's own options of Verilator, `--autoflush` and lint options, are not used (P7).
- Xezim: `--no-cache --max-time 1000s -s <top>`, as in W1 and W2.

No simulator gets an option that changes initial values, such as `XEZIM_INIT_ZERO=1` (P7). VeeR-EL2 gets the define `VERILATOR` on every simulator: RTLMeter's copy runs on Verilator, which defines it, and the testbench then leaves out a class with constraints and the task `init_iccm`, so every simulator runs the code that Verilator runs (P7 A).

## Run

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe ... --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

The runner writes `results.json` and `summary.md` after each case. Each run's cycle count is in `results.json`. The summary has the four-state simulators (kirimasim, Icarus, Xezim) and the two-state one (Verilator) in separate tables (principle 4).

## Dhrystone

The `dhry` test of VeeR-EL2 runs a program image of Dhrystone 2.1 that RTLMeter provides. Only the simulators' seconds and memory are reported, never DMIPS or another Dhrystone figure, and a W4 summary starts with that notice. The Dhrystone source in VeeR-EL2's own repository has no licence line (P5 A).

## Not confirmed

- Whether every simulator gives the expected cycles at RTLMeter's counts, and how long that takes: the trials ran `+iterations=1`, and Verilator alone ran the full counts. The first measured session shows it.
- Whether Lyra runs the designs, and with which options: its documentation and a run on the maintainer's Linux machine show it.
- The licence of each prebuilt program, and of Dhrystone 2.1 (see the proposal).
