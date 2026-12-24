#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim Authors
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run W1 on the simulators, or check that they agree; and what every runner shares.

Adapted from kirimasim's tools/bench.py, which is under the same licence.

The runner reads simulators/lock.toml and workloads/w1.toml, fetches each
design at its pinned commit into .cache/workloads and checks its SHA-256, then
builds the design for each simulator with that simulator's adapter under
simulators/. tools/run_w2.py, tools/run_w3.py and tools/run_w4.py measure and
write their sessions with the functions of this file.

docs/METHOD.md describes the method. In short: each design takes +n=<count>,
the time is the difference between a run with the count and a run with 1,
each mode runs once before it is timed, then --runs times with each count, and
the medians are subtracted. The order of the modes rotates from one design to
the next. Build time is kept apart. A session stops if a program is not the
version of the lock file, and a session on a loaded machine is marked
exploratory.

With --check, every case runs once with +n=1 and must print its expected_small
line; no timing is kept. That is what CI runs. --record prints the lines for
the counts of a case without comparing them.

    python3 tools/run_session.py --exe kirimasim=<path> --exe icarus=<path> \\
        --exe verilator=<path> --mode all --out results/<date>-<platform>
    python3 tools/run_session.py --exe icarus=<path> --check
"""

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.request
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 2
TAIL = 4000
TIMEOUT = 600
# A difference shorter than this, in seconds, gives no time and no ratio.
SHORTEST = 1.0
# A cell whose slowest and fastest runs differ by more than this part of the median is marked.
SPREAD = 0.10
# The numbers of runs in the computed table of a build and its runs together.
REGRESSIONS = (1, 10, 100)
# How long a session waits for the load of a build to fall, in seconds.
SETTLE = 600


def helper(name):
    """tools/check_lists.py, for the URLs of the designs."""
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK_LISTS = helper("check_lists")


def adapter(name):
    """The module of a simulator under simulators/."""
    path = ROOT / "simulators" / f"{name}.py"
    if not path.exists():
        sys.exit(f"no adapter for {name}: {path} does not exist")
    spec = importlib.util.spec_from_file_location(f"adapter_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The modes of the lock file.

def modes_of(lock: dict, executables: dict, wanted: list[str] | None, workload: str) -> list[SimpleNamespace]:
    """The modes to run, in the order of the lock file: by default the one with each tool's own name;
    those that --mode names; or, for "all", every mode that the workload has of the given tools."""
    table = {name: mode for name, mode in lock["modes"].items() if workload in mode["workloads"]}
    if not wanted:
        names = [name for name in table if name in executables]
    elif wanted == ["all"]:
        names = [name for name, mode in table.items() if mode["tool"] in executables]
    else:
        for name in wanted:
            if name not in table:
                raise SystemExit(f"{name} is not a mode of {workload} in simulators/lock.toml")
            if table[name]["tool"] not in executables:
                raise SystemExit(f"the mode {name} needs --exe {table[name]['tool']}=PATH")
        names = [name for name in table if name in wanted]
    if not names:
        raise SystemExit(f"no mode of {workload} for {', '.join(executables)}")
    return [SimpleNamespace(name=name, **table[name]) for name in names]


def options_of(mode, work) -> list[str]:
    return [option.replace("{work}", str(work)) for option in mode.options]


def bound(module, mode) -> SimpleNamespace:
    """The adapter of a simulator with the options of one mode."""
    return SimpleNamespace(
        build=lambda exe, design, work: module.build(exe, design, work, options_of(mode, work)),
        command=lambda exe, design, work, n: module.command(exe, design, work, n, options_of(mode, work)),
        result_line=module.result_line)


def counted(case: dict, mode) -> dict:
    """The case with the count and the line of the mode's speed, where it has two (docs/METHOD.md)."""
    if f"count_{mode.speed}" not in case:
        return case
    return {**case, "count": case[f"count_{mode.speed}"], "expected": case[f"expected_{mode.speed}"]}


# One command.

def children_of(pid: int) -> list[int]:
    try:
        return [int(p) for p in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]
    except (OSError, ValueError):
        return []


def status_of(pid: int) -> tuple[str, dict]:
    """The name of a process, and its memory in KiB by the names of /proc."""
    try:
        text = Path(f"/proc/{pid}/status").read_text(errors="ignore")
    except OSError:
        return "", {}
    name = re.search(r"^Name:\s*(.*)$", text, re.M)
    return name.group(1) if name else "", {k: int(v) for k, v in re.findall(r"^(VmHWM|VmRSS):\s*(\d+) kB", text, re.M)}


def descendants_rss(pid: int, name: str) -> int:
    """The resident memory of the processes below pid, in KiB. A child that still has its parent's
    name is a copy of the parent that has not started its own program, and is left out."""
    total = 0
    for child in children_of(pid):
        comm, memory = status_of(child)
        if comm and comm != name:
            total += memory.get("VmRSS", 0)
        total += descendants_rss(child, comm)
    return total


def watch_peak(pid: int, name: str, done: threading.Event, peak: list) -> None:
    """Keeps in peak[0] the largest memory seen, in KiB, of the process once it
    runs its program, whose file is called name: its VmHWM, or its resident memory and that of
    the processes below it, whichever is larger. On Linux, ru_maxrss of a child
    includes the memory of the Python process it was started from, until it ran
    the program, so a program smaller than this script shows this script's size;
    VmHWM counts the program alone. The samples before the program runs, when
    the process is still a copy of Python or is taskset, are left out by their
    names. A script such as verilator runs under the name of its interpreter."""
    before = {"taskset", status_of(os.getpid())[0]} - {name[:15]}
    while not done.is_set():
        comm, memory = status_of(pid)
        if not comm:
            return
        if comm not in before and "VmHWM" in memory:
            together = memory.get("VmRSS", 0) + descendants_rss(pid, comm) if children_of(pid) else 0
            peak[0] = max(peak[0] or 0, memory["VmHWM"], together)
        done.wait(0.01)


def run_command(cmd: list[str], cwd: Path, timeout: int, env: dict | None = None, core: int | None = None,
                stdout_to: Path | None = None) -> dict:
    """Runs cmd, on one core if it is given; returns its seconds, its largest
    memory in MiB, its exit code, whether it was stopped at the time limit, its
    standard output (or nothing, if that goes to a file) and the end of its
    standard error. On Linux the memory is that of watch_peak, or None for a run
    too short to sample; on macOS it is ru_maxrss, the largest single process."""
    stopped, done, peak = threading.Event(), threading.Event(), [None]
    linux = sys.platform.startswith("linux")
    started = cmd if core is None else ["taskset", "-c", str(core), *cmd]
    with tempfile.TemporaryFile() as err:
        target = subprocess.PIPE if stdout_to is None else open(stdout_to, "wb")
        try:
            start = time.monotonic()
            p = subprocess.Popen(started, cwd=cwd, stdout=target, stderr=err, env=env)
        finally:
            if stdout_to is not None:
                target.close()

        def stop() -> None:
            stopped.set()
            p.kill()

        timer = threading.Timer(timeout, stop)
        timer.start()
        watcher = None
        if linux:
            watcher = threading.Thread(target=watch_peak, args=(p.pid, Path(cmd[0]).name, done, peak))
            watcher.start()
        out = p.stdout.read().decode(errors="replace") if stdout_to is None else ""
        _, status, usage = os.wait4(p.pid, 0)
        seconds = time.monotonic() - start
        done.set()
        timer.cancel()
        if watcher is not None:
            watcher.join()
        p.returncode = 0  # reaped by wait4 above
        if p.stdout is not None:
            p.stdout.close()
        err.seek(0)
        messages = err.read().decode(errors="replace")
    rc = os.WEXITSTATUS(status) if os.WIFEXITED(status) else 128 + os.WTERMSIG(status)
    if linux:
        rss = None if peak[0] is None else peak[0] / (1 << 10)
    else:
        rss = usage.ru_maxrss / (1 << 20)  # in bytes on macOS
    return {"seconds": seconds, "max_rss_mib": rss,
            "rss_source": "VmHWM, or VmRSS with the child processes" if linux else "ru_maxrss, the largest process",
            "exit_code": rc, "timed_out": stopped.is_set(), "stdout": out, "stderr": messages}


# Folders outside the repository that the user named, and what stands for them in a record.
PRIVATE: dict[str, str] = {}


def keep_private(executables: dict, cache: Path | None = None) -> None:
    """Remember the folders of the programs and of the cache, so that scrub hides them."""
    for name, exe in executables.items():
        if os.sep in exe:
            PRIVATE[str(Path(exe).parent)] = f"${{{name.upper()}}}"
    if cache is not None:
        PRIVATE[str(cache.resolve())] = "${CACHE}"


def scrub(text: str, work: Path) -> str:
    """Puts names in place of the directories of this machine, so that
    results.json holds no home directory or user name."""
    text = text.replace(str(work), "${WORK}")
    for folder, name in sorted(PRIVATE.items(), key=lambda item: -len(item[0])):
        text = text.replace(folder, name)
    return text.replace(str(ROOT), "${PROJECT_ROOT}").replace(str(Path.home()), "${HOME}")


def shown(cmd: list[str], work: Path) -> list[str]:
    """A command as a record keeps it: the program's name, and arguments without private folders."""
    return [Path(cmd[0]).name] + [scrub(a, work) for a in cmd[1:]]


def build_steps(steps: list, work: Path, timeout: int) -> dict:
    """Runs the build steps in order, up to the first that fails. A step is a
    command, or a command and the file that takes its standard output."""
    record = {"seconds": 0.0, "max_rss_mib": None, "steps": []}
    for step in steps:
        cmd, target = step if isinstance(step, tuple) else (step, None)
        r = run_command(cmd, work, timeout, stdout_to=target)
        record["seconds"] += r["seconds"]
        known = [m for m in (record["max_rss_mib"], r["max_rss_mib"]) if m is not None]
        record["max_rss_mib"] = max(known) if known else None
        record["steps"].append({"command": shown(cmd, work), "seconds": r["seconds"], "exit_code": r["exit_code"],
                                "max_rss_mib": r["max_rss_mib"], "timed_out": r["timed_out"]})
        if r["exit_code"] != 0 or r["timed_out"]:
            record["error"] = (f"{Path(cmd[0]).name} "
                               + ("reached the time limit" if r["timed_out"] else f"exit code {r['exit_code']}"))
            record["diagnostics"] = scrub((r["stdout"] + r["stderr"])[-TAIL:], work)
            break
    return record


# The machine and the programs.

def load_now() -> float:
    return round(os.getloadavg()[0], 2)


def load_limit() -> float:
    """Half of the logical CPUs: above it a run is not kept as a result (kirimasim's PERFORMANCE.md, 5.3)."""
    return (os.cpu_count() or 1) / 2


def settle(limit: float, longest: float = SETTLE, pause: float = 5) -> float:
    """Waits until the one-minute load is under the limit, as it is not just after a build; returns the seconds."""
    start = time.monotonic()
    while load_now() > limit and time.monotonic() - start < longest:
        time.sleep(pause)
    return round(time.monotonic() - start, 1)


def first_line(command: list[str]) -> str:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    lines = (p.stdout or p.stderr).strip().splitlines()
    return lines[0] if lines else "unknown"


def version_of(name: str, exe: str, adapter_module, lock: dict) -> str:
    """The first line of a tool's version, or its commit when it has no --version."""
    option = adapter_module.VERSION_OPTION
    if option is None:
        return f"commit {lock['tools'][name]['commit']}"
    return first_line([exe, option])


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def identify(executables: dict, adapters: dict, lock: dict, any_version: bool = False) -> dict:
    """What a session records of each program: its version line, whether that matches the lock file, and
    the SHA-256 of its files. A program that does not match stops the session, unless any_version."""
    found, wrong = {}, []
    for name, exe in executables.items():
        module = adapters[name]
        line = version_of(name, exe, module, lock)
        # A tool without a version line cannot be compared; its SHA-256 is all there is.
        matches = None if module.VERSION_OPTION is None \
            else re.search(lock["tools"][name]["version_pattern"], line) is not None
        path = exe if os.sep in exe else shutil.which(exe) or exe
        files = getattr(module, "programs", lambda p: [Path(p)])(path)
        found[name] = {"version": line, "matches_lock": matches, "display": module.DISPLAY,
                       "sha256": {f.name: sha256_of(f) for f in files if f.is_file()}}
        if matches is False:
            wrong.append(f"{name} is {line!r}, and simulators/lock.toml pins "
                         f"{lock['tools'][name].get('tag') or lock['tools'][name]['commit'][:12]}")
    if wrong and not any_version:
        raise SystemExit("\n".join(wrong) + "\ngive the pinned version, or --any-version to record another one")
    return found


def compilers() -> dict:
    """The version lines of the C++ compilers that a simulator may start."""
    wanted = {"c++": "c++", "clang++": "clang++"}
    if os.environ.get("CXX"):
        wanted["CXX"] = os.environ["CXX"]
    return {name: first_line([program, "--version"]) for name, program in wanted.items() if shutil.which(program)}


def machine() -> dict:
    info = {"os": platform.platform(), "cores": os.cpu_count(),
            "load_average": [round(x, 2) for x in os.getloadavg()], "compilers": compilers()}
    if sys.platform == "darwin":
        info["cpu"] = first_line(["sysctl", "-n", "machdep.cpu.brand_string"])
        mem = first_line(["sysctl", "-n", "hw.memsize"])
        info["memory_gib"] = round(int(mem) / (1 << 30)) if mem.isdigit() else None
        kinds = {}
        for level in range(4):
            count = first_line(["sysctl", "-n", f"hw.perflevel{level}.logicalcpu"])
            if not count.isdigit():
                break
            kinds[first_line(["sysctl", "-n", f"hw.perflevel{level}.name"])] = int(count)
        info["kinds_of_cores"] = kinds
    else:
        cpuinfo = Path("/proc/cpuinfo").read_text(errors="ignore")
        meminfo = Path("/proc/meminfo").read_text(errors="ignore")
        cpu = re.search(r"^model name\s*:\s*(.+)$", cpuinfo, re.M)
        mem = re.search(r"^MemTotal:\s*(\d+) kB", meminfo, re.M)
        info["cpu"] = cpu.group(1) if cpu else "unknown"
        info["memory_gib"] = round(int(mem.group(1)) / (1 << 20)) if mem else None
        release = Path("/etc/os-release")
        name = re.search(r'^PRETTY_NAME="?([^"\n]*)', release.read_text(errors="ignore"), re.M) \
            if release.exists() else None
        info["distribution"] = name.group(1) if name else "unknown"
    return info


def core_facts(core: int, base: Path = Path("/sys/devices/system/cpu")) -> dict:
    """What Linux says of a core: its highest frequency and the size of its largest cache, or None."""
    def read(path):
        try:
            return (base / f"cpu{core}" / path).read_text().strip()
        except OSError:
            return None
    frequency = read("cpufreq/cpuinfo_max_freq")
    return {"core": core, "max_mhz": int(frequency) // 1000 if frequency and frequency.isdigit() else None,
            "l3_cache": read("cache/index3/size")}


def choose_core(given: str | None) -> dict | None:
    """The core for one-thread runs: the one that --core names, or the fastest one that is not core 0,
    which often serves interrupts. None where a run cannot be fixed to a core, as on macOS."""
    if given == "none" or not sys.platform.startswith("linux") or shutil.which("taskset") is None:
        return None
    usable = sorted(os.sched_getaffinity(0))
    if given is not None:
        if not given.isdigit() or int(given) not in usable:
            raise SystemExit(f"--core {given} is not one of the cores {usable}")
        return core_facts(int(given))
    facts = [core_facts(core) for core in usable if core != 0] or [core_facts(core) for core in usable]
    return max(facts, key=lambda f: (f["max_mhz"] or 0, -f["core"]))


# One case on one mode.

def sample(adapter_module, name: str, r: dict) -> dict:
    """One run's record. An adapter with a cycles function, as W4's has, adds the run's cycle count."""
    record = {key: r[key] for key in ("seconds", "max_rss_mib", "rss_source", "exit_code", "timed_out",
                                      "load_before", "load_after") if key in r}
    record["result_line"] = adapter_module.result_line(r["stdout"], name)
    cycles = getattr(adapter_module, "cycles", None)
    if cycles is not None:
        record["cycles"] = cycles(r["stdout"])
    return record


def median_or_none(values) -> float | None:
    known = [v for v in values if v is not None]
    return statistics.median(known) if known else None


def failure(record: dict, stage: str, error: str, r: dict, work: Path) -> dict:
    record.update({"error": error, "stage": stage,
                   "diagnostics": scrub((r["stdout"] + r["stderr"])[-TAIL:], work)})
    return record


def build_case(adapter_module, exe: str, design, work: Path, timeout: int, first_run_builds: bool = False):
    """The record of a case's build, or None for a simulator that has none. With first_run_builds, the build
    is a run with a count of 1 that fills a cache, as kirimasim's native mode needs."""
    steps = adapter_module.build(exe, design, work)
    if first_run_builds:
        steps = [*(steps or []), adapter_module.command(exe, design, work, 1)]
    return None if steps is None else build_steps(steps, work, timeout)


def measure(adapter_module, exe: str, case: dict, design, runs: int, timeout: int, *, core: int | None = None,
            limit: float | None = None, first_run_builds: bool = False, prepared=None) -> dict:
    """Builds and times one case on one mode, and returns its record. It stops at the first run that fails.
    prepared is a folder and a build record, for a case whose program is built already. A case with a count of
    None has no work to repeat, and only its run with 1 is timed."""
    if prepared is None:
        with tempfile.TemporaryDirectory() as tmp:
            build = build_case(adapter_module, exe, design, Path(tmp), timeout, first_run_builds)
            return measure(adapter_module, exe, case, design, runs, timeout, core=core, limit=limit,
                           prepared=(Path(tmp), build))
    work, build = prepared
    name, count = case["name"], case["count"]
    record = {"count": count, "build_seconds": None if build is None else build["seconds"],
              "build_max_rss_mib": None if build is None else build["max_rss_mib"], "build": build}
    if build is not None and "error" in build:
        record.update({"error": build["error"], "stage": "build", "diagnostics": build["diagnostics"]})
        return record
    if limit is not None:
        record["settle_seconds"] = settle(limit)
    pair = [("small", 1, case["expected_small"])] + ([("large", count, case["expected"])] if count is not None else [])
    record["commands"] = {stage: shown(adapter_module.command(exe, design, work, n), work) for stage, n, _ in pair}
    record["runs"] = {stage: [] for stage in ("warmup", *(stage for stage, _, _ in pair))}
    for stage, n, expected in [("warmup", 1, case["expected_small"])] + pair * runs:
        before = load_now()
        r = run_command(adapter_module.command(exe, design, work, n), work, timeout, core=core)
        r.update({"load_before": before, "load_after": load_now()})
        taken = sample(adapter_module, name, r)
        record["runs"][stage].append(taken)
        if r["timed_out"]:
            return failure(record, stage, "reached the time limit", r, work)
        if r["exit_code"] != 0:
            return failure(record, stage, f"exit code {r['exit_code']}", r, work)
        if taken["result_line"] != expected:
            return failure(record, "output", f"result line {taken['result_line']!r}, expected {expected!r}", r, work)
    small, large = record["runs"]["small"], record["runs"].get("large", [])
    timed = small + large
    record["loaded"] = limit is not None and any(max(r["load_before"], r["load_after"]) > limit for r in timed)
    record["base_seconds"] = statistics.median(r["seconds"] for r in small)
    record["max_rss_mib"] = median_or_none(r["max_rss_mib"] for r in large or small)
    if large:
        seconds = [r["seconds"] for r in large]
        whole = statistics.median(seconds)
        record.update({"whole_seconds": whole, "simulation_seconds": whole - record["base_seconds"],
                       "too_short": whole - record["base_seconds"] < SHORTEST,
                       "spread": (max(seconds) - min(seconds)) / whole, "units": count - 1})
    return record


def check_case(adapter_module, exe: str, case: dict, design: Path, timeout: int) -> str | None:
    """Builds and runs one case with +n=1; returns a problem or None."""
    line, problem = line_of(adapter_module, exe, case, design, 1, timeout)
    if problem is None and line != case["expected_small"]:
        problem = f"result line {line!r}, expected {case['expected_small']!r}"
    return problem


def line_of(adapter_module, exe: str, case: dict, design: Path, n: int, timeout: int) -> tuple[str | None, str | None]:
    """The result line of one run, or None and a problem."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        build = build_case(adapter_module, exe, design, work, timeout)
        if build is not None and "error" in build:
            detail = build.get("diagnostics", "").strip()
            return None, f"build: {build['error']}" + (f"\n{detail}" if detail else "")
        r = run_command(adapter_module.command(exe, design, work, n), work, timeout)
        if r["timed_out"]:
            return None, "reached the time limit"
        if r["exit_code"] != 0:
            detail = scrub((r["stdout"] + r["stderr"])[-TAIL:], work).strip()
            return None, f"exit code {r['exit_code']}" + (f"\n{detail}" if detail else "")
        return adapter_module.result_line(r["stdout"], case["name"]), None


def design_file(case: dict, sources: dict, cache: Path) -> Path:
    """The design at its pinned commit, fetched into cache if it is not there, and its SHA-256 checked."""
    source = sources[case["source"]]
    target = (cache / case["source"] / case["path"]).resolve()
    if target.exists():
        content = target.read_bytes()
    else:
        url = CHECK_LISTS.raw_url(source["repository"], source["commit"], case["path"])
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                content = response.read()
        except OSError as error:
            sys.exit(f"{case['name']}: cannot fetch {url}: {error}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    actual = hashlib.sha256(content).hexdigest()
    if actual != case["sha256"]:
        sys.exit(f"{case['name']}: {target} has SHA-256 {actual}, and the list says {case['sha256']}")
    return target


# The summary.

def missing(record: dict | None) -> str | None:
    """What a cell says of a record that has no times, or None if it has them."""
    if record is None:
        return "—"
    if "skipped" in record:
        return "skipped"
    if "error" in record:
        return f"fails ({record.get('stage', 'unknown')})"
    return None


def number(value: float) -> str:
    """Four significant digits, and no exponent."""
    if value == 0:
        return "0"
    digits = max(0, 3 - int(f"{abs(value):e}".partition("e")[2]))
    return f"{value:,.{digits}f}"


def cell(record: dict | None, key: str) -> str:
    text = missing(record)
    if text is not None:
        return text
    value = record.get(key)
    return "—" if value is None else number(value)


def unit_seconds(record: dict, case: dict) -> float:
    return record["simulation_seconds"] / record["units"] * case.get("per", 1)


def work_cell(record: dict | None, case: dict) -> str:
    """The seconds for the case's fixed amount of work, with the range of the runs."""
    text = missing(record)
    if text is not None:
        return text
    if "simulation_seconds" not in record:
        return "—"
    if record["too_short"]:
        return "too short"
    scale = case.get("per", 1) / record["units"]
    seconds = [r["seconds"] - record["base_seconds"] for r in record["runs"]["large"]] if "runs" in record else []
    ends = f" ({number(min(seconds) * scale)} to {number(max(seconds) * scale)})" if seconds else ""
    return number(unit_seconds(record, case)) + ends + (" \\*" if record.get("spread", 0) > SPREAD else "")


def regression_cell(record: dict | None, case: dict) -> str:
    """Computed: a build and then 1, 10 and 100 runs with the smallest count of the case, one after another."""
    text = missing(record)
    if text is not None:
        return text
    one = record["base_seconds"]
    if "simulation_seconds" in record:
        smallest = min(case[key] for key in ("count", "count_slow", "count_fast") if case.get(key))
        # In W4 a unit is a cycle, so the count of the case is put on the scale of the units.
        one += max(0.0, record["simulation_seconds"]) * (smallest - 1) / (record["count"] - 1)
    return " / ".join(number((record["build_seconds"] or 0) + times * one) for times in REGRESSIONS)


def table(title: str, first: list[str], modes: list, rows: list[list[str]]) -> list[str]:
    head = first + [mode.display for mode in modes]
    return ["", title, "", "| " + " | ".join(head) + " |", "|" + " --- |" * len(head),
            *("| " + " | ".join(row) + " |" for row in rows)]


GROUPS = {(4, False): "Four-state simulators", (4, True): "Four-state simulators, several threads",
          (2, False): "Two-state simulators", (2, True): "Two-state simulators, several threads"}


def summary(cases: list[dict], modes: list, results: dict, info: dict) -> str:
    """The tables of a session: one group for each number of states, and for one and several threads (the
    plan's principle 4). Cases that name a table of their own, by the key "table", come after the others."""
    out = []
    for own in dict.fromkeys(case.get("table") for case in cases):
        part = [case for case in cases if case.get("table") == own]
        for key, title in GROUPS.items():
            group = [mode for mode in modes if (mode.state, mode.threads > 1) == key]
            if group:
                out += ["", f"## {title}" + (f": {own}" if own else ""), *group_tables(part, group, results)]
    out += ["", "## The session", ""]
    for name, tool in info["tools"].items():
        note = {True: "", False: ", not the pinned version",
                None: ", which the program cannot confirm"}[tool["matches_lock"]]
        out.append(f"- {tool['display']}: {tool['version']}{note}")
    m, core = info["machine"], info.get("core")
    out += [f"- Machine: {m['cpu']}, {m['cores']} logical CPUs, {m['memory_gib']} GiB, {m['os']}",
            f"- Compilers: {'; '.join(m.get('compilers', {}).values()) or 'none found'}",
            "- Core of the one-thread runs: " + ("left to the operating system" if core is None else str(core["core"])),
            f"- {info['runs']} runs with each count; load average before the session {m['load_average']}, "
            f"limit {info['load_limit']:g}"]
    return "\n".join(out).lstrip("\n") + "\n"


def group_tables(cases: list[dict], modes: list, results: dict) -> list[str]:
    def record(mode, case):
        return results.get(mode.name, {}).get(case["name"])

    def counts(case):
        found = dict.fromkeys(counted(case, mode)["count"] for mode in modes)
        return " and ".join(f"{n:,}" for n in found)

    def rows(text, first=lambda case: [], chosen=cases):
        return [[case["name"], *first(case), *(text(record(mode, case), case) for mode in modes)] for case in chosen]

    out = []
    repeated = [case for case in cases if case["count"] is not None]
    if repeated:
        out += table("Seconds for the work named in the second column: the median of the runs with the count, less "
                     "the median of the runs with 1, on the scale of that work. In brackets, the fastest and the "
                     f"slowest run. \"Too short\" is a difference under {SHORTEST:g} second, and \\* a range over "
                     f"{SPREAD:.0%} of the median run.",
                     ["Design", "Work", "Count"], modes,
                     rows(work_cell, lambda case: [f"{case.get('per', 1):,} {case.get('unit', 'of +n')}", counts(case)],
                          repeated))
    out += table("Seconds of a run with a count of 1: the start, the design and the first unit of work.",
                 ["Design"], modes, rows(lambda r, case: cell(r, "base_seconds")))
    out += table("Seconds of the build, once.", ["Design"], modes, rows(lambda r, case: cell(r, "build_seconds")))
    out += table("Computed, not measured: seconds of a build and then 1, 10 and 100 runs with the smallest count of "
                 "the design, one after another.", ["Design"], modes, rows(regression_cell))
    out += table("Largest memory of a run, in MiB: the median of the runs with the count.", ["Design"], modes,
                 rows(lambda r, case: cell(r, "max_rss_mib")))
    out += table("Largest memory of the build, in MiB.", ["Design"], modes,
                 rows(lambda r, case: cell(r, "build_max_rss_mib")))
    return out


# The files of a session.

def write_atomically(path: Path, text: str) -> None:
    """Writes a file whole or not at all, so that a stop never leaves half of one."""
    partial = path.with_name(path.name + ".partial")
    partial.write_text(text)
    partial.replace(path)


class Session:
    """The folder of a session, written again after each part that finishes, so that a restart of the machine
    keeps the parts before it (docs/notes/m2b-rerun-proposal.md, P4)."""

    def __init__(self, out: Path, workload: dict, info: dict, modes: list, notices=()):
        self.out, self.workload, self.info, self.modes = out, workload, info, modes
        self.notices = [notice.strip() for notice in notices]
        self.lock = sha256_of(ROOT / "simulators/lock.toml")

    @staticmethod
    def new_folder(out: Path) -> None:
        for name in ("results.json", "summary.md"):
            if (out / name).exists():
                raise SystemExit(f"{out / name} already exists; keep the recorded session and choose a new --out")
        if out.exists() and not out.is_dir():
            raise SystemExit(f"{out} is not a directory")

    def write(self, cases: list[dict], results: dict, left: str | None = None) -> str:
        """Writes results.json and summary.md; left says what has not run yet."""
        loaded = any(r.get("loaded") for by_case in results.values() for r in by_case.values())
        status = "incomplete" if left else "exploratory" if loaded else "ok"
        notes = list(self.notices)
        if left:
            notes.append(f"Incomplete session: {left}.")
        if loaded:
            notes.append("Exploratory session: the load of the machine passed the limit during a timed run, so no "
                         "figure or comparison uses these numbers.")
        shown_modes = [mode for mode in self.modes if mode.name in results]
        text = "\n\n".join([*notes, summary(cases, shown_modes, results, self.info)])
        document = {"schema": SCHEMA, "lock": self.lock, "status": status, "workload": self.workload,
                    "info": self.info, "counts": {case["name"]: case["count"] for case in cases}, "results": results}
        self.out.mkdir(parents=True, exist_ok=True)
        write_atomically(self.out / "results.json", json.dumps(document, indent=1, default=str) + "\n")
        write_atomically(self.out / "summary.md", text)
        return text


def session_info(lock: dict, executables: dict, adapters: dict, modes: list, args) -> dict:
    """What a session records before its first run."""
    core = choose_core(args.core)
    return {"machine": machine(), "runs": args.runs, "timeout_seconds": args.timeout, "load_limit": load_limit(),
            "core": core, "tools": identify(executables, adapters, lock, args.any_version),
            "modes": {mode.name: {key: getattr(mode, key) for key in ("tool", "state", "threads", "speed", "options")}
                      for mode in modes}}


def conditions(info: dict, mode) -> dict:
    """The arguments of measure that hold for a mode in a session."""
    core = info.get("core")
    return {"core": core["core"] if core is not None and mode.threads == 1 else None, "limit": info["load_limit"],
            "first_run_builds": getattr(mode, "first_run_builds", False)}


# The command line that the runners share.

def parse_exe(value: str) -> tuple[str, str]:
    name, _, path = value.partition("=")
    if not name or not path:
        raise argparse.ArgumentTypeError("write --exe NAME=PATH")
    return name, path


def add_options(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--exe", action="append", type=parse_exe, default=[],
                    help="a simulator and its executable, as NAME=PATH; repeat it")
    ap.add_argument("--mode", nargs="+", metavar="NAME",
                    help="the modes of simulators/lock.toml to run, or all (default: the one with each tool's name)")
    ap.add_argument("--runs", type=int, default=5, help="runs with each count (default 5)")
    ap.add_argument("--core", help="the core for one-thread runs on Linux, or none (default: the fastest one)")
    ap.add_argument("--any-version", action="store_true",
                    help="measure a program that is not the pinned version, and say so in the results")
    ap.add_argument("--out", type=Path, help="directory for results.json and summary.md")


def read_lock() -> dict:
    return tomllib.loads((ROOT / "simulators/lock.toml").read_text(encoding="utf-8"))


def executables_of(ap: argparse.ArgumentParser, args, lock: dict) -> dict:
    """The programs of --exe by name, with absolute paths, after the checks that every runner needs."""
    if not args.exe:
        ap.error("give at least one --exe NAME=PATH")
    names = [name for name, _ in args.exe]
    if len(names) != len(set(names)):
        ap.error("give each simulator only once")
    unknown = sorted(set(names) - set(lock["tools"]))
    if unknown:
        ap.error(f"tools not in simulators/lock.toml: {', '.join(unknown)}")
    if args.runs < 1:
        ap.error("--runs must be positive")
    if args.timeout is not None and args.timeout <= 0:
        ap.error("--timeout must be positive")
    return {name: str(Path(path).resolve()) if os.sep in path else path for name, path in args.exe}


def skipped(case: dict, mode) -> str | None:
    """Why a case skips a mode, or None. A skip names a tool, or one mode of it."""
    return next((entry["reason"] for entry in case.get("skip", []) if entry["simulator"] in (mode.tool, mode.name)),
                None)


# W1.

def check_cases(cases, modes, executables, adapters, design_of, timeout, record: bool) -> int:
    """--check and --record: one run of every case, or one with each count."""
    started, failed = time.monotonic(), False
    for case in cases:
        design = design_of(case)
        for mode in modes:
            reason, exe, module = skipped(case, mode), executables[mode.tool], bound(adapters[mode.tool], mode)
            if reason is not None:
                print(f"{case['name']}: {mode.display}: skipped ({reason})")
                continue
            if record:
                for n in (1, counted(case, mode)["count"]):
                    line, problem = line_of(module, exe, case, design, n, timeout)
                    failed = failed or problem is not None
                    print(f"{case['name']}: {mode.display}: {problem or line}")
                continue
            problem = check_case(module, exe, case, design, timeout)
            failed = failed or problem is not None
            print(f"{case['name']}: {mode.display}: {problem or 'ok'}", file=sys.stderr if problem else sys.stdout)
    print(f"{'recorded' if record else 'checked'} {len(cases)} cases on {len(modes)} modes in "
          f"{time.monotonic() - started:.1f} s")
    return 1 if failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_options(ap)
    ap.add_argument("--check", action="store_true", help="run every case once with +n=1 and check its line")
    ap.add_argument("--record", action="store_true", help="print the lines for 1 and for the count of each mode")
    ap.add_argument("--only", nargs="*", help="names of the cases to run")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache/workloads", help="where the designs are fetched")
    ap.add_argument("--timeout", type=int, default=TIMEOUT, help=f"seconds for one run (default {TIMEOUT})")
    args = ap.parse_args(argv)

    problems = CHECK_LISTS.check(ROOT, fetch_files=False)[0]
    if problems:
        for path, message in problems:
            print(f"{path}: {message}", file=sys.stderr)
        return 1
    lock = read_lock()
    list_path = ROOT / "workloads/w1.toml"
    workloads = tomllib.loads(list_path.read_text(encoding="utf-8"))
    cases = [case for case in workloads["cases"] if not args.only or case["name"] in args.only]
    if not cases:
        ap.error("no case matches --only")
    executables = executables_of(ap, args, lock)
    if not (args.check or args.record) and args.out is None:
        ap.error("--out is needed without --check or --record")
    modes = modes_of(lock, executables, args.mode, "w1")
    adapters = {name: adapter(name) for name in executables}
    keep_private(executables, args.cache)

    def design_of(case):
        return design_file(case, workloads["sources"], args.cache)

    if args.check or args.record:
        return check_cases(cases, modes, executables, adapters, design_of, args.timeout, args.record)

    out = args.out.resolve()
    Session.new_folder(out)
    info = session_info(lock, executables, adapters, modes, args)
    session = Session(out, {"name": "w1", "list_sha256": sha256_of(list_path)}, info, modes)
    cases = [{"unit": workloads["unit"], "per": workloads["per"], **case} for case in cases]
    results, failed, text = {mode.name: {} for mode in modes}, False, ""
    for index, case in enumerate(cases):
        design = design_of(case)
        for mode in modes[index % len(modes):] + modes[:index % len(modes)]:
            reason = skipped(case, mode)
            if reason is not None:
                results[mode.name][case["name"]] = {"skipped": reason}
                continue
            record = measure(bound(adapters[mode.tool], mode), executables[mode.tool], counted(case, mode), design,
                             args.runs, args.timeout, **conditions(info, mode))
            results[mode.name][case["name"]] = record
            if "error" in record:
                failed = True
                print(f"{case['name']}: {mode.display}: {record['error']}", file=sys.stderr)
        left = None if index + 1 == len(cases) else f"{index + 1} of {len(cases)} cases finished"
        text = session.write(cases[:index + 1], results, left)
        print(f"{case['name']}: done ({index + 1} of {len(cases)})", file=sys.stderr)
    print(text, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
