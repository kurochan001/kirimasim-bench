#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run the M2b processor workload: record, check, or measure.

The runner reads workloads/w2.toml, fetches the pinned Ibex RTL, builds the
firmware image, and builds the design for each selected simulator. --record
prints the result line without comparing it; --check compares the line for
+n=1 with expected_small; --measure runs a warm-up and --runs pairs, and
writes results.json and summary.md. CI uses --check and keeps no timing.

    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --measure --out results/<date>-linux-x86_64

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
import json
import sys
import tempfile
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
          image: Path, count: int, cycles: int):
    """The build steps and the run command of one simulator."""
    args = plusargs(image, count, cycles)
    files = [str(testbench), *map(str, rtl)]
    if tool == "kirimasim":
        return None, [exe, "--single-unit", *files, *args]
    if tool == "icarus":
        compiled = work / "image.vvp"
        steps = [[exe, "-g2012", "-s", config["top"], "-o", str(compiled), *files]]
        return steps, [str(Path(exe).with_name("vvp")), "-n", str(compiled), *args]
    if tool == "verilator":
        steps = [[exe, "--binary", "--timing", "--threads", "1", "-Wno-fatal", "--top-module", config["top"],
                  "--Mdir", str(work / "obj"), *files]]
        return steps, [str(work / "obj" / "Vtop"), *args]
    if tool == "lyra":
        steps = [[exe, "build", "--top", config["top"], "--single-unit", "--cache-dir", str(work / "cache"),
                  "-o", str(work / "program"), *files]]
        return steps, [str(work / "program"), *args]
    if tool == "xezim":
        xezim = RUN_SESSION.adapter("xezim")
        return None, [exe, *xezim.OPTIONS, "-s", config["top"], *files, *args]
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


def w2_adapter(tool: str, base, config: dict, testbench: Path, rtl: list[Path], image: Path, cycles: int):
    """The W1 measurement interface, backed by the processor model of W2."""
    def build(exe, design, work):
        return model(tool, exe, config, design, rtl, work, image, 1, cycles)[0]

    def command(exe, design, work, n):
        return model(tool, exe, config, design, rtl, work, image, n, cycles)[1]

    return SimpleNamespace(build=build, command=command, result_line=line_reader(config),
                           DISPLAY=base.DISPLAY, VERSION_OPTION=base.VERSION_OPTION)


def measure_session(config: dict, config_path: Path, testbench: Path, rtl: list[Path], image: Path,
                    count: int, cycles: int, executables: dict, runs: int, timeout: int, out: Path) -> int:
    """A timed W2 session, written in the same shape as a W1 session."""
    for name in ("results.json", "summary.md"):
        if (out / name).exists():
            raise SystemExit(f"{out / name} already exists; keep the recorded session and choose a new --out")
    if out.exists() and not out.is_dir():
        raise SystemExit(f"{out} is not a directory")
    lock_path = ROOT / "simulators/lock.toml"
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    tools = list(executables)
    unknown = sorted(set(tools) - set(lock["tools"]))
    if unknown:
        raise SystemExit(f"tools not in simulators/lock.toml: {', '.join(unknown)}")
    bases = {tool: RUN_SESSION.adapter(tool) for tool in tools}
    case = {"name": config["name"], "count": count, "class": "processor",
            "expected": config["expected_small"] if count == 1 else config["expected"],
            "expected_small": config["expected_small"]}
    workload = {"name": config["name"], "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
                "testbench_sha256": config["testbench_sha256"],
                "image_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                "source_commit": config["source_commit"]}
    if "coremark" in config:
        workload["coremark_commit"] = config["coremark"]["commit"]
    results, versions, failed = {}, {}, False
    info = {"machine": RUN_SESSION.machine(), "runs": runs, "timeout_seconds": timeout, "versions": versions}
    out.mkdir(parents=True, exist_ok=True)
    text = ""
    for tool in tools:
        exe = executables[tool]
        adapter = w2_adapter(tool, bases[tool], config, testbench, rtl, image, cycles)
        record = RUN_SESSION.measure(adapter, exe, case, testbench, runs, timeout)
        if "diagnostics" in record:
            record["diagnostics"] = without_scores(record["diagnostics"])
        results[tool] = {case["name"]: record}
        versions[tool] = RUN_SESSION.version_of(tool, exe, bases[tool], lock)
        if "error" in record:
            failed = True
            print(f"{case['name']}: {bases[tool].DISPLAY}: {record['error']}", file=sys.stderr)
        # Written after each simulator, so that a restart keeps the ones that
        # finished (docs/notes/m2b-rerun-proposal.md, P4).
        done = list(results)
        document = {"schema": 1, "lock": hashlib.sha256(lock_path.read_bytes()).hexdigest(),
                    "status": "ok" if len(done) == len(tools) else "incomplete",
                    "workload": workload, "info": info, "counts": {case["name"]: count}, "results": results}
        text = RUN_SESSION.summary([case], done, bases, results, info)
        if config.get("notice"):
            text = config["notice"].strip() + "\n\n" + text
        if document["status"] == "incomplete":
            text = (f"Incomplete session: {len(done)} of {len(tools)} simulators finished; "
                    f"not run yet: {', '.join(t for t in tools if t not in results)}.\n\n" + text)
        write_atomically(out / "results.json", json.dumps(document, indent=1) + "\n")
        write_atomically(out / "summary.md", text)
    print(text, end="")
    return 1 if failed else 0


def write_atomically(path: Path, text: str) -> None:
    """Writes a file whole or not at all, so that a stop never leaves half of one."""
    partial = path.with_name(path.name + ".partial")
    partial.write_text(text)
    partial.replace(path)


def run_once(tool: str, exe: str, config: dict, testbench: Path, rtl: list[Path], image: Path,
             count: int, cycles: int, timeout: int):
    """The result line of one run, or None and a problem."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        steps, command = model(tool, exe, config, testbench, rtl, work, image, count, cycles)
        if steps is not None:
            build = RUN_SESSION.build_steps(steps, work, timeout)
            if "error" in build:
                detail = without_scores(build.get("diagnostics", "")).strip()
                return None, f"build: {build['error']}" + (f"\n{detail}" if detail else "")
        result = RUN_SESSION.run_command(command, work, timeout)
        if result["timed_out"]:
            return None, "reached the time limit"
        if result["exit_code"] != 0:
            detail = without_scores(result["stdout"] + result["stderr"])[-2000:].strip()
            return None, f"exit code {result['exit_code']}" + (f"\n{detail}" if detail else "")
        line = line_reader(config)(result["stdout"], config["name"])
        if line is None:
            return None, "no result line\n" + without_scores(result["stdout"])[-2000:]
        return line, None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=ROOT / "workloads/w2.toml")
    parser.add_argument("--exe", action="append", type=RUN_SESSION.parse_exe, default=[])
    parser.add_argument("--testbench", type=Path)
    parser.add_argument("--gcc", default="riscv64-unknown-elf-gcc")
    parser.add_argument("--objcopy")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/w2")
    parser.add_argument("--firmware-out", type=Path,
                        help="where the image is built (default: the workload's build, or workloads/w2/build)")
    parser.add_argument("--no-build", action="store_true", help="use an existing ram.hex")
    parser.add_argument("--count", type=int)
    parser.add_argument("--cycles", type=int)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", action="store_true", help="print the result line without comparing it")
    mode.add_argument("--check", action="store_true", help="compare the +n=1 line with expected_small")
    mode.add_argument("--measure", action="store_true", help="run a timed session and write results")
    parser.add_argument("--out", type=Path, help="directory for results.json and summary.md")
    parser.add_argument("--runs", type=int, default=5, help="runs with each count (default 5)")
    parser.add_argument("--timeout", type=int, help="seconds for one build or run (default 600; 3600 with --measure)")
    args = parser.parse_args(argv)
    timeout = args.timeout if args.timeout is not None else (3600 if args.measure else 600)
    if timeout < 1:
        parser.error("--timeout must be positive")
    if args.runs < 1:
        parser.error("--runs must be positive")

    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    if config.get("schema") != 1 or config.get("kind") != "processor":
        raise SystemExit("the W2 config needs schema = 1 and kind = \"processor\"")
    count = args.count if args.count is not None else (1 if args.check else config["count"])
    cycles = args.cycles if args.cycles is not None else config["cycles"]
    if count < 1 or count > 0xffffffff:
        parser.error("--count must be a positive 32-bit integer")
    if cycles < 1 or cycles > 0xffffffff:
        parser.error("--cycles must be a positive 32-bit integer")
    if args.check and count != 1:
        parser.error("--check uses +n=1; omit --count or use 1")
    if not args.exe:
        parser.error("give at least one --exe NAME=PATH")
    names = [name for name, _ in args.exe]
    if len(names) != len(set(names)):
        parser.error("give each simulator only once")
    lock_path = ROOT / "simulators/lock.toml"
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    unknown = sorted(set(names) - set(lock["tools"]))
    if unknown:
        parser.error(f"tools not in simulators/lock.toml: {', '.join(unknown)}")
    if args.measure:
        if args.out is None:
            parser.error("--out is needed with --measure")
        expected = config["expected_small"] if count == 1 else config["expected"]
        if not expected:
            raise SystemExit("the expected line for this count is empty; run --record first")
    if args.check and not config["expected_small"]:
        raise SystemExit("expected_small is empty; run --record first")
    testbench = (args.testbench or ROOT / config["testbench"]).resolve()
    verify_file(testbench, config["testbench_sha256"])
    firmware_source = (ROOT / config["firmware"]["source"]).resolve()
    sources = firmware_sources(config, firmware_source, args.cache.resolve())
    rtl = fetch_rtl(config, args.cache.resolve())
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
    if args.measure:
        return measure_session(config, args.config, testbench, rtl, image, count, cycles, dict(args.exe),
                               args.runs, timeout, args.out.resolve())

    failed = False
    for tool, exe in args.exe:
        line, problem = run_once(tool, exe, config, testbench, rtl, image, count, cycles, timeout)
        if problem is not None:
            failed = True
            print(f"{config['name']}: {tool}: {problem}", file=sys.stderr)
        elif args.check and line != config["expected_small"]:
            failed = True
            print(f"{config['name']}: {tool}: {line!r}, expected {config['expected_small']!r}", file=sys.stderr)
        else:
            print(f"{config['name']}: {tool}: {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
