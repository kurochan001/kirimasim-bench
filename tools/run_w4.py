#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run W4, the processors from RTLMeter: record, check, or measure.

docs/notes/rtlmeter-proposal.md. The runner reads the design lists under
workloads/w4/, fetches each design's files from RTLMeter at the pinned commit
and checks their SHA-256, and builds the design for each simulator with the
list's defines, include folders and options, and with the cycle counter of
workloads/w4/rtl/ in place of RTLMeter's.

A design of stage 3 (docs/notes/rtlmeter-stage3-proposal.md) has C++ files
that its testbench calls through DPI-C. Each simulator gets them as its
documents describe (S3 A): Verilator and Xezim compile them with the design,
Lyra with --dpi-link, and for kirimasim the runner builds a shared library
with the C++ compiler ($CXX, else c++) and passes it with -sv_lib. A C++ file
that includes svdpi.h needs the simulator's own copy, which this repository
does not keep (IEEE 1800, Annex I): give its folder with --dpi-include
kirimasim=<folder>.

A test with a count runs with +iterations=<n>, which its testbench writes into
the program's memory and prints as "Iterations: <n>". The runner makes the
result line from the output: "<name>_<test> n=<n> pass=1" when the output has
every pass line of RTLMeter's tests/post.bash, and pass=0 when it does not.
The count of the main clock's rising edges is kept apart, in results.json: a
run with RTLMeter's count must give the descriptor's expectedCycles, and a run
with +iterations=1 the count that --record printed (cycles_small). Verilator
must give it exactly, the others within one cycle, because whether the edge
on which $finish falls is counted depends on the order of events in that time
step.

    python3 tools/run_w4.py --exe verilator=<path> --record
    python3 tools/run_w4.py --exe kirimasim=<path> --exe icarus=<path> --check
    python3 tools/run_w4.py --exe kirimasim=<path> --dpi-include kirimasim=<folder> --check
    python3 tools/run_w4.py --exe ... --measure --out results/<date>-<platform>-w4

--record and --check run every test of every list once, a test with a count
with +iterations=1 (--record --full uses RTLMeter's count); --measure times
the tests that have a count, at RTLMeter's count. CI uses --check and keeps
no timing.
"""

import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
LISTS = ROOT / "workloads/w4"
RTL = LISTS / "rtl"
COUNTER = RTL / "__rtlmeter_utils.sv"
ITERATIONS_LINE = re.compile(r"^Iterations: (\d+)\s*$")
CYCLES_LINE = re.compile(r"^rtlmeter_cycles (\d+)\s*$")
# Simulators whose cycle count must equal the descriptor's; the others may differ by one.
EXACT = {"verilator"}
FOUR_STATE = ("kirimasim", "icarus", "xezim")
TWO_STATE = ("verilator",)


def helper(name):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUN_SESSION = helper("run_session")


def raw_url(repository: str, commit: str, path: str) -> str:
    owner_repo = repository.removesuffix(".git").removeprefix("https://github.com/")
    return f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{path}"


def load_list(path: Path) -> dict:
    config = tomllib.loads(path.read_text(encoding="utf-8"))
    if config.get("schema") != 1 or config.get("kind") != "rtlmeter":
        raise SystemExit(f"{path}: a W4 list needs schema = 1 and kind = \"rtlmeter\"")
    config["path"] = path
    return config


def entries_of(config: dict) -> list[dict]:
    """Every file of the design that a run needs, each once."""
    seen, out = set(), []
    groups = [config.get("sources", []), config.get("includes", []), config.get("cpp_sources", []),
              config.get("cpp_includes", []), config.get("licence_files", []), [config["post_hook"]],
              *[test["files"] for test in config["tests"]]]
    for group in groups:
        for entry in group:
            if entry["path"] not in seen:
                seen.add(entry["path"])
                out.append(entry)
    return out


def fetch_one(url: str, target: Path, sha256: str) -> str | None:
    """Fetches a file into target if it is not there, and checks it; returns a problem or None."""
    if not target.exists():
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                content = response.read()
        except OSError as error:
            return f"cannot fetch {url}: {error}"
        target.parent.mkdir(parents=True, exist_ok=True)
        # Named for this process, so that two runs that share the cache do not write the same file.
        partial = target.with_name(f"{target.name}.{os.getpid()}.partial")
        partial.write_bytes(content)
        partial.replace(target)
    actual = hashlib.sha256(target.read_bytes()).hexdigest()
    if actual != sha256:
        return f"{target}: SHA-256 {actual}, expected {sha256}"
    return None


def fetch_design(config: dict, cache: Path) -> Path:
    """The design's folder in the cache, with every file fetched at the pinned commit and checked."""
    folder = cache / config["design"] / config["commit"]
    prefix = f"designs/{config['design']}"
    jobs = [(raw_url(config["repository"], config["commit"], f"{prefix}/{entry['path']}"),
             folder / entry["path"], entry["sha256"]) for entry in entries_of(config)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        problems = [p for p in pool.map(lambda job: fetch_one(*job), jobs) if p]
    if problems:
        raise SystemExit(f"{config['name']}: " + "\n".join(problems[:10]))
    return folder.resolve()


def parents(folder: Path, entries: list[dict]) -> list[Path]:
    """The folders of the files, each once, in order."""
    return list(dict.fromkeys((folder / entry["path"]).parent for entry in entries))


def inputs(config: dict, folder: Path) -> SimpleNamespace:
    """The files, include folders and defines that every simulator is given, and the C++ files and their flags."""
    folders = parents(folder, config.get("includes", [])) + [RTL]
    defines = [*config.get("verilog_defines", []), *(d["name"] for d in config.get("defines", [])),
               f"__RTLMETER_MAIN_CLOCK={config['main_clock']}"]
    sources = [folder / entry["path"] for entry in config["sources"]] + [COUNTER]
    cpp_flags = [*(f"-I{p}" for p in parents(folder, config.get("cpp_includes", []))),
                 *(f"-D{d}" for d in config.get("cpp_defines", []))]
    return SimpleNamespace(top=config["top"], sources=[str(p) for p in sources],
                           includes=[f"-I{p}" for p in folders], defines=[f"-D{d}" for d in defines],
                           cpp_sources=[str(folder / entry["path"]) for entry in config.get("cpp_sources", [])],
                           cpp_flags=cpp_flags)


def dpi_library(given: SimpleNamespace, work: Path, headers: str | None):
    """The step that builds the C++ files into one shared library for -sv_lib, and the library's stem."""
    stem = work / "libdpi"
    suffix = ".dylib" if sys.platform == "darwin" else ".so"
    step = [os.environ.get("CXX") or "c++", "-shared", "-fPIC", "-std=c++17", "-O2", *given.cpp_flags,
            *([f"-I{headers}"] if headers else []), "-o", f"{stem}{suffix}", *given.cpp_sources]
    return step, str(stem)


def model(tool: str, exe: str, config: dict, given: SimpleNamespace, work: Path, headers: str | None = None):
    """The build steps of one simulator, and the start of its run command; headers is the folder of
    the simulator's svdpi.h, for the C++ files that the runner compiles itself."""
    options = [a for o in config.get("options", []) if o["simulator"] == tool for a in o["arguments"]]
    common = [*options, *given.includes, *given.defines, *given.sources]
    if tool == "kirimasim":
        start = [exe, f"--top={given.top}", "--single-unit", *common]
        if not given.cpp_sources:
            return None, start
        step, stem = dpi_library(given, work, headers)
        return [step], start + ["-sv_lib", stem]
    if tool == "icarus":
        image = work / "image.vvp"
        return [[exe, "-g2012", "-s", given.top, "-o", str(image), *common]], \
            [str(Path(exe).with_name("vvp")), "-n", str(image)]
    if tool == "verilator":
        # As RTLMeter does, Verilator compiles the C++ files into its model.
        cflags = [a for flag in given.cpp_flags for a in ("-CFLAGS", flag)]
        steps = [[exe, "--binary", "--timing", "--threads", "1", "-Wno-fatal", "--top-module", given.top,
                  "--Mdir", str(work / "obj"), *cflags, *common, *given.cpp_sources]]
        return steps, [str(work / "obj" / f"V{given.top}")]
    if tool == "xezim":
        # Xezim compiles the C++ files of its file list with its own svdpi.h (its docs/dpi-guide.md).
        xezim = RUN_SESSION.adapter("xezim")
        cflags = ["-CFLAGS", " ".join(given.cpp_flags)] if given.cpp_flags else []
        return None, [exe, *xezim.OPTIONS, "-s", given.top, *cflags, *common, *given.cpp_sources]
    if tool == "lyra":
        # Lyra reads its sources with slang's driver, as kirimasim does, so it
        # takes the same -I, -D and --single-unit; as in W2, it builds a program.
        # It compiles each C++ file given with --dpi-link; it has no option for their flags.
        program = work / "program"
        links = [a for source in given.cpp_sources for a in ("--dpi-link", source)]
        return [[exe, "build", "--top", given.top, "--single-unit", "--cache-dir", str(work / "cache"),
                 "-o", str(program), *links, *common]], [str(program)]
    raise SystemExit(f"no W4 model for {tool}")


def plusargs(test: dict, n: int) -> list[str]:
    head = [f"+iterations={n}"] if "count" in test else []
    return head + list(test.get("arguments", []))


def stage(test: dict, folder: Path, work: Path) -> None:
    """Copies the test's files into the folder where it runs; the testbenches read them by name."""
    for entry in test["files"]:
        shutil.copyfile(folder / entry["path"], work / Path(entry["path"]).name)


def make_line(stdout: str, name: str, pass_lines: list[str]) -> str:
    """The result line of a run: the count the testbench read, and whether every pass line is there."""
    lines = stdout.splitlines()
    passed = all(any(mark in line for line in lines) for mark in pass_lines)
    count = next((m.group(1) for m in map(ITERATIONS_LINE.match, lines) if m), None)
    return f"{name}{'' if count is None else ' n=' + count} pass={int(passed)}"


def cycles_of(stdout: str) -> int | None:
    found = [int(m.group(1)) for m in map(CYCLES_LINE.match, stdout.splitlines()) if m]
    return found[-1] if found else None


def cycles_problem(tool: str, actual: int | None, expected: int) -> str | None:
    if actual is None:
        return "no cycle count"
    limit = 0 if tool in EXACT else 1
    if abs(actual - expected) > limit:
        return f"{actual} cycles, expected {expected}" + ("" if limit == 0 else f" within {limit}")
    return None


def cases_of(configs: list[dict], only) -> list[dict]:
    cases = []
    for config in configs:
        for test in config["tests"]:
            name = f"{config['name']}_{test['name']}"
            if only and name not in only:
                continue
            case = {"name": name, "class": "processor", "config": config, "test": test}
            if "count" in test:
                case.update({"count": test["count"], "expected": f"{name} n={test['count']} pass=1",
                             "expected_small": f"{name} n=1 pass=1"})
            else:
                case.update({"count": None, "expected_small": f"{name} pass=1"})
            cases.append(case)
    return cases


def skip_reason(config: dict, tool: str) -> str | None:
    return next((s["reason"] for s in config.get("skip", []) if s["simulator"] == tool), None)


def run_tests(tool: str, exe: str, config: dict, folder: Path, cases: list[dict], timeout: int, full: bool,
              headers: str | None = None):
    """Builds a design once and runs its tests; yields each case, its line, its cycles and a problem."""
    given = inputs(config, folder)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        steps, start = model(tool, exe, config, given, work, headers)
        if steps is not None:
            build = RUN_SESSION.build_steps(steps, work, timeout)
            if "error" in build:
                detail = build.get("diagnostics", "").strip()
                for case in cases:
                    yield case, None, None, f"build: {build['error']}" + (f"\n{detail}" if detail else "")
                return
        for case in cases:
            test = case["test"]
            n = test["count"] if full and "count" in test else 1
            place = work / test["name"]
            place.mkdir()
            stage(test, folder, place)
            result = RUN_SESSION.run_command(start + plusargs(test, n), place, timeout)
            if result["timed_out"]:
                yield case, None, None, "reached the time limit"
                continue
            line = make_line(result["stdout"], case["name"], config["pass_lines"])
            cycles = cycles_of(result["stdout"])
            if result["exit_code"] != 0:
                detail = (result["stdout"] + result["stderr"])[-2000:].strip()
                yield case, line, cycles, f"exit code {result['exit_code']}" + (f"\n{detail}" if detail else "")
                continue
            yield case, line, cycles, None


def expected_cycles(case: dict, full: bool) -> int:
    test = case["test"]
    return test["expected_cycles"] if full or "count" not in test else test["cycles_small"]


def check_or_record(configs, cases, executables, cache, timeout, check: bool, full: bool,
                    headers: dict | None = None) -> int:
    failed = False
    for config in configs:
        mine = [case for case in cases if case["config"] is config]
        if not mine:
            continue
        folder = fetch_design(config, cache)
        for tool, exe in executables.items():
            reason = skip_reason(config, tool)
            if reason is not None:
                for case in mine:
                    print(f"{case['name']}: {tool}: skipped ({reason})")
                continue
            for case, line, cycles, problem in run_tests(tool, exe, config, folder, mine, timeout, full,
                                                         (headers or {}).get(tool)):
                expected_line = case["expected"] if full and case["count"] else case["expected_small"]
                if problem is None and check:
                    if line != expected_line:
                        problem = f"{line!r}, expected {expected_line!r}"
                    else:
                        problem = cycles_problem(tool, cycles, expected_cycles(case, full))
                if problem is not None:
                    failed = True
                    print(f"{case['name']}: {tool}: {problem}", file=sys.stderr)
                else:
                    reference = expected_cycles(case, full)
                    print(f"{case['name']}: {tool}: {line} cycles={cycles}"
                          + (f" (expected {reference})" if reference else ""))
    return 1 if failed else 0


def w4_adapter(tool: str, base, case: dict, folder: Path, headers: str | None = None):
    """The W1 measurement interface, backed by the RTLMeter model of W4."""
    config, test = case["config"], case["test"]
    given = inputs(config, folder)

    def build(exe, design, work):
        stage(test, folder, work)
        return model(tool, exe, config, given, work, headers)[0]

    def command(exe, design, work, n):
        return model(tool, exe, config, given, work, headers)[1] + plusargs(test, n)

    return SimpleNamespace(build=build, command=command,
                           result_line=lambda stdout, name: make_line(stdout, name, config["pass_lines"]),
                           cycles=cycles_of, DISPLAY=base.DISPLAY, VERSION_OPTION=base.VERSION_OPTION)


def check_cycles(tool: str, record: dict, case: dict) -> None:
    """Marks a measured record as failed if a run's cycle count is not the expected one."""
    if "error" in record or "runs" not in record:
        return
    test = case["test"]
    for stage_name, runs in record["runs"].items():
        expected = test["expected_cycles"] if stage_name == "large" else test["cycles_small"]
        for run in runs:
            problem = cycles_problem(tool, run.get("cycles"), expected)
            if problem is not None:
                record.update({"error": problem, "stage": "cycles"})
                return


def summary(cases, tools, bases, results, info, notices) -> str:
    """The summary of W1, once for the four-state simulators and once for the two-state ones (principle 4)."""
    parts = [notice.strip() for notice in notices]
    groups = (("Four-state simulators", [t for t in tools if t in FOUR_STATE]),
              ("Two-state simulators", [t for t in tools if t in TWO_STATE]),
              ("Other simulators", [t for t in tools if t not in FOUR_STATE + TWO_STATE]))
    for title, group in groups:
        if group:
            parts.append(f"## {title}\n\n" + RUN_SESSION.summary(cases, group, bases, results, info).rstrip())
    return "\n\n".join(parts) + "\n"


def write_atomically(path: Path, text: str) -> None:
    partial = path.with_name(path.name + ".partial")
    partial.write_text(text)
    partial.replace(path)


def measure_session(configs, cases, executables, cache, runs, timeout, out: Path,
                    headers: dict | None = None) -> int:
    """A timed W4 session, written in the same shape as a W1 session, after each case."""
    for name in ("results.json", "summary.md"):
        if (out / name).exists():
            raise SystemExit(f"{out / name} already exists; keep the recorded session and choose a new --out")
    cases = [case for case in cases if case["count"]]
    if not cases:
        raise SystemExit("no case with a count to measure")
    missing = [case["name"] for case in cases if not case["test"].get("cycles_small")]
    if missing:
        raise SystemExit(f"cycles_small is not recorded for {', '.join(missing)}; run --record first")
    lock_path = ROOT / "simulators/lock.toml"
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    tools = list(executables)
    bases = {tool: RUN_SESSION.adapter(tool) for tool in tools}
    workload = {"name": "w4", "counter_sha256": hashlib.sha256(COUNTER.read_bytes()).hexdigest(),
                "lists": {config["name"]: {"sha256": hashlib.sha256(config["path"].read_bytes()).hexdigest(),
                                           "commit": config["commit"],
                                           "descriptor_sha256": config["descriptor_sha256"]}
                          for config in configs}}
    versions = {tool: RUN_SESSION.version_of(tool, executables[tool], bases[tool], lock) for tool in tools}
    info = {"machine": RUN_SESSION.machine(), "runs": runs, "timeout_seconds": timeout, "versions": versions}
    notices = list(dict.fromkeys(case["config"]["notice"] for case in cases if case["config"].get("notice")))
    results, counts, failed = {tool: {} for tool in tools}, {}, False
    out.mkdir(parents=True, exist_ok=True)
    text = ""
    for index, case in enumerate(cases):
        counts[case["name"]] = case["count"]
        folder = fetch_design(case["config"], cache)
        for tool in tools[index % len(tools):] + tools[:index % len(tools)]:
            reason = skip_reason(case["config"], tool)
            if reason is not None:
                results[tool][case["name"]] = {"skipped": reason}
                continue
            adapter = w4_adapter(tool, bases[tool], case, folder, (headers or {}).get(tool))
            record = RUN_SESSION.measure(adapter, executables[tool], case, folder, runs, timeout)
            check_cycles(tool, record, case)
            results[tool][case["name"]] = record
            if "error" in record:
                failed = True
                print(f"{case['name']}: {bases[tool].DISPLAY}: {record['error']}", file=sys.stderr)
        done = index + 1 == len(cases)
        document = {"schema": 1, "lock": hashlib.sha256(lock_path.read_bytes()).hexdigest(),
                    "status": "ok" if done else "incomplete", "workload": workload, "info": info,
                    "counts": counts, "results": results}
        shown = [c for c in cases if c["name"] in counts]
        text = summary(shown, tools, bases, results, info, notices)
        if not done:
            text = f"Incomplete session: {index + 1} of {len(cases)} cases finished.\n\n" + text
        write_atomically(out / "results.json", json.dumps(document, indent=1, default=str) + "\n")
        write_atomically(out / "summary.md", text)
    print(text, end="")
    return 1 if failed else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="append", type=Path, dest="lists",
                        help="a design list; repeat it (default: every workloads/w4/*.toml)")
    parser.add_argument("--only", nargs="*", help="names of the cases to run, such as xuantie_c906_memcpy")
    parser.add_argument("--exe", action="append", type=RUN_SESSION.parse_exe, default=[])
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/w4")
    parser.add_argument("--dpi-include", action="append", type=RUN_SESSION.parse_exe, default=[],
                        metavar="NAME=FOLDER",
                        help="the folder of a simulator's svdpi.h, for C++ files that the runner compiles (kirimasim)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", action="store_true", help="print each line and cycle count without comparing")
    mode.add_argument("--check", action="store_true", help="run each test once and compare its line and cycles")
    mode.add_argument("--measure", action="store_true", help="run a timed session and write results")
    parser.add_argument("--full", action="store_true", help="with --record, use RTLMeter's count")
    parser.add_argument("--out", type=Path, help="directory for results.json and summary.md")
    parser.add_argument("--runs", type=int, default=5, help="runs with each count (default 5)")
    parser.add_argument("--timeout", type=int, help="seconds for one build or run (default 900; 3600 with --measure)")
    args = parser.parse_args(argv)
    timeout = args.timeout if args.timeout is not None else (3600 if args.measure else 900)
    if timeout < 1:
        parser.error("--timeout must be positive")
    if args.runs < 1:
        parser.error("--runs must be positive")
    if args.full and not args.record:
        parser.error("--full goes with --record")
    if not args.exe:
        parser.error("give at least one --exe NAME=PATH")
    names = [name for name, _ in args.exe]
    if len(names) != len(set(names)):
        parser.error("give each simulator only once")
    lock = tomllib.loads((ROOT / "simulators/lock.toml").read_text(encoding="utf-8"))
    unknown = sorted(set(names) - set(lock["tools"]))
    if unknown:
        parser.error(f"tools not in simulators/lock.toml: {', '.join(unknown)}")
    if args.measure and args.out is None:
        parser.error("--out is needed with --measure")
    paths = args.lists or sorted(LISTS.glob("*.toml"))
    configs = [load_list(path.resolve()) for path in paths]
    cases = cases_of(configs, set(args.only or ()))
    if not cases:
        parser.error("no case matches --only")
    executables = {name: (str(Path(path).resolve()) if "/" in path else path) for name, path in args.exe}
    headers = {name: str(Path(path).resolve()) for name, path in args.dpi_include}
    if set(headers) - set(names):
        parser.error("--dpi-include names a simulator without --exe")
    cache = args.cache.resolve()
    if args.measure:
        return measure_session(configs, cases, executables, cache, args.runs, timeout, args.out.resolve(),
                               headers)
    if args.check:
        unrecorded = [c["name"] for c in cases if c["count"] and not c["test"].get("cycles_small")]
        if unrecorded:
            raise SystemExit(f"cycles_small is not recorded for {', '.join(unrecorded)}; run --record first")
    return check_or_record(configs, cases, executables, cache, timeout, args.check, args.full, headers)


if __name__ == "__main__":
    sys.exit(main())
