#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run the M2b processor workload: record, check, or measure.

The runner reads workloads/w2.toml, fetches the pinned Ibex RTL, builds the
firmware image, and builds the design for each selected simulator. --record
prints the result line without comparing it; --check compares the line for
+n=1 with expected_small; --measure times each mode as docs/METHOD.md
describes, and writes results.json and summary.md after each of them. CI uses
--check and keeps no timing.

    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --measure --mode all \\
        --out results/<date>-linux-x86_64-w2

workloads/w2-coremark.toml is the CoreMark case (docs/notes/coremark-proposal.md):
give it with --config. CoreMark is a trademark of EEMBC. Its six core files
are fetched unchanged at the pinned commit; the port is ours. The result line
is made from CoreMark's own validation lines, and CoreMark's line of
iterations per second is never kept: only the simulators' seconds are
measured, never a CoreMark score.
"""

import argparse
import hashlib
import importlib.util
import sys
import tomllib
import urllib.request
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def helper(name):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUN_SESSION = helper("run_session")
BUILD_W2 = helper("build_w2")


def raw_url(repository: str, commit: str, path: str) -> str:
    owner_repo = repository.removesuffix(".git").removeprefix("https://github.com/")
    return f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{path}"


def verify_file(path: Path, expected: str) -> None:
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"{path}: SHA-256 {actual}, expected {expected}")


def fetch_rtl(config: dict, cache: Path) -> list[Path]:
    """The RTL files at the pinned commit, fetched into cache and checked."""
    return fetch_files(config["source_repository"], config["source_commit"], config["source_prefix"],
                       config["rtl"], cache)


def fetch_files(repository: str, commit: str, prefix: str, entries: list, cache: Path) -> list[Path]:
    """Files of a repository at a pinned commit, fetched into cache and checked by SHA-256."""
    base = cache / commit
    paths = []
    for entry in entries:
        target = base / entry["path"]
        if not target.exists():
            url = raw_url(repository, commit, f"{prefix}/{entry['path']}" if prefix else entry["path"])
            try:
                with urllib.request.urlopen(url, timeout=60) as response:
                    content = response.read()
            except OSError as error:
                raise SystemExit(f"{entry['path']}: cannot fetch {url}: {error}") from error
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        verify_file(target, entry["sha256"])
        paths.append(target.resolve())
    return paths


def firmware_sources(config: dict, source: Path, cache: Path) -> dict:
    """Check the firmware's files, and return what build_w2.build needs beyond the defaults.

    workloads/w2.toml names start.S, main.c and linker.ld by fixed keys. A
    workload with [[firmware.files]] lists its own files instead, and one with
    [coremark] adds CoreMark's core files, fetched at their pinned commit."""
    firmware = config["firmware"]
    if "files" not in firmware:
        for key, name in (("start_sha256", "start.S"), ("main_sha256", "main.c"),
                          ("linker_sha256", "linker.ld")):
            verify_file(source / name, firmware[key])
        return {}
    for entry in firmware["files"]:
        verify_file(source / entry["path"], entry["sha256"])
    own = [source / entry["path"] for entry in firmware["files"] if entry["path"] != "linker.ld"]
    compile = [path for path in own if path.suffix in (".S", ".c")]
    headers = [path for path in own if path.suffix == ".h"]
    include = [source]
    if "coremark" in config:
        coremark = config["coremark"]
        core = fetch_files(coremark["repository"], coremark["commit"], "", coremark["files"], cache)
        compile += [path for path in core if path.suffix == ".c"]
        headers += [path for path in core if path.suffix == ".h"]
        include.append(cache / coremark["commit"])
    return {"compile": compile, "headers": headers, "include": include}


def plusargs(image: Path, count: int, cycles: int) -> list[str]:
    return [f"+image={image}", f"+n={count}", f"+cycles={cycles}"]


def model(tool: str, exe: str, config: dict, testbench: Path, rtl: list[Path], work: Path,
          image: Path, count: int, cycles: int, options=()):
    """The build steps and the run command of one simulator, with the options of a mode."""
    args = plusargs(image, count, cycles)
    files = [str(testbench), *map(str, rtl)]
    if tool == "kirimasim":
        return None, [exe, *options, "--single-unit", *files, *args]
    if tool == "icarus":
        compiled = work / "image.vvp"
        steps = [[exe, "-g2012", *options, "-s", config["top"], "-o", str(compiled), *files]]
        return steps, [str(Path(exe).with_name("vvp")), "-n", str(compiled), *args]
    if tool == "verilator":
        steps = [[exe, "--binary", "--timing", *options, "-Wno-fatal", "--top-module", config["top"],
                  "--Mdir", str(work / "obj"), *files]]
        return steps, [str(work / "obj" / "Vtop"), *args]
    if tool == "lyra":
        steps = [[exe, "build", *options, "--top", config["top"], "--single-unit", "--cache-dir", str(work / "cache"),
                  "-o", str(work / "program"), *files]]
        return steps, [str(work / "program"), *args]
    if tool == "xezim":
        xezim = RUN_SESSION.adapter("xezim")
        return None, [exe, *xezim.OPTIONS, *options, "-s", config["top"], *files, *args]
    raise SystemExit(f"no W2 model for {tool}")


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)


# CoreMark's validation lines, and the names they take in the result line.
COREMARK_FIELDS = (("Iterations", "n"), ("seedcrc", "seedcrc"), ("[0]crclist", "crclist"),
                   ("[0]crcmatrix", "crcmatrix"), ("[0]crcstate", "crcstate"), ("[0]crcfinal", "crcfinal"))


def coremark_line(stdout: str, name: str) -> str | None:
    """One line made from CoreMark's validation lines, or None if one is missing."""
    values = {}
    for line in stdout.splitlines():
        key, colon, value = line.partition(":")
        if colon:
            values.setdefault(key.strip(), value.strip())
    if not all(key in values for key, _ in COREMARK_FIELDS):
        return None
    return name + " " + " ".join(f"{label}={values[key].removeprefix('0x')}" for key, label in COREMARK_FIELDS)


def without_scores(text: str) -> str:
    """The text without CoreMark's line of iterations per second, which is never kept."""
    return "".join(line for line in text.splitlines(keepends=True) if not line.startswith("Iterations/Sec"))


def line_reader(config: dict):
    """How the result line of a workload is read from a run's output."""
    return coremark_line if config.get("output") == "coremark" else result_line


def w2_adapter(mode, config: dict, rtl: list[Path], image: Path, cycles: int):
    """The W1 measurement interface, backed by the processor model of W2."""
    def build(exe, design, work):
        return model(mode.tool, exe, config, design, rtl, work, image, 1, cycles,
                     RUN_SESSION.options_of(mode, work))[0]

    def command(exe, design, work, n):
        return model(mode.tool, exe, config, design, rtl, work, image, n, cycles,
                     RUN_SESSION.options_of(mode, work))[1]

    return SimpleNamespace(build=build, command=command, result_line=line_reader(config))


def case_of(config: dict, count: int | None = None) -> dict:
    """The case of a W2 workload: with the counts of its list, or with one count for every mode."""
    keys = ("name", "count", "expected", "expected_small", "count_slow", "expected_slow", "unit", "per")
    case = {key: config[key] for key in keys if key in config}
    if count is None or count == config.get("count"):
        return case
    lines = {1: config["expected_small"], config.get("count_slow"): config.get("expected_slow")}
    if not lines.get(count):
        raise SystemExit(f"{config['name']} has no expected line for a count of {count}; --record prints it")
    case.update({"count": count, "expected": lines[count]})
    for key in ("count_slow", "expected_slow"):
        case.pop(key, None)
    return case


def measure_session(config: dict, config_path: Path, testbench: Path, rtl: list[Path], image: Path,
                    cycles: int, case: dict, modes: list, executables: dict, info: dict, out: Path) -> int:
    """A timed W2 session, written in the same shape as a W1 session, after each mode."""
    RUN_SESSION.Session.new_folder(out)
    workload = {"name": config["name"], "config_sha256": RUN_SESSION.sha256_of(config_path),
                "testbench_sha256": config["testbench_sha256"], "image_sha256": RUN_SESSION.sha256_of(image),
                "source_commit": config["source_commit"]}
    if "coremark" in config:
        workload["coremark_commit"] = config["coremark"]["commit"]
    session = RUN_SESSION.Session(out, workload, info, modes, [config["notice"]] if config.get("notice") else ())
    results, failed, text = {}, False, ""
    for mode in modes:
        record = RUN_SESSION.measure(w2_adapter(mode, config, rtl, image, cycles), executables[mode.tool],
                                     RUN_SESSION.counted(case, mode), testbench, info["runs"],
                                     info["timeout_seconds"], **RUN_SESSION.conditions(info, mode))
        if "diagnostics" in record:
            record["diagnostics"] = without_scores(record["diagnostics"])
        results[mode.name] = {case["name"]: record}
        if "error" in record:
            failed = True
            print(f"{case['name']}: {mode.display}: {record['error']}", file=sys.stderr)
        # Written after each mode, so that a restart keeps the ones that
        # finished (docs/notes/m2b-rerun-proposal.md, P4).
        waiting = [m.name for m in modes if m.name not in results]
        text = session.write([case], results, f"{len(results)} of {len(modes)} modes finished; "
                                              f"not run yet: {', '.join(waiting)}" if waiting else None)
    print(text, end="")
    return 1 if failed else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    RUN_SESSION.add_options(parser)
    parser.add_argument("--config", type=Path, default=ROOT / "workloads/w2.toml")
    parser.add_argument("--testbench", type=Path)
    parser.add_argument("--gcc", default="riscv64-unknown-elf-gcc")
    parser.add_argument("--objcopy")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/w2")
    parser.add_argument("--firmware-out", type=Path,
                        help="where the image is built (default: the workload's build, or workloads/w2/build)")
    parser.add_argument("--no-build", action="store_true", help="use an existing ram.hex")
    parser.add_argument("--count", type=int, help="one count for every mode (default: the counts of the list)")
    parser.add_argument("--cycles", type=int)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", action="store_true", help="print the result line without comparing it")
    action.add_argument("--check", action="store_true", help="compare the +n=1 line with expected_small")
    action.add_argument("--measure", action="store_true", help="run a timed session and write results")
    parser.add_argument("--timeout", type=int, help="seconds for one build or run (default 600; 3600 with --measure)")
    args = parser.parse_args(argv)

    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    if config.get("schema") != 1 or config.get("kind") != "processor":
        raise SystemExit("the W2 config needs schema = 1 and kind = \"processor\"")
    cycles = args.cycles if args.cycles is not None else config["cycles"]
    if args.count is not None and not 1 <= args.count <= 0xffffffff:
        parser.error("--count must be a positive 32-bit integer")
    if cycles < 1 or cycles > 0xffffffff:
        parser.error("--cycles must be a positive 32-bit integer")
    if args.check and args.count not in (None, 1):
        parser.error("--check uses +n=1; omit --count or use 1")
    if args.measure and args.count == 1:
        parser.error("--measure needs a count above 1: it times the difference from a run with 1")
    lock = RUN_SESSION.read_lock()
    executables = RUN_SESSION.executables_of(parser, args, lock)
    args.timeout = args.timeout if args.timeout is not None else (3600 if args.measure else 600)
    modes = RUN_SESSION.modes_of(lock, executables, args.mode, "w2")
    if args.measure and args.out is None:
        parser.error("--out is needed with --measure")
    if not config["expected_small"] and not args.record:
        raise SystemExit("expected_small is empty; run --record first")
    case = None if args.record else case_of(config, None if args.check else args.count)
    if args.measure:
        RUN_SESSION.Session.new_folder(args.out.resolve())
    testbench = (args.testbench or ROOT / config["testbench"]).resolve()
    verify_file(testbench, config["testbench_sha256"])
    firmware_source = (ROOT / config["firmware"]["source"]).resolve()
    cache = args.cache.resolve()
    sources = firmware_sources(config, firmware_source, cache)
    rtl = fetch_rtl(config, cache)
    firmware_out = (args.firmware_out or ROOT / config.get("build", "workloads/w2/build")).resolve()
    image = firmware_out / "ram.hex"
    base = config.get("image_base", BUILD_W2.BASE)
    origin = config.get("image_origin", BUILD_W2.ORIGIN)
    if not args.no_build:
        BUILD_W2.build(args.gcc, args.objcopy or BUILD_W2.objcopy_of(args.gcc), firmware_source,
                       firmware_out, base=base, origin=origin, **sources)
    else:
        BUILD_W2.verify(firmware_out, firmware_source, base=base, origin=origin,
                        compile=sources.get("compile"), headers=sources.get("headers", ()))
    if not image.exists():
        raise SystemExit(f"{image} does not exist; build it first or omit --no-build")
    RUN_SESSION.keep_private(executables, cache)
    RUN_SESSION.PRIVATE[str(firmware_out)] = "${FIRMWARE}"
    if args.measure:
        adapters = {name: RUN_SESSION.adapter(name) for name in executables}
        info = RUN_SESSION.session_info(lock, executables, adapters, modes, args)
        return measure_session(config, args.config, testbench, rtl, image, cycles, case, modes, executables,
                               info, args.out.resolve())

    failed = False
    for mode in modes:
        count = 1 if args.check else args.count or config.get(f"count_{mode.speed}", config["count"])
        line, problem = RUN_SESSION.line_of(w2_adapter(mode, config, rtl, image, cycles), executables[mode.tool],
                                            {"name": config["name"]}, testbench, count, args.timeout)
        if problem is None and line is None:
            problem = "no result line"
        if problem is None and args.check and line != config["expected_small"]:
            problem = f"{line!r}, expected {config['expected_small']!r}"
        failed = failed or problem is not None
        print(f"{config['name']}: {mode.display}: " + (without_scores(problem) if problem else line),
              file=sys.stderr if problem else sys.stdout)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
