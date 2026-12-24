#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run W3, the UVM cases: record, check, or measure.

docs/notes/uvm-proposal.md. The runner reads workloads/w3.toml, fetches the UVM
library that simulators/lock.toml pins, checks it, and builds the library and
workloads/w3/uvm_cases.sv once for each mode; +UVM_TESTNAME then chooses a case.
Every simulator reads the same unchanged library, and none that comes with a
simulator is used.

    python3 tools/run_w3.py --exe kirimasim=<path> --exe verilator=<path> --record
    python3 tools/run_w3.py --exe kirimasim=<path> --exe verilator=<path> --check
    python3 tools/run_w3.py --exe ... --mode all --measure --out results/<date>-<platform>-w3

--record prints the line of every case for 1 and for the count of the mode;
--check runs every case with a count of 1 and compares its line; --measure
times the cases as docs/METHOD.md describes. CI uses --check and keeps no
timing. --uvm names a folder with the library, where it cannot be fetched; its
files are checked in the same way.

On Verilator the case uvm_rand needs the solver z3 on the PATH: the program
starts it as a process of its own.
"""

import argparse
import hashlib
import importlib.util
import io
import sys
import tarfile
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


# The library. digest and extract follow tools/fetch_uvm.py of kirimasim-uvm-tests, which is under the same
# licence, so that content_sha256 has one meaning in the series.

def digest(tree: Path) -> tuple[str, int]:
    """The digest of a folder's files, by path and content, and their number."""
    files = sorted(p for p in tree.rglob("*") if p.is_file())
    total = hashlib.sha256()
    for path in files:
        total.update(path.relative_to(tree).as_posix().encode() + b"\0")
        total.update(hashlib.sha256(path.read_bytes()).digest())
    return total.hexdigest(), len(files)


def extract(data: bytes, into: Path) -> Path:
    """Extracts an archive that has one folder at its top, and returns that folder."""
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        tops = set()
        for member in archive.getmembers():
            name = Path(member.name)
            if name.is_absolute() or ".." in name.parts or not (member.isfile() or member.isdir()):
                raise ValueError(f"unsafe member: {member.name}")
            tops.update(name.parts[:1])
        if len(tops) != 1:
            raise ValueError("the archive does not have one folder at its top")
        archive.extractall(into, filter="data")
    return into / tops.pop()


def library_folder(pin: dict, cache: Path, given: Path | None, any_version: bool = False) -> tuple[Path, dict]:
    """The folder of the library, fetched into cache if it is not there, and what a session records of it."""
    folder = given.resolve() if given is not None else cache / pin["version"]
    if given is None and not folder.is_dir():
        try:
            with urllib.request.urlopen(pin["archive"], timeout=120) as response:
                data = response.read()
        except OSError as error:
            raise SystemExit(f"cannot fetch {pin['archive']}: {error}\n"
                             "fetch it by hand, extract it, and give the folder with --uvm") from error
        actual = hashlib.sha256(data).hexdigest()
        if actual != pin["archive_sha256"]:
            raise SystemExit(f"{pin['archive']} has SHA-256 {actual}, and the lock file says {pin['archive_sha256']}")
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            try:
                extract(data, Path(tmp)).rename(folder)
            except (tarfile.TarError, OSError, EOFError, ValueError) as error:
                raise SystemExit(f"{pin['archive']} cannot be extracted: {error}") from error
    if not (folder / "src/uvm_pkg.sv").is_file():
        raise SystemExit(f"{folder} has no src/uvm_pkg.sv")
    content, files = digest(folder)
    matches = (content, files) == (pin["content_sha256"], pin["files"])
    if not matches and not any_version:
        raise SystemExit(f"{folder} is not UVM {pin['version']}: {files} files with the digest {content}, and the lock "
                         f"file says {pin['files']} files with {pin['content_sha256']}")
    return folder, {"version": pin["version"] if matches else "not the pinned one", "content_sha256": content,
                    "files": files, "matches_lock": matches}


# The simulators.

def model(mode, exe: str, config: dict, library: Path, work: Path) -> tuple[list | None, list[str]]:
    """The build steps of one mode, and the start of its run command."""
    source = library / "src"
    files = [str(source / "uvm_pkg.sv"), str(ROOT / config["testbench"])]
    defines, top, scale = config.get("defines", []), config["top"], config["timescale"]
    options = RUN_SESSION.options_of(mode, work)
    if mode.tool == "kirimasim":
        whole = [exe, *options, f"--timescale={scale}", f"+incdir+{source}", *(f"-D{d}" for d in defines), *files]
        if mode.name != "kirimasim-saved":
            return None, whole
        saved = work / "design.sir"
        return [([*whole, "--dump-sir=1"], saved)], [exe, f"--load-sir={saved}"]
    if mode.tool == "verilator":
        return [[exe, "--binary", "--timing", *options, "-Wno-fatal", "-Wno-lint", "-Wno-style", "--build-jobs", "0",
                 "--timescale", scale, "--top-module", top, "-Mdir", str(work / "obj"), "--prefix", "Vbench",
                 f"+incdir+{source}", *(f"-D{d}" for d in defines), *files]], [str(work / "obj" / "Vbench")]
    if mode.tool == "xezim":
        xezim = RUN_SESSION.adapter("xezim")
        return None, [exe, *xezim.OPTIONS, *options, "--timescale", scale, "-I", str(source),
                      *(a for d in defines for a in ("-D", d)), "-s", top, *files]
    if mode.tool == "lyra":
        program = work / "program"
        return [[exe, "build", *options, "--top", top, "--timescale", scale, "--cache-dir", str(work / "cache"),
                 "-o", str(program), f"-I{source}", *(f"-D{d}" for d in defines), *files]], [str(program)]
    raise SystemExit(f"no W3 model for {mode.tool}")


def cases_of(config: dict, only) -> list[dict]:
    """The cases of the list; one without a count has only the run with 1. A skip of the list holds for each."""
    return [{"count": None, **case, "skip": [*config.get("skip", []), *case.get("skip", [])]}
            for case in config["cases"] if not only or case["name"] in only]


def w3_adapter(start: list[str], name: str) -> SimpleNamespace:
    """The W1 measurement interface for one case of a mode that is built already."""
    return SimpleNamespace(
        build=lambda exe, design, work: None,
        command=lambda exe, design, work, n: [*start, f"+UVM_TESTNAME={name}", f"+n={n}"],
        result_line=lambda stdout, name: next((line for line in stdout.splitlines()
                                               if line.startswith(name + " ")), None))


def build_mode(mode, exe: str, config: dict, library: Path, work: Path, timeout: int):
    """Builds the library and the cases for one mode; returns the build's record and the run's start."""
    steps, start = model(mode, exe, config, library, work)
    return (None if steps is None else RUN_SESSION.build_steps(steps, work, timeout)), start


def check_or_record(config, cases, modes, executables, library, timeout, check: bool) -> int:
    failed = False
    for mode in modes:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            build, start = build_mode(mode, executables[mode.tool], config, library, work, timeout)
            if build is not None and "error" in build:
                failed = True
                print(f"{mode.display}: build: {build['error']}\n{build['diagnostics'].strip()}", file=sys.stderr)
                continue
            for case in cases:
                reason = RUN_SESSION.skipped(case, mode)
                if reason is not None:
                    print(f"{case['name']}: {mode.display}: skipped ({reason})")
                    continue
                count = RUN_SESSION.counted(case, mode)["count"]
                for n in (1,) if check or count is None else (1, count):
                    line, problem = RUN_SESSION.line_of(w3_adapter(start, case["name"]), "", case, None, n, timeout)
                    if problem is None and (line is None or (check and line != case["expected_small"])):
                        problem = f"result line {line!r}, expected {case['expected_small']!r}" if check \
                            else "no result line"
                    failed = failed or problem is not None
                    print(f"{case['name']}: {mode.display}: {problem or line}",
                          file=sys.stderr if problem else sys.stdout)
    return 1 if failed else 0


def measure_session(config, config_path, cases, modes, executables, library, found, info, out: Path) -> int:
    """A timed W3 session, written after each case. Every mode is built before the first case."""
    RUN_SESSION.Session.new_folder(out)
    workload = {"name": "w3", "list_sha256": RUN_SESSION.sha256_of(config_path),
                "testbench_sha256": config["testbench_sha256"], "library": found}
    notice = [] if found["matches_lock"] else ["The UVM library is not the one that simulators/lock.toml pins."]
    session = RUN_SESSION.Session(out, workload, info, modes, notice)
    results, failed, text = {mode.name: {} for mode in modes}, False, ""
    with tempfile.TemporaryDirectory() as tmp:
        built = {}
        for mode in modes:
            work = Path(tmp) / mode.name
            work.mkdir()
            build, start = build_mode(mode, executables[mode.tool], config, library, work, info["timeout_seconds"])
            built[mode.name] = (work, build, start)
            print(f"{mode.display}: built", file=sys.stderr)
        for index, case in enumerate(cases):
            for mode in modes[index % len(modes):] + modes[:index % len(modes)]:
                reason = RUN_SESSION.skipped(case, mode)
                if reason is not None:
                    results[mode.name][case["name"]] = {"skipped": reason}
                    continue
                work, build, start = built[mode.name]
                record = RUN_SESSION.measure(w3_adapter(start, case["name"]), "", RUN_SESSION.counted(case, mode),
                                             None, info["runs"], info["timeout_seconds"], prepared=(work, build),
                                             **RUN_SESSION.conditions(info, mode))
                results[mode.name][case["name"]] = record
                if "error" in record:
                    failed = True
                    print(f"{case['name']}: {mode.display}: {record['error']}", file=sys.stderr)
            left = None if index + 1 == len(cases) else f"{index + 1} of {len(cases)} cases finished"
            text = session.write(cases[:index + 1], results, left)
            print(f"{case['name']}: done ({index + 1} of {len(cases)})", file=sys.stderr)
    print(text, end="")
    return 1 if failed else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    RUN_SESSION.add_options(parser)
    parser.add_argument("--config", type=Path, default=ROOT / "workloads/w3.toml")
    parser.add_argument("--only", nargs="*", help="names of the cases to run, such as uvm_bus")
    parser.add_argument("--uvm", type=Path, help="a folder with the library (default: it is fetched into the cache)")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/uvm")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--record", action="store_true", help="print the lines for 1 and for the count of each mode")
    action.add_argument("--check", action="store_true", help="compare the +n=1 lines with expected_small")
    action.add_argument("--measure", action="store_true", help="run a timed session and write results")
    parser.add_argument("--timeout", type=int, default=3600, help="seconds for one build or run (default 3600)")
    args = parser.parse_args(argv)

    lock = RUN_SESSION.read_lock()
    executables = RUN_SESSION.executables_of(parser, args, lock)
    if args.measure and args.out is None:
        parser.error("--out is needed with --measure")
    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    modes = RUN_SESSION.modes_of(lock, executables, args.mode, "w3")
    cases = cases_of(config, set(args.only or ()))
    if not cases:
        parser.error("no case matches --only")
    actual = RUN_SESSION.sha256_of(ROOT / config["testbench"])
    if actual != config["testbench_sha256"]:
        raise SystemExit(f"{config['testbench']} has SHA-256 {actual}, and the list says {config['testbench_sha256']}")
    cache = args.cache.resolve()
    library, found = library_folder(lock["libraries"][config["library"]], cache, args.uvm, args.any_version)
    RUN_SESSION.keep_private(executables, cache)
    RUN_SESSION.PRIVATE[str(library)] = "${UVM}"
    if args.measure:
        adapters = {name: RUN_SESSION.adapter(name) for name in executables}
        info = RUN_SESSION.session_info(lock, executables, adapters, modes, args)
        return measure_session(config, args.config, cases, modes, executables, library, found, info,
                               args.out.resolve())
    return check_or_record(config, cases, modes, executables, library, args.timeout, args.check)


if __name__ == "__main__":
    sys.exit(main())
