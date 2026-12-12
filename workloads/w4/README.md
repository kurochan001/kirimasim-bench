# W4: processors from RTLMeter (M5)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the design lists of W4 and the cycle counter that its runs use ([proposal](../../docs/notes/rtlmeter-proposal.md), approved on 2026-12-12). The designs, their testbenches and their prebuilt programs come from Verilator's RTLMeter, <https://github.com/verilator/rtlmeter>, at `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0`. They are fetched from that commit and checked by SHA-256; no file of them is copied here.

## The designs

| List | Design | Stage | Licence | Measured tests | Count | Expected cycles |
| --- | --- | --- | --- | --- | --- | --- |
| `xuantie_c906.toml` | XuanTie-C906 | 1 | Apache-2.0 | `memcpy` | 7,000 | 2,694,375 |
| `xuantie_c910.toml` | XuanTie-C910 | 1 | Apache-2.0 | `memcpy` | 900 | 232,771 |
| `veer_el2.toml` | VeeR-EL2, configuration `default` | 1 | Apache-2.0 | `dhry` | 17,500 | 5,984,259 |
| `opentitan.toml` | OpenTitan | 2 | Apache-2.0 and SHL-0.51 | `sha`; `aes`; `rsa` | 3 each | 679,627; 665,044; 700,037 |
| `veer_eh1.toml` | VeeR-EH1, configuration `default` | 2 | Apache-2.0 | `dhry` | 38,000 | 11,338,857 |
| `veer_eh2.toml` | VeeR-EH2, configuration `default` | 2 | Apache-2.0 | `dhry`; `dhry_mt` | 7,700; 6,300 | 1,945,683; 1,872,247 |
| `xuantie_e902.toml` | XuanTie-E902 | 2 | Apache-2.0 | `memcpy` | 60,000 | 54,683,189 |
| `xuantie_e906.toml` | XuanTie-E906 | 2 | Apache-2.0 | `memcpy` | 21,000 | 15,445,464 |

- The count and the expected cycles are RTLMeter's own, from each descriptor.
- Each list also has the test `hello`, which takes no count and is only checked, never measured.
- The licence files that each descriptor names were read at the pinned commit on 2026-12-12: each is the Apache License 2.0. A search of the eight design folders found no text of the GPL, the LGPL or the EUPL. Each list names the design's origin repository and commit.
- Ten files of OpenTitan's debug module (`dm_*.sv`, `dmi_*.sv` and `debug_rom*.sv`) carry the Solderpad Hardware License 0.51 in their headers. That licence was read on 2026-12-12: it is based on the Apache License 2.0, does not take effect by an agreement, and lets a licensee treat the work as licensed under the Apache License 2.0. No other design folder names it.
- The descriptors of stage 2 list no C++ files, and a search of their folders found no `import "DPI-C"`.

## The simulators

Checked on 2026-12-12 on a macOS arm64 machine, with `+iterations=1`, with kirimasim 0.6.1, a local Icarus Verilog 14.0 (devel) build, Verilator 5.054 and Xezim 0.11.7. On 2026-12-12 the Ubuntu CI passed the same check of stage 1 with the pinned Icarus 13.0, Verilator 5.054, kirimasim 0.6.1 and Xezim 0.11.7, with the same cycle counts, within the job's limit of 120 minutes. W4 now has a leg of its own in the Ubuntu CI, so that it has that limit to itself.

| Design | kirimasim 0.6.1 | Icarus Verilog | Verilator | Xezim 0.11.7 |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | Runs | Runs | Runs | Runs |
| XuanTie-C910 | Runs, with `--timescale=1ns/100ps` | Runs | Runs | Runs |
| VeeR-EL2 | Skipped | Skipped | Runs | Runs |
| OpenTitan | Skipped | Skipped | Runs | Skipped |
| VeeR-EH1 | Skipped | Skipped | Runs | Runs |
| VeeR-EH2 | Skipped | Skipped | Runs | Skipped |
| XuanTie-E902 | Runs | Runs | Runs | Runs |
| XuanTie-E906 | Runs | Runs | Runs | Runs |

- C910: only `tb.v` has a `` `timescale ``, and kirimasim stops when some design elements have one and others do not. The option gives the others the time scale of `tb.v`.
- VeeR-EL2, VeeR-EH1 and VeeR-EH2 on kirimasim: the testbenches read the program with `$readmemh` into an associative array, which kirimasim 0.6.1 does not implement.
- VeeR-EL2 and VeeR-EH1 on Icarus: Icarus reports syntax errors at assignment patterns with `default:`, in a `localparam int` array of `el2_pic_ctrl.sv` and of `pic_ctrl.sv`, and in the testbench of VeeR-EL2.
- VeeR-EH2 on Icarus: Icarus reports a syntax error at the parameter `pt` of a struct type, which an assignment pattern with member names sets (`eh2_param.vh`).
- OpenTitan on kirimasim: kirimasim stops where `scanmode`, an implicit net of one bit, is connected to the port `scanmode_i` of the enum type `mubi4_t` without a cast. With `--compat=vcs`, which W4 does not use, it stops instead at a part-select whose lower bound calls the function `prim_util_pkg::vbits`, which it reports as not implemented.
- OpenTitan on Icarus: Icarus reports a syntax error at an assignment pattern with member names in a `localparam` of a struct type (`ibex_pkg.sv`), and a malformed `` `define `` at a macro argument whose default is a string (`dv_macros.svh`).
- OpenTitan on Xezim: Xezim stops before the first cycle, and reports an array dimension of size zero from an indexed part-select of zero width.
- VeeR-EH2 on Xezim: with `hello`, Xezim prints nothing after its banner for more than ten minutes. A sample of the process shows it in its event loop.
- Lyra: the runner has a model of it since 2026-12-12. At the pinned commit, Lyra's `src/lyra/cli/main.cpp` registers the standard options of slang's driver, as kirimasim does, so Lyra gets the same `-I`, `-D` and `--single-unit`, and C910 gets `--timescale=1ns/100ps` on it too. Lyra runs only on x86-64 Linux, so it has not run W4 yet; its first check runs on the maintainer's Linux machine, as for W2.
- The cycle counts with `+iterations=1` agree within one cycle: C906 `memcpy` 19,222 on Verilator and Icarus and 19,221 on kirimasim and Xezim; C910 `memcpy` 10,197 and 10,196; VeeR-EL2 `dhry` 16,751 on both. In stage 2, XuanTie-E902 `memcpy` 24,100 on Verilator and Icarus and 24,099 on kirimasim and Xezim; XuanTie-E906 `memcpy` 32,170 and 32,169; VeeR-EH1 `dhry` 13,990 on Verilator and Xezim. OpenTitan (`sha` 433,515, `aes` 428,316, `rsa` 440,313) and VeeR-EH2 (`dhry` 12,820, `dhry_mt` 13,662) ran on Verilator alone. At RTLMeter's counts Verilator gives `expectedCycles` exactly for all eleven measured tests.
- OpenTitan and VeeR-EH2 run on Verilator alone, so a session has only a two-state table for them.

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
- Lyra: `build --top <top> --single-unit`, then the program that it writes, as in W2.

No simulator gets an option that changes initial values, such as `XEZIM_INIT_ZERO=1` (P7). VeeR-EL2, VeeR-EH1, VeeR-EH2 and OpenTitan get the define `VERILATOR` on every simulator: RTLMeter's copies run on Verilator, which defines it, and the code then leaves out parts that Verilator does not run, such as a class with constraints, `std::randomize` and some assertions. So every simulator runs the code that Verilator runs (P7 A). Each list gives the reason for its design.

## Run

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe lyra=/path/to/lyra --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe ... --measure --runs 5 --out results/<date>-linux-x86_64-w4
```

The runner writes `results.json` and `summary.md` after each case. Each run's cycle count is in `results.json`. The summary has the four-state simulators (kirimasim, Icarus, Xezim) and the two-state one (Verilator) in separate tables (principle 4).

## Dhrystone

The `dhry` tests of VeeR-EL2, VeeR-EH1 and VeeR-EH2, and `dhry_mt` of VeeR-EH2, run program images of Dhrystone 2.1 that RTLMeter provides. Only the simulators' seconds and memory are reported, never DMIPS or another Dhrystone figure, and a W4 summary starts with that notice. The Dhrystone sources in the repositories of the three cores have no licence line (P5 A); for VeeR-EH1 and VeeR-EH2 this was checked on 2026-12-12 at the commits that `origin` names.

## Not confirmed

- Whether every simulator gives the expected cycles at RTLMeter's counts, and how long that takes: the trials ran `+iterations=1`, and Verilator alone ran the full counts. The first measured session shows it.
- Whether Lyra runs the designs with these options, and whether C910 needs `--timescale` on it: a `--check` on the maintainer's Linux machine shows it.
- The licence of each prebuilt program, and of Dhrystone 2.1 (see the proposal).
- Where Xezim 0.11.7 stops with VeeR-EH2, and which array its error with OpenTitan names: a run with more of Xezim's diagnostics shows it.
- Whether the pinned Icarus 13.0 passes XuanTie-E902 and XuanTie-E906, and whether the W4 leg of the Ubuntu CI fits its limit of 120 minutes: the first run of that leg shows it.
