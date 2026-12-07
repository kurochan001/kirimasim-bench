# M2b interface result on the WSL2 machine, 2026-12-08

[日本語](m2b-wsl2-result.ja.md) · The English text is the main version; the Japanese version follows it, and where they differ, this text holds.

## Toolchains

| Command | Result |
| --- | --- |
| `riscv64-unknown-elf-gcc --version` | GCC 13.2.0; `-dumpmachine` is `riscv64-unknown-elf`. |
| `riscv32-unknown-elf-gcc --version` | The command exists, but reports the same GCC 13.2.0 and `riscv64-unknown-elf` target. A distinct rv32 GCC is not confirmed. |
| `clang --target=riscv32 --version` | Ubuntu clang 20.1.8; target `riscv32`. |

## Sources checked

- `docs/notes/m2-proposal.md`.
- kirimasim's `docs/BENCHMARKS.md` and `tools/coremark_profile.py`.
- OpenROAD-flow-scripts at `404977691e8496126a607dba4398b91b5a770326`.
- The P3 exit input set recorded by kirimasim. The SHA-256 of `tb.sv` is `1b21d828813b6aeb262051eae78ae68264a9e21f1c7f044ff2982b52553306a4`, and the SHA-256 of `ram.hex` is `6af83d1f86eec882a9ef5791872d7520b82dc86367bab922d60a8277b8804e98`.
- All 37 RTL files in that input set match the OpenROAD snapshot byte for byte.

## Firmware interface

### Image format and loading

- The image is a hexadecimal memory file read by `$readmemh`.
- It contains 32-bit words for `logic [31:0] mem [0:65535]`.
- The initial block reads `+image` into `mem`; the default file name is `ram.hex`.

### Memory map

| Address | Use |
| --- | --- |
| `0x00100000` to `0x0013ffff` | 256 KiB RAM. The core boots at `0x00100000`. |
| `0x00020000` | One output byte, written by the firmware. |
| `0x00020004` | Firmware exit. The testbench prints the exit code and cycle count, then finishes. |
| `0x00020008` | Read of the current cycle count. |

### Result output

- The firmware prints its result by writing bytes to `0x00020000`.
- A write to `0x00020004` ends the run and prints `firmware exit <code> cycles <count>`.
- The recorded CoreMark output has five CRC lines and one firmware exit line.

### Work count

- The testbench accepts `+image` and `+cycles`.
- It does not accept `+n` and does not pass a work count to the firmware.
- `+cycles` is an execution limit, not a work count.
- Using the difference from a run with 1 therefore needs a changed or new testbench, and a firmware interface for the count.

## Not run

- No firmware was built.
- No simulator was run.
- No timing session was run or committed.
- `main`, the lock file and the designs were not changed.
