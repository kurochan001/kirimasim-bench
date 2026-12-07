# M2a result on the WSL2 machine, 2026-12-08

[日本語](m2a-wsl2-result.ja.md) · The English text is the main version; the Japanese version follows it, and where they differ, this text holds.

## Machine and tools

- Ubuntu 24.04.4 LTS, x86-64.
- CPU: AMD Ryzen 9 7950X 16-Core Processor.
- Bazelisk 1.27.0; Bazel 8.4.0.
- Lyra: commit `101094e077f965ac867ba15d385b53bd856c50f2`, built with `bazelisk build //:lyra`.
- Local checks: `.venv/bin/python tools/local_ci.py` passed.

## Command

The private clone path is written as `<lyra>`.

```sh
.venv/bin/python tools/run_session.py \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

## Result

25 of 28 cases passed. Three failed.

| Case | Result |
| --- | --- |
| gate_udp | Build failed: a gate or user-defined primitive instance is not yet supported. |
| fifo_stream | The result line has `pending=x`; expected `pending=1`. |
| uart_loopback | The result line has `errors=x`; expected `errors=0`. |

The first error was:

```text
gate_udp.sv:25:9: error: a gate or user-defined primitive instance is not yet supported
```

The Lyra command that reproduces the first error, with private paths replaced, was:

```sh
<lyra>/bazel-bin/lyra build --top gate_udp \
  --cache-dir <work>/cache -o <work>/program <design>/gate_udp.sv
```

## Not run

- No timing session was run or committed.
- No simulator other than Lyra was run.
- W2 was not run.
- The lock file and the designs were not changed.
