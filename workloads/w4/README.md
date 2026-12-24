# W4: processors from RTLMeter (M5)

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This directory holds the design lists of W4 and the cycle counter that its runs use ([proposal](../../docs/notes/rtlmeter-proposal.md), approved on 2026-12-12; [stage 3 proposal](../../docs/notes/rtlmeter-stage3-proposal.md), approved on 2026-12-12). The designs, their testbenches and their prebuilt programs come from Verilator's RTLMeter, <https://github.com/verilator/rtlmeter>, at `426a12ccd3bd78dbdfe6ea2785a0f1c301eca2c0`. They are fetched from that commit and checked by SHA-256; no file of them is copied here.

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
| `xiangshan_mini_chisel6.toml` | XiangShan, configuration `mini-chisel6` | 3 | MulanPSL-2.0 | `dhry` | 975 | 341,981 |
| `vortex_mini.toml` | Vortex, configuration `mini` | 3 | Apache-2.0 and SHL-0.51 | `sgemm`; `saxpy` | 3 each | 4,186,488; 3,846,786 |

- The count and the expected cycles are RTLMeter's own, from each descriptor.
- Each list also has the test `hello`, which takes no count and is only checked, never measured.
- The licence files that each descriptor names were read at the pinned commit on 2026-12-12: each is the Apache License 2.0, except XiangShan's. A search of the folders of the designs of stages 1 and 2 and of Vortex, and of the files of XiangShan that W4 uses, found no text of the GPL, the LGPL or the EUPL. Each list names the design's origin repository and commit.
- XiangShan's `LICENSE-XiangShan` is the Mulan Permissive Software License, Version 2, in Chinese and in English. Its English text was read on 2026-12-12: it grants copyright and patent licences, asks a distributor to give the licence and keep the notices, has no copyleft term, and does not take effect by an agreement. It says that the Chinese text holds where the two differ, and that text was not read.
- Ten files of OpenTitan's debug module (`dm_*.sv`, `dmi_*.sv` and `debug_rom*.sv`) carry the Solderpad Hardware License 0.51 in their headers. That licence was read on 2026-12-12: it is based on the Apache License 2.0, does not take effect by an agreement, and lets a licensee treat the work as licensed under the Apache License 2.0. Twenty-one files of Vortex's floating-point unit, under `src/fpnew/`, carry it too. No other design folder names it.
- The descriptors of stages 1 and 2 list no C++ files, and a search of the folders of stage 2 found no `import "DPI-C"`. Those of stage 3 list C++ files; see "C++ and DPI-C".

## The simulators

Checked on 2026-12-12 on a macOS arm64 machine, with `+iterations=1`, with kirimasim 0.6.1, a local Icarus Verilog 14.0 (devel) build, Verilator 5.054 and Xezim 0.11.7. On 2026-12-12 the Ubuntu CI passed the same check of stage 1 with the pinned Icarus 13.0, Verilator 5.054, kirimasim 0.6.1 and Xezim 0.11.7, with the same cycle counts, within the job's limit of 120 minutes. W4 then got a leg of its own in the Ubuntu CI, so that it has that limit to itself. On 2026-12-12 that leg passed stages 1 and 2 in about 40 minutes with the same cycle counts, and the pinned Icarus 13.0 passed XuanTie-E902 and XuanTie-E906. Stage 3 was checked on 2026-12-12 on the same macOS machine, with the pinned Icarus 13.0 built there, and has a leg of its own in the Ubuntu CI. On 2026-12-12 that leg passed in about 30 minutes, Verilator's build of XiangShan included, with the same cycle counts, and the Xezim job passed XiangShan on Ubuntu too.

The pins moved to kirimasim 0.7.1 and Xezim 0.11.8 on 2026-12-24. The checks of that day, with `+iterations=1` on x86-64 Linux outside CI:

- kirimasim 0.7.1 passed the four XuanTie cores and XiangShan, with the same cycle counts as 0.6.1. Its native mode passed C906, E902 and E906. On C910 the C++ compiler that it starts ran out of memory on that machine, which has 8 GB. XiangShan was not run in that mode.
- Xezim 0.11.8 passed every design that 0.11.7 passed, with the same cycle counts, and VeeR-EH2 too.
- The skips of kirimasim, and those of Xezim for OpenTitan and Vortex, still hold.

XiangShan's C++ code asks for 8 GB of address space at once, which that machine refused, so there it ran with a small library that asks without reserving the memory.

The table shows the pinned versions. CI passed on Ubuntu with them on the same day, Icarus Verilog included. Lyra has not run W4.

| Design | kirimasim | Icarus Verilog | Verilator | Xezim |
| --- | --- | --- | --- | --- |
| XuanTie-C906 | Runs | Runs | Runs | Runs |
| XuanTie-C910 | Runs, with `--timescale=1ns/100ps` | Runs | Runs | Runs |
| VeeR-EL2 | Skipped | Skipped | Runs | Runs |
| OpenTitan | Skipped | Skipped | Runs | Skipped |
| VeeR-EH1 | Skipped | Skipped | Runs | Runs |
| VeeR-EH2 | Skipped | Skipped | Runs | Runs |
| XuanTie-E902 | Runs | Runs | Runs | Runs |
| XuanTie-E906 | Runs | Runs | Runs | Runs |
| XiangShan `mini-chisel6` | Runs | Skipped | Runs | Runs |
| Vortex `mini` | Skipped | Skipped | Runs | Skipped |

- C910: only `tb.v` has a `` `timescale ``, and kirimasim stops when some design elements have one and others do not. The option gives the others the time scale of `tb.v`.
- C906, C910, E902 and E906 on kirimasim: an initial block of `tb.v` declares a variable with an initializer and without the keyword `static`, which kirimasim reports as an error since 0.6.2 (IEEE 1800-2023, 6.21). The lists give it `-Wno-error=explicit-static`, which makes it a warning again. The variable is static either way.
- VeeR-EL2, VeeR-EH1 and VeeR-EH2 on kirimasim: the testbenches read the program with `$readmemh` into an associative array, which kirimasim does not implement, in 0.7.1 too.
- VeeR-EL2 and VeeR-EH1 on Icarus: Icarus reports syntax errors at assignment patterns with `default:`, in a `localparam int` array of `el2_pic_ctrl.sv` and of `pic_ctrl.sv`, and in the testbench of VeeR-EL2.
- VeeR-EH2 on Icarus: Icarus reports a syntax error at the parameter `pt` of a struct type, which an assignment pattern with member names sets (`eh2_param.vh`).
- OpenTitan on kirimasim: kirimasim, 0.7.1 too, stops where `scanmode`, an implicit net of one bit, is connected to the port `scanmode_i` of the enum type `mubi4_t` without a cast. With `--compat=vcs`, which W4 does not use, 0.6.1 stopped instead at a part-select whose lower bound calls the function `prim_util_pkg::vbits`, which it reported as not implemented.
- OpenTitan on Icarus: Icarus reports a syntax error at an assignment pattern with member names in a `localparam` of a struct type (`ibex_pkg.sv`), and a malformed `` `define `` at a macro argument whose default is a string (`dv_macros.svh`).
- OpenTitan on Xezim: Xezim stops, and 0.11.8 reports an indexed part-select of zero width.
- VeeR-EH2 on Xezim: 0.11.7 printed nothing after its banner for more than ten minutes, and 0.11.8 runs it.
- XiangShan and Vortex on Icarus: their testbenches call C++ files through `import "DPI-C"`, at which the pinned Icarus 13.0 reports a syntax error. This was checked with a small example of our own.
- Vortex on kirimasim: kirimasim, 0.7.1 too, stops in `VX_cache_wrap.sv` and other files, where the macro `UNUSED_VAR` applies `$bits` to a name through an element of an array of interfaces, and reports that hierarchical references are not allowed in calls to `$bits`.
- Vortex on Xezim: from time 5, Xezim prints the design's own messages "missed mshr replay" and "invalid write enable mask", and `hello` had not ended after more than ten minutes, at 103,516 cycles, where Verilator ends it at 40,897. With 0.11.8 it had not ended after 15 minutes either.
- Lyra: the runner has a model of it since 2026-12-12. At the pinned commit, Lyra's `src/lyra/cli/main.cpp` registers the standard options of slang's driver, as kirimasim does, so Lyra gets the same `-I`, `-D` and `--single-unit`, and C910 gets `--timescale=1ns/100ps` on it too. Lyra runs only on x86-64 Linux, so it has not run W4 yet; its first check runs on the maintainer's Linux machine, as for W2.
- The cycle counts with `+iterations=1` agree within one cycle: C906 `memcpy` 19,222 on Verilator and Icarus and 19,221 on kirimasim and Xezim; C910 `memcpy` 10,197 and 10,196; VeeR-EL2 `dhry` 16,751 on both. In stage 2, XuanTie-E902 `memcpy` 24,100 on Verilator and Icarus and 24,099 on kirimasim and Xezim; XuanTie-E906 `memcpy` 32,170 and 32,169; VeeR-EH1 `dhry` 13,990 on Verilator and Xezim. OpenTitan (`sha` 433,515, `aes` 428,316, `rsa` 440,313) and VeeR-EH2 (`dhry` 12,820, `dhry_mt` 13,662) ran on Verilator alone. At RTLMeter's counts Verilator gives `expectedCycles` exactly for all eleven measured tests. In stage 3, XiangShan `dhry` 39,337 on Verilator and kirimasim and 39,336 on Xezim, and `hello` 4,804 and 4,803; Vortex (`sgemm` 1,395,496, `saxpy` 1,282,262) ran on Verilator alone. At RTLMeter's counts Verilator gives `expectedCycles` exactly for the three measured tests of stage 3 too. On 2026-12-13 a trial on macOS ran every simulator at RTLMeter's counts, and every case that ended came within one cycle of `expectedCycles`: Icarus gave it exactly, kirimasim gave one cycle fewer on the four XuanTie cases and exactly on XiangShan, and Xezim gave one cycle fewer on each case it ended but VeeR-EH1 `dhry`, where it gave it exactly. Xezim did not end VeeR-EL2 `dhry` within 10 hours. A [note](../../docs/notes/w4-full-count-trial-2026-12-13.md) gives the counts, and the seconds as reference values.
- OpenTitan and Vortex run on Verilator alone, so a session has only a two-state table for them.

## The lists

Each list holds the settings of kirimasim-bench and what RTLMeter's `descriptor.yaml` says, written into TOML so that no YAML package is needed (P4 A).

- Ours: the name, the design and its configuration, the pinned commit, the licence that was read, the pass lines of RTLMeter's `tests/post.bash`, a notice, the defines and options for each simulator with their reasons, the skips with theirs, the tests that are used, and the cycle counts recorded with `+iterations=1` (`cycles_small`).
- From the descriptor: its SHA-256, the top module and the main clock, the source and include files in order with their SHA-256, the defines, the licence files, the origin repositories, and for each test its count, its expected cycles and its program files. A design of stage 3 also has its C++ files, `cpp_sources` and `cpp_includes`, with their SHA-256, and their defines, `cpp_defines`.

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

The trials agree with this. Where a simulator differs from Verilator, it counts one cycle fewer, never more, and the difference stays one cycle at every count: XuanTie-C906 `memcpy` gives 19,221 against 19,222 with `+iterations=1` and 2,694,374 against 2,694,375 at RTLMeter's count, and XuanTie-E902 `memcpy` is still one cycle short after 54,683,189 cycles. A design that ran differently would drift further apart as the count grows. Every run that ended printed the lines that make it pass, and the cycle count has no part in that. Whether the last edge is counted also depends on the testbench: Xezim gives VeeR-EH1, and kirimasim gives XiangShan, the exact count at both counts. On 2026-12-13 a probe of the counter, which was not committed, showed that the difference is that last edge, with `+iterations=1`. In XuanTie-C906 and XuanTie-E902 `memcpy`, `$finish` falls at the time of a rising edge. Verilator and Icarus count that edge. kirimasim and Xezim run `$finish` before the clock rises, so the clock is still low at the end. All four count every earlier edge alike. In XiangShan `hello`, `$finish` also falls on a rising edge: Verilator and kirimasim count it, and Xezim ends after the clock rises but before the counter sees it. In VeeR-EH1 `dhry`, `$finish` falls between two rising edges, so Verilator and Xezim agree. The other cases, and RTLMeter's counts, were not probed; their difference is the same one cycle.

## The result line

The testbenches print nothing that all designs share, so the runner makes the line from the output (P6 A): `<list>_<test> n=<count> pass=1`, where the count is the one the testbench printed as `Iterations: <count>`, and `pass=1` means that every pass line of the list is in the output, which is RTLMeter's own check. `hello` takes no count; its line is `<list>_hello pass=1`.

## The commands

The runner gives each simulator the same files, include folders and defines, with the defines `__RTLMETER_MAIN_CLOCK` and those of the list, and the folder `rtl/` for the counter:

- kirimasim: `--top=<top> --single-unit`, as in W2.
- Icarus Verilog: `iverilog -g2012 -s <top>`, then `vvp -n`.
- Verilator: `--binary --timing --threads 1 -Wno-fatal`, as in W1 and W2. The descriptor's own options of Verilator, `--autoflush` and lint options, are not used (P7).
- Xezim: `--no-cache --max-time 1000s -s <top>`, as in W1 and W2.
- Lyra: `build --top <top> --single-unit`, then the program that it writes, as in W2.

No simulator gets an option that changes initial values, such as `XEZIM_INIT_ZERO=1` (P7). VeeR-EL2, VeeR-EH1, VeeR-EH2, OpenTitan and Vortex get the define `VERILATOR` on every simulator: RTLMeter's copies run on Verilator, which defines it, and the code then leaves out parts that Verilator does not run, such as a class with constraints, `std::randomize` and some assertions. Vortex defines its macros, such as `UNUSED_VAR`, only when it is defined. So every simulator runs the code that Verilator runs (P7 A). Each list gives the reason for its design.

## C++ and DPI-C

The testbenches of XiangShan and Vortex call C++ files through DPI-C: XiangShan's model its memory, flash and SD card, and Vortex's its memory. Each simulator gets the same C++ files, include folders and defines of the list, in the way its documents describe ([stage 3 proposal](../../docs/notes/rtlmeter-stage3-proposal.md), S3 A):

- Verilator: the C++ files on its command line, and each flag with `-CFLAGS`; it compiles them into its model, as RTLMeter does.
- kirimasim: the runner builds the C++ files into one shared library with `c++ -shared -fPIC -std=c++17 -O2` (`$CXX` in place of `c++` when it is set), as a build step, and passes it with `-sv_lib`.
- Xezim: the C++ files in its file list, and the flags in one `-CFLAGS`; it compiles them with its own `svdpi.h` (its `docs/dpi-guide.md`).
- Lyra: each C++ file with `--dpi-link`. Lyra has no option for their flags.
- Icarus Verilog: skipped, as above.

Vortex's `memory.cpp` includes `svdpi.h`. That header comes from IEEE 1800 (Annex I), so this repository keeps no copy of it. Verilator and Xezim use their own. For the library that the runner builds for kirimasim, `--dpi-include kirimasim=<folder>` names the folder of kirimasim's own copy, which is `include` in kirimasim's release and `src/kernel/include/` in its source. Vortex is skipped on kirimasim, and XiangShan's C++ files include no `svdpi.h`, so the CI does not use the option.

## Run

```sh
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record
python3 tools/run_w4.py --exe lyra=/path/to/lyra --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --exe xezim=/path/to/xezim --check
python3 tools/run_w4.py --exe kirimasim=/path/to/kirimasim --dpi-include kirimasim=/path/to/kirimasim-0.7.1/include \
  --list workloads/w4/vortex_mini.toml --check
python3 tools/run_w4.py --exe verilator=/path/to/verilator --record --slow
python3 tools/run_w4.py --exe ... --mode all --measure --out results/<date>-linux-x86_64-w4
```

The runner writes `results.json` and `summary.md` after each case. Each run's cycle count is in `results.json`. The tables show the seconds for 1,000 clock cycles; the [method](../../docs/METHOD.md) explains them.

## The two counts

RTLMeter chose its counts for Verilator. At those, one run takes some of the other simulators hours ([trial of 2026-12-13](../../docs/notes/w4-full-count-trial-2026-12-13.md)). So nine tests have a smaller count, `count_slow`, for the simulators that do not compile the design ([review](../../docs/notes/plan-review-2026-12-24.md), R3).

| Test | RTLMeter's count | Smaller count | Its cycles |
| --- | --- | --- | --- |
| XuanTie-C906 `memcpy` | 7,000 | 500 | 211,422 |
| XuanTie-C910 `memcpy` | 900 | 30 | 17,881 |
| XuanTie-E902 `memcpy` | 60,000 | 1,000 | 934,189 |
| XuanTie-E906 `memcpy` | 21,000 | 700 | 545,264 |
| VeeR-EL2 `dhry` | 17,500 | 60 | 36,991 |
| VeeR-EH1 `dhry` | 38,000 | 1,000 | 312,493 |
| VeeR-EH2 `dhry` | 7,700 | 100 | 37,916 |
| VeeR-EH2 `dhry_mt` | 6,300 | 100 | 43,135 |
| XiangShan `dhry` | 975 | 20 | 45,487 |

- The cycles were recorded on 2026-12-24 with Verilator 5.054, whose count is exact. The other simulators may differ by one cycle, as at the other counts.
- The counts aim at runs of less than ten minutes, by the speeds of the trial. XiangShan is the exception: in the trial's conditions, a run with `+iterations=1` alone would take kirimasim about 12 minutes.
- OpenTitan and Vortex have no smaller count, because they run on Verilator alone.

## Dhrystone

The `dhry` tests of VeeR-EL2, VeeR-EH1 and VeeR-EH2, and `dhry_mt` of VeeR-EH2, run program images of Dhrystone 2.1 that RTLMeter provides. Only the simulators' seconds and memory are reported, never DMIPS or another Dhrystone figure, and a W4 summary starts with that notice. The Dhrystone sources in the repositories of the three cores have no licence line (P5 A); for VeeR-EH1 and VeeR-EH2 this was checked on 2026-12-12 at the commits that `origin` names. XiangShan's `dhry` runs a program image of Dhrystone 2.2 with the same notice; the licence of its source is not confirmed.

## Not confirmed

- Why Xezim runs VeeR-EL2 `dhry` at about 77 cycles a second, a tenth or less of its speed on VeeR-EH1, so that it did not end RTLMeter's count within 10 hours: more of Xezim's diagnostics, or a later version, shows it.
- How long each simulator takes at RTLMeter's counts on a quiet machine: the reference values of 2026-12-13 come from a machine that ran other work. The first measured session shows it.
- Whether Lyra runs the designs with these options, and whether C910 needs `--timescale` on it: a `--check` on the maintainer's Linux machine shows it.
- The licence of each prebuilt program, and of Dhrystone 2.1 (see the proposal).
- Which part-select Xezim's error with OpenTitan names: a run with more of Xezim's diagnostics shows it.
- Whether kirimasim's native mode builds C910 and XiangShan where there is more memory: a run on the maintainer's machine shows it.
- Whether Lyra runs XiangShan and Vortex with `--dpi-link`: a `--check` on the maintainer's Linux machine shows it.
- Whether a timed run of Xezim includes the compile of the C++ files of XiangShan or loads them from its cache: the first measured session shows it.
- Why Xezim reports errors with Vortex: a later version or more of its diagnostics shows it.
- The licences of XiangShan's Dhrystone 2.2 and of Vortex's programs: their sources at the commits that `origin` names show them.
