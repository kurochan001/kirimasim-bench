# W3: the UVM cases

[日本語](README.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

W3 measures the simulators with UVM ([proposal](../../docs/notes/uvm-proposal.md), stage 1 approved on 2026-12-24). The testbench `uvm_cases.sv` is ours. The library is Accellera UVM 2020.3.2, unchanged; the runner fetches it and checks it, and no copy is kept here.

## Cases

| Case | One unit of work | What its line shows |
| --- | --- | --- |
| `uvm_empty` | None: the cost of starting UVM | The count of errors |
| `uvm_bus` | A transfer from a sequence through a driver, a small register file and a monitor to a scoreboard | Transfers seen, mismatches, a hash of the data, the end time |
| `uvm_ral` | A read or a write of one of 64 registers, through the register model and an adapter on the same bus | The same as `uvm_bus` |
| `uvm_config` | A lookup among 32 settings with wildcards; half of the lookups find nothing | A hash of the values found |
| `uvm_objects` | Two objects from the factory, and a copy, a pack, an unpack and a compare | A hash of the objects |
| `uvm_reports` | A message that the verbosity filters out; after every tenth, one that is printed | The count of messages printed |
| `uvm_rand` | A call of `randomize` with four constraints | The count of calls that met the constraints |

- All cases are in one file and one build. `+UVM_TESTNAME=<case>` chooses a case, and `+n=<count>` its amount of work.
- The stimulus comes from a small generator in the testbench. The same seed gives different values on two simulators, so `randomize` would give them different work.
- `uvm_rand` is the exception. It has a table of its own, and its line has no value that was drawn.
- Every line ends with the count of `UVM_ERROR` and `UVM_FATAL`, which must be 0.

## Running

```sh
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator --check
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator --record
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator \
  --mode all --measure --out results/<date>-linux-x86_64-w3
```

- `--check` runs every case with a count of 1 and compares its line. `--record` prints the lines for 1 and for the count of the mode. `--measure` runs a session as the [method](../../docs/METHOD.md) describes.
- The library goes to `.cache/uvm`. Where accellera.org cannot be reached, fetch the archive that `simulators/lock.toml` names by hand, extract it, and give the folder with `--uvm`.
- On Verilator, `uvm_rand` needs the program z3 on the `PATH`.
- `uvm_reports` prints 300,000 messages with the larger count. The runner keeps them in memory and not in the results.

## Simulators

| Mode | How it runs |
| --- | --- |
| `kirimasim` | From source on every run |
| `kirimasim-saved` | The design is saved once with `--dump-sir=1`, which counts as the build, and each run reads it |
| `verilator` | One build of the library and the cases, then the program |
| `lyra` | As Verilator |
| `xezim` | From source on every run |

Icarus Verilog is skipped: the pinned version compiled none of the tests of kirimasim-uvm-tests.

## What was checked

On 2026-12-24, on x86-64 Linux, outside CI and with UVM 2020.3.1, because that machine could not reach accellera.org:

- Verilator 5.054 and kirimasim 0.7.1 printed the listed lines of the first six cases for a count of 1 and for the larger count.
- kirimasim, its saved mode and Xezim 0.11.8 printed the listed lines of the same cases for a count of 1 and for the smaller count.
- `uvm_rand` ended with every constraint met on all of them, with a count of 1 and of 1,000.

The first run of CI on the same day used UVM 2020.3.2 on Ubuntu with a count of 1. kirimasim, its saved mode, Verilator, Xezim and Lyra printed the listed line of every case.

## Not confirmed

- The lines for the larger and the smaller count with UVM 2020.3.2, and on Lyra. `--record` shows them.
- Whether the counts fit the maintainer's machines. The first session will show it.
