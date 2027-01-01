# Approved open-source tools and uses for kirimasim-bench

[日本語](OPEN_SOURCE_TOOLS.ja.md) · [README](../README.md) · [AI policy](../AI_POLICY.md)

Compare speed and memory only for runs that pass the workload checks. Expected output comes from the workload definition. Measurements and estimates must remain distinguishable.

The table distinguishes minimum requirements (≥), pinned versions and examples of tested configurations. Use each tool only for the purpose shown.

| Tool | Approved use | Conditions and limits | Evidence |
| --- | --- | --- | --- |
| kirimasim, Icarus Verilog, Verilator | Run the supported workloads in the selected simulator modes. | Record executable hashes, host, compiler flags and iteration counts. Require exit status zero and the expected output line. | [Method](METHOD.md) |
| Lyra, Xezim | Exercise the cases supported by each runner. | Check the workload and platform matrix. Give reasons for skips and keep them out of measured results. | [README](../README.md) · [simulators.yml](../.github/workflows/simulators.yml) |
| Python ≥ 3.12, unittest, Ruff | Run the harness checks and verify reports. | Keep runner checks separate from actual simulator sessions. Linux and macOS use different memory accounting. | [local_ci.py](../tools/local_ci.py) · [Method](METHOD.md) |

## Other uses and source access

For an unlisted tool or a different use, [ask the maintainers](https://github.com/kurochan001/kirimasim-bench/issues/new/choose) first. Include the name, version, purpose and proposed evidence. Prior use in CI does not qualify a result as an expected value.

Running a tool grants no permission to inspect or port its source. Do not read GPL, LGPL or EUPL source under any version. Follow the [commercial EDA restrictions and approval process](../AI_POLICY.md).
