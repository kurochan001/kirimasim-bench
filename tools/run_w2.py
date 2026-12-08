#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run the M2b processor workload once, to record or check its result line.

The runner reads workloads/w2.toml, fetches the pinned Ibex RTL, builds the
firmware image, builds the design for each selected simulator, and runs it
once. --record prints the result line without comparing it; --check compares
the line for +n=1 with expected_small. No timing is written.

    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
    python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
"""

import argparse
import hashlib
import importlib.util
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path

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
    base = cache / config["source_commit"]
    paths = []
    for entry in config["rtl"]:
        target = base / entry["path"]
        if not target.exists():
            url = raw_url(config["source_repository"], config["source_commit"],
                          f"{config['source_prefix']}/{entry['path']}")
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
    raise SystemExit(f"no W2 model for {tool}")


def result_line(stdout: str, name: str) -> str | None:
    return next((line for line in stdout.splitlines() if line.startswith(name + " ")), None)


def run_once(tool: str, exe: str, config: dict, testbench: Path, rtl: list[Path], image: Path,
             count: int, cycles: int, timeout: int):
    """The result line of one run, or None and a problem."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        steps, command = model(tool, exe, config, testbench, rtl, work, image, count, cycles)
        if steps is not None:
            build = RUN_SESSION.build_steps(steps, work, timeout)
            if "error" in build:
                detail = build.get("diagnostics", "").strip()
                return None, f"build: {build['error']}" + (f"\n{detail}" if detail else "")
        result = RUN_SESSION.run_command(command, work, timeout)
        if result["timed_out"]:
            return None, "reached the time limit"
        if result["exit_code"] != 0:
            detail = (result["stdout"] + result["stderr"])[-2000:].strip()
            return None, f"exit code {result['exit_code']}" + (f"\n{detail}" if detail else "")
        line = result_line(result["stdout"], config["name"])
        if line is None:
            return None, "no result line\n" + result["stdout"][-2000:]
        return line, None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=ROOT / "workloads/w2.toml")
    parser.add_argument("--exe", action="append", type=RUN_SESSION.parse_exe, default=[])
    parser.add_argument("--testbench", type=Path)
    parser.add_argument("--gcc", default="riscv64-unknown-elf-gcc")
    parser.add_argument("--objcopy")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/w2")
    parser.add_argument("--firmware-out", type=Path, default=ROOT / "workloads/w2/build")
    parser.add_argument("--no-build", action="store_true", help="use an existing ram.hex")
    parser.add_argument("--count", type=int)
    parser.add_argument("--cycles", type=int)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", action="store_true", help="print the result line without comparing it")
    mode.add_argument("--check", action="store_true", help="compare the +n=1 line with expected_small")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(argv)

    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    if config.get("schema") != 1 or config.get("kind") != "processor":
        raise SystemExit("the W2 config needs schema = 1 and kind = \"processor\"")
    if not args.exe:
        parser.error("give at least one --exe NAME=PATH")
    testbench = (args.testbench or ROOT / config["testbench"]).resolve()
    verify_file(testbench, config["testbench_sha256"])
    firmware_source = (ROOT / config["firmware"]["source"]).resolve()
    for key, name in (("start_sha256", "start.S"), ("main_sha256", "main.c"),
                      ("linker_sha256", "linker.ld")):
        verify_file(firmware_source / name, config["firmware"][key])
    rtl = fetch_rtl(config, args.cache.resolve())
    image = args.firmware_out.resolve() / "ram.hex"
    if not args.no_build:
        BUILD_W2.build(args.gcc, args.objcopy or BUILD_W2.objcopy_of(args.gcc), firmware_source,
                       args.firmware_out.resolve(), base=config.get("image_base", BUILD_W2.BASE),
                       origin=config.get("image_origin", BUILD_W2.ORIGIN))
    if not image.exists():
        raise SystemExit(f"{image} does not exist; build it first or omit --no-build")
    count = args.count if args.count is not None else (1 if args.check else config["count"])
    cycles = args.cycles if args.cycles is not None else config["cycles"]
    if args.check and not config["expected_small"]:
        raise SystemExit("expected_small is empty; run --record first")

    failed = False
    for tool, exe in args.exe:
        line, problem = run_once(tool, exe, config, testbench, rtl, image, count, cycles, args.timeout)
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
