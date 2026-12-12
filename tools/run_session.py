#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim Authors
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Run the workloads on the simulators, or check that they agree.

Adapted from kirimasim's tools/bench.py, which is under the same licence.

The runner reads simulators/lock.toml and workloads/w1.toml, fetches each
design at its pinned commit into .cache/workloads and checks its SHA-256, then
builds the design for each simulator with that simulator's adapter under
simulators/.

The method is the one of kirimasim's tools/bench.py (docs/PLAN.md, principle
5): each design takes +n=<count>, the time is the difference between a run
with the count and a run with 1, each tool runs once before it is timed, then
--runs times with each count, and the medians are subtracted. The order of the
tools rotates from one design to the next. Build time is kept apart.

With --check, every case runs once with +n=1 and must print its expected_small
line; no timing is kept. That is what CI runs.

    python3 tools/run_session.py --exe kirimasim=<path> --exe icarus=<path> \\
        --exe verilator=<path> --out results/<date>-<platform>
    python3 tools/run_session.py --exe icarus=<path> --check
"""

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAIL = 4000
TIMEOUT = 600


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


def watch_peak(pid: int, name: str, done: threading.Event, peak: list) -> None:
    """Keeps in peak[0] the last VmHWM, in KiB, of the process once it runs
    the program called name. On Linux, ru_maxrss of a child includes the
    memory of the Python process it was started from, until it ran the
    program, so a program smaller than this script shows this script's size;
    VmHWM counts the program alone. The samples before the program runs, when
    the process is still a copy of Python, are left out by its name."""
    status = Path(f"/proc/{pid}/status")
    while not done.is_set():
        try:
            text = status.read_text(errors="ignore")
        except OSError:
            return
        comm = re.search(r"^Name:\s*(.*)$", text, re.M)
        hwm = re.search(r"^VmHWM:\s*(\d+) kB", text, re.M)
        if comm and hwm and comm.group(1) == name[:15]:
            peak[0] = int(hwm.group(1))
        done.wait(0.01)


def run_command(cmd: list[str], cwd: Path, timeout: int, env: dict | None = None) -> dict:
    """Runs cmd; returns its seconds, its maximum RSS in MiB, its exit code,
    whether it was stopped at the time limit, its standard output and the
    end of its standard error. On Linux the RSS is the program's VmHWM, or
    None for a run too short to sample; on macOS it is ru_maxrss."""
    stopped, done, peak = threading.Event(), threading.Event(), [None]
    linux = sys.platform.startswith("linux")
    with tempfile.TemporaryFile() as err:
        start = time.monotonic()
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=err, text=True, env=env)

        def stop() -> None:
            stopped.set()
            p.kill()

        timer = threading.Timer(timeout, stop)
        timer.start()
        watcher = None
        if linux:
            watcher = threading.Thread(target=watch_peak, args=(p.pid, Path(cmd[0]).name, done, peak))
            watcher.start()
        out = p.stdout.read()
        _, status, usage = os.wait4(p.pid, 0)
        seconds = time.monotonic() - start
        done.set()
        timer.cancel()
        if watcher is not None:
            watcher.join()
        p.returncode = 0  # reaped by wait4 above
        p.stdout.close()
        err.seek(0)
        messages = err.read().decode(errors="replace")
    rc = os.WEXITSTATUS(status) if os.WIFEXITED(status) else 128 + os.WTERMSIG(status)
    if linux:
        rss = None if peak[0] is None else peak[0] / (1 << 10)
    else:
        rss = usage.ru_maxrss / (1 << 20)  # in bytes on macOS
    return {"seconds": seconds, "max_rss_mib": rss, "rss_source": "VmHWM" if linux else "ru_maxrss",
            "exit_code": rc, "timed_out": stopped.is_set(), "stdout": out, "stderr": messages}


def scrub(text: str, work: Path) -> str:
    """Puts names in place of the directories of this machine, so that
    results.json holds no home directory or user name."""
    return (text.replace(str(work), "${WORK}").replace(str(ROOT), "${PROJECT_ROOT}")
            .replace(str(Path.home()), "${HOME}"))


def build_steps(steps: list[list[str]], work: Path, timeout: int) -> dict:
    """Runs the build steps in order, up to the first that fails."""
    record = {"seconds": 0.0, "steps": []}
    for cmd in steps:
        r = run_command(cmd, work, timeout)
        record["seconds"] += r["seconds"]
        record["steps"].append({"command": [Path(cmd[0]).name] + [scrub(a, work) for a in cmd[1:]],
                                "seconds": r["seconds"], "exit_code": r["exit_code"],
                                "timed_out": r["timed_out"]})
        if r["exit_code"] != 0 or r["timed_out"]:
            record["error"] = (f"{Path(cmd[0]).name} "
                               + ("reached the time limit" if r["timed_out"] else f"exit code {r['exit_code']}"))
            record["diagnostics"] = scrub((r["stdout"] + r["stderr"])[-TAIL:], work)
            break
    return record


def sample(adapter_module, name: str, r: dict) -> dict:
    """One run's record. An adapter with a cycles function, as W4's has, adds the run's cycle count."""
    record = {"seconds": r["seconds"], "max_rss_mib": r["max_rss_mib"], "rss_source": r["rss_source"],
              "exit_code": r["exit_code"], "timed_out": r["timed_out"],
              "result_line": adapter_module.result_line(r["stdout"], name)}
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


def measure(adapter_module, exe: str, case: dict, design: Path, runs: int, timeout: int) -> dict:
    """Builds and times one case on one simulator, and returns its record."""
    name = case["name"]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        steps = adapter_module.build(exe, design, work)
        build = None if steps is None else build_steps(steps, work, timeout)
        record = {"build_seconds": None if build is None else build["seconds"], "build": build}
        if build is not None and "error" in build:
            record.update({"error": build["error"], "stage": "build", "diagnostics": build["diagnostics"]})
            return record
        warm = run_command(adapter_module.command(exe, design, work, 1), work, timeout)
        small, large = [], []
        for _ in range(runs):
            small.append(run_command(adapter_module.command(exe, design, work, 1), work, timeout))
            large.append(run_command(adapter_module.command(exe, design, work, case["count"]), work, timeout))
    record["runs"] = {"warmup": [sample(adapter_module, name, warm)],
                      "small": [sample(adapter_module, name, r) for r in small],
                      "large": [sample(adapter_module, name, r) for r in large]}
    for stage, rs in (("warmup", [warm]), ("small", small), ("large", large)):
        for r in rs:
            if r["timed_out"]:
                return failure(record, stage, "reached the time limit", r, work)
            if r["exit_code"] != 0:
                return failure(record, stage, f"exit code {r['exit_code']}", r, work)
    for r in [warm] + small:
        line = adapter_module.result_line(r["stdout"], name)
        if line != case["expected_small"]:
            return failure(record, "output", f"result line {line!r}, expected {case['expected_small']!r}", r, work)
    for r in large:
        line = adapter_module.result_line(r["stdout"], name)
        if line != case["expected"]:
            return failure(record, "output", f"result line {line!r}, expected {case['expected']!r}", r, work)
    base = statistics.median(r["seconds"] for r in small)
    whole = statistics.median(r["seconds"] for r in large)
    record.update({"base_seconds": base, "whole_seconds": whole, "simulation_seconds": whole - base,
                   "max_rss_mib": median_or_none(r["max_rss_mib"] for r in large),
                   "all_seconds": [[r["seconds"] for r in small], [r["seconds"] for r in large]]})
    return record


def check_case(adapter_module, exe: str, case: dict, design: Path, timeout: int) -> str | None:
    """Builds and runs one case with +n=1; returns a problem or None."""
    name = case["name"]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        steps = adapter_module.build(exe, design, work)
        build = None if steps is None else build_steps(steps, work, timeout)
        if build is not None and "error" in build:
            detail = build.get("diagnostics", "").strip()
            return f"build: {build['error']}" + (f"\n{detail}" if detail else "")
        r = run_command(adapter_module.command(exe, design, work, 1), work, timeout)
        if r["timed_out"]:
            return "reached the time limit"
        if r["exit_code"] != 0:
            return f"exit code {r['exit_code']}"
        line = adapter_module.result_line(r["stdout"], name)
        if line != case["expected_small"]:
            return f"result line {line!r}, expected {case['expected_small']!r}"
    return None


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


def first_line(command: list[str]) -> str:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except OSError:
        return "unknown"
    lines = (p.stdout or p.stderr).strip().splitlines()
    return lines[0] if lines else "unknown"


def version_of(name: str, exe: str, adapter_module, lock: dict) -> str:
    """The first line of a tool's version, or its commit when it has no --version."""
    option = adapter_module.VERSION_OPTION
    if option is None:
        return f"commit {lock['tools'][name]['commit']}"
    return first_line([exe, option])


def machine() -> dict:
    info = {"os": platform.platform(), "cores": os.cpu_count(),
            "load_average": [round(x, 2) for x in os.getloadavg()]}
    if sys.platform == "darwin":
        info["cpu"] = first_line(["sysctl", "-n", "machdep.cpu.brand_string"])
        mem = first_line(["sysctl", "-n", "hw.memsize"])
        info["memory_gib"] = round(int(mem) / (1 << 30)) if mem.isdigit() else None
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


def cell(record: dict | None, key: str) -> str:
    if record is None:
        return "—"
    if "skipped" in record:
        return "skipped"
    if "error" in record:
        return f"fails ({record.get('stage', 'unknown')})"
    value = record.get(key)
    return "—" if value is None else f"{value:.3f} s"


def summary(cases: list[dict], tools: list[str], adapters: dict, results: dict, info: dict) -> str:
    display = {t: adapters[t].DISPLAY for t in tools}
    head = "| Design | Class | Count | " + " | ".join(display[t] for t in tools) + " |"
    rule = "| --- | --- | --- |" + " --- |" * len(tools)
    out = ["Simulation seconds (median of the runs with the count, less the median",
           "of the runs with +n=1):", "", head, rule]
    for case in cases:
        out.append(f"| {case['name']} | {case['class']} | {case['count']:,} | "
                   + " | ".join(cell(results[t].get(case["name"]), "simulation_seconds") for t in tools) + " |")
    out += ["", "Seconds of a run with +n=1 (start, reading the design, front end):", "", head, rule]
    for case in cases:
        out.append(f"| {case['name']} | {case['class']} | 1 | "
                   + " | ".join(cell(results[t].get(case["name"]), "base_seconds") for t in tools) + " |")
    out += ["", "Build seconds (once):", "", head, rule]
    for case in cases:
        out.append(f"| {case['name']} | {case['class']} | | "
                   + " | ".join(cell(results[t].get(case["name"]), "build_seconds") for t in tools) + " |")
    out += ["", "Maximum RSS of a run with the count (MiB, median):", "", head, rule]
    for case in cases:
        cells = []
        for t in tools:
            r = results[t].get(case["name"])
            cells.append("—" if r is None or "skipped" in r or "error" in r or r["max_rss_mib"] is None
                         else f"{r['max_rss_mib']:.1f}")
        out.append(f"| {case['name']} | {case['class']} | {case['count']:,} | " + " | ".join(cells) + " |")
    out += ["", "Versions:", ""] + [f"- {display[t]}: {info['versions'][t]}" for t in tools]
    m = info["machine"]
    out += ["", f"Machine: {m['cpu']}, {m['cores']} cores, {m['memory_gib']} GiB, {m['os']}; "
                f"load average before the runs {m['load_average']}; {info['runs']} runs each."]
    return "\n".join(out) + "\n"


def parse_exe(value: str) -> tuple[str, str]:
    name, _, path = value.partition("=")
    if not name or not path:
        raise argparse.ArgumentTypeError("write --exe NAME=PATH")
    return name, path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--exe", action="append", type=parse_exe, default=[],
                    help="a simulator and its executable, as NAME=PATH; repeat it")
    ap.add_argument("--runs", type=int, default=5, help="runs with each count (default 5)")
    ap.add_argument("--check", action="store_true", help="run every case once with +n=1 and check its line")
    ap.add_argument("--only", nargs="*", help="names of the cases to run")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache/workloads", help="where the designs are fetched")
    ap.add_argument("--timeout", type=int, default=TIMEOUT, help=f"seconds for one run (default {TIMEOUT})")
    ap.add_argument("--out", type=Path, help="directory for results.json and summary.md")
    a = ap.parse_args(argv)

    problems = CHECK_LISTS.check(ROOT, fetch_files=False)[0]
    if problems:
        for path, message in problems:
            print(f"{path}: {message}", file=sys.stderr)
        return 1
    lock_path = ROOT / "simulators/lock.toml"
    list_path = ROOT / "workloads/w1.toml"
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    workloads = tomllib.loads(list_path.read_text(encoding="utf-8"))
    sources = workloads["sources"]
    cases = workloads["cases"]
    if a.only:
        cases = [case for case in cases if case["name"] in a.only]
        if not cases:
            ap.error("no case matches --only")
    if not a.exe:
        ap.error("give at least one --exe NAME=PATH")
    for name, _ in a.exe:
        if name not in lock["tools"]:
            ap.error(f"{name} is not a tool of simulators/lock.toml")
    if not a.check and a.out is None:
        ap.error("--out is needed without --check")

    tools = [name for name, _ in a.exe]
    exes = {name: (str(Path(path).resolve()) if os.sep in path else path) for name, path in a.exe}
    adapters = {name: adapter(name) for name in tools}
    started = time.monotonic()
    failed = False

    if a.check:
        for case in cases:
            design = design_file(case, sources, a.cache)
            for name in tools:
                skip = next((entry for entry in case.get("skip", []) if entry["simulator"] == name), None)
                if skip is not None:
                    print(f"{case['name']}: {adapters[name].DISPLAY}: skipped ({skip['reason']})")
                    continue
                problem = check_case(adapters[name], exes[name], case, design, a.timeout)
                if problem is None:
                    print(f"{case['name']}: {adapters[name].DISPLAY}: ok")
                else:
                    failed = True
                    print(f"{case['name']}: {adapters[name].DISPLAY}: {problem}", file=sys.stderr)
        print(f"checked {len(cases)} cases on {len(tools)} simulators in {time.monotonic() - started:.1f} s")
        return 1 if failed else 0

    versions = {name: version_of(name, exes[name], adapters[name], lock) for name in tools}
    info = {"machine": machine(), "runs": a.runs, "timeout_seconds": a.timeout, "versions": versions}
    counts, results = {}, {name: {} for name in tools}
    for index, case in enumerate(cases):
        counts[case["name"]] = case["count"]
        design = design_file(case, sources, a.cache)
        order = tools[index % len(tools):] + tools[:index % len(tools)]
        for name in order:
            skip = next((entry for entry in case.get("skip", []) if entry["simulator"] == name), None)
            if skip is not None:
                results[name][case["name"]] = {"skipped": skip["reason"]}
                continue
            record = measure(adapters[name], exes[name], case, design, a.runs, a.timeout)
            results[name][case["name"]] = record
            if "error" in record:
                failed = True
                print(f"{case['name']}: {adapters[name].DISPLAY}: {record['error']}", file=sys.stderr)

    a.out.mkdir(parents=True, exist_ok=True)
    document = {"schema": 1, "lock": hashlib.sha256(lock_path.read_bytes()).hexdigest(), "status": "ok",
                "info": info, "counts": counts, "results": results}
    (a.out / "results.json").write_text(json.dumps(document, indent=1) + "\n")
    text = summary(cases, tools, adapters, results, info)
    (a.out / "summary.md").write_text(text)
    print(text, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
