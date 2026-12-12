#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Check the lock file and the workload list, and fetch every design.

simulators/lock.toml pins each simulator at a commit and a tag or ref, with the
pattern of the version line that its build must print. A tool built with Cargo
names the Cargo.lock kept beside the lock file, with its SHA-256, so that the
lock file's own digest covers the crates too. workloads/w1.toml names
each case, its source, its SHA-256, the count of work, its class and the result
lines for that count and for 1.

The check fails if a field is missing or wrong, and, unless --no-fetch is
given, if a file at its pinned commit has a different SHA-256. A case's skip
names a simulator of the lock file, and why it is skipped.

The design lists of W4 under workloads/w4/ (docs/notes/rtlmeter-proposal.md)
are checked too, with the C++ files of a design whose testbench calls them
through DPI-C (docs/notes/rtlmeter-stage3-proposal.md, S4). Their fields are
checked always; with fetching, the
descriptor, the licence files and the pass check of each design are fetched
at the pinned commit and compared with their SHA-256. tools/run_w4.py checks
every other file of a design when it fetches it.

    python3 tools/check_lists.py [--root DIRECTORY] [--no-fetch]
"""

import argparse
import hashlib
import re
import sys
import tomllib
import urllib.request
from pathlib import Path

SCHEMAS = {1}
CLASSES = {"common", "fourstate"}
COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
REPOSITORY = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+\.git$")


def load(path, problems):
    """The TOML of a file, or None with a problem."""
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append((path, "the file does not exist"))
    except tomllib.TOMLDecodeError as error:
        problems.append((path, f"the TOML cannot be read: {error}"))
    return None


def text(value):
    return isinstance(value, str) and bool(value)


def check_schema(path, data, problems):
    if data.get("schema") not in SCHEMAS:
        problems.append((path, f"schema is {data.get('schema')!r}, and the check knows {sorted(SCHEMAS)}"))


def check_commit(path, where, value, problems):
    if text(value) and not COMMIT.match(value):
        problems.append((path, f"{where} is not 40 lowercase hex digits: {value}"))


def check_repository(path, where, value, problems):
    if text(value) and not REPOSITORY.match(value):
        problems.append((path, f"{where} is not a GitHub repository URL: {value}"))


def check_lock(path, data, problems):
    """Check the fields of simulators/lock.toml, and return the names of its tools."""
    check_schema(path, data, problems)
    tools = data.get("tools")
    if not isinstance(tools, dict) or not tools:
        problems.append((path, "tools is missing or empty"))
        return set()
    for name, tool in tools.items():
        where = f"tools.{name}"
        if not isinstance(tool, dict):
            problems.append((path, f"{where} is not a table"))
            continue
        for key in ("kind", "repository", "commit", "version_pattern"):
            if not text(tool.get(key)):
                problems.append((path, f"{where}.{key} is missing or empty"))
        check_repository(path, f"{where}.repository", tool.get("repository"), problems)
        check_commit(path, f"{where}.commit", tool.get("commit"), problems)
        if not text(tool.get("tag")) and not text(tool.get("ref")):
            problems.append((path, f"{where} has neither a tag nor a ref"))
        if "cargo_lock" in tool or "cargo_lock_sha256" in tool:
            check_cargo_lock(path, where, tool, problems)
    return set(tools)


def check_cargo_lock(path, where, tool, problems):
    """The Cargo.lock of a tool lies beside the lock file and has the SHA-256 it names."""
    name, digest = tool.get("cargo_lock"), tool.get("cargo_lock_sha256")
    if not text(name) or Path(name).name != name:
        problems.append((path, f"{where}.cargo_lock is not a file name beside the lock file: {name!r}"))
        return
    if not text(digest) or not SHA256.match(digest):
        problems.append((path, f"{where}.cargo_lock_sha256 is not 64 lowercase hex digits: {digest!r}"))
        return
    target = Path(path).parent / name
    if not target.is_file():
        problems.append((path, f"{where}.cargo_lock names {name}, which does not exist"))
    elif hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        problems.append((path, f"{where}.cargo_lock_sha256 does not match {name}"))


def check_workloads(path, data, tools, problems):
    """Check the fields of workloads/w1.toml, and return its cases."""
    check_schema(path, data, problems)
    sources = data.get("sources")
    if not isinstance(sources, dict) or not sources:
        problems.append((path, "sources is missing or empty"))
        sources = {}
    for name, source in sources.items():
        where = f'sources."{name}"'
        if not isinstance(source, dict):
            problems.append((path, f"{where} is not a table"))
            continue
        for key in ("repository", "commit"):
            if not text(source.get(key)):
                problems.append((path, f"{where}.{key} is missing or empty"))
        check_repository(path, f"{where}.repository", source.get("repository"), problems)
        check_commit(path, f"{where}.commit", source.get("commit"), problems)
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        problems.append((path, "cases is missing or empty"))
        return []
    names = set()
    for index, case in enumerate(cases, 1):
        name = case.get("name") if isinstance(case, dict) else None
        where = f"cases[{index}]" + (f" ({name})" if text(name) else "")
        if not isinstance(case, dict):
            problems.append((path, f"{where} is not a table"))
            continue
        for key in ("name", "source", "path", "sha256", "expected", "expected_small", "class"):
            if not text(case.get(key)):
                problems.append((path, f"{where}.{key} is missing or empty"))
        if text(name):
            if name in names:
                problems.append((path, f"{where}.name is used twice"))
            names.add(name)
        if text(case.get("source")) and case["source"] not in sources:
            problems.append((path, f'{where}.source "{case["source"]}" is not in sources'))
        if text(case.get("path")):
            target = Path(case["path"])
            if target.is_absolute() or ".." in target.parts:
                problems.append((path, f"{where}.path is not a path inside the source: {case['path']}"))
        if text(case.get("sha256")) and not SHA256.match(case["sha256"]):
            problems.append((path, f"{where}.sha256 is not 64 lowercase hex digits: {case['sha256']}"))
        count = case.get("count")
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            problems.append((path, f"{where}.count is not a positive integer: {count!r}"))
        if text(case.get("class")) and case["class"] not in CLASSES:
            problems.append((path, f"{where}.class is {case['class']!r}, and the classes are {sorted(CLASSES)}"))
        for key in ("expected", "expected_small"):
            line = case.get(key)
            if text(name) and text(line) and not line.startswith(name + " "):
                problems.append((path, f'{where}.{key} does not start with "{name} "'))
        skip = case.get("skip", [])
        if not isinstance(skip, list):
            problems.append((path, f"{where}.skip is not an array"))
            skip = []
        for position, entry in enumerate(skip, 1):
            if not isinstance(entry, dict) or not text(entry.get("simulator")) or not text(entry.get("reason")):
                problems.append((path, f"{where}.skip[{position}] needs a simulator and a reason"))
            elif entry["simulator"] not in tools:
                problems.append((path, f"{where}.skip names {entry['simulator']}, which the lock file does not pin"))
    return cases


def raw_url(repository, commit, path):
    """The URL of a file of a repository at a commit, on GitHub's raw host."""
    owner_repo = repository.removesuffix(".git").removeprefix("https://github.com/")
    return f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{path}"


def digest_problem(case, content):
    """A problem if the content does not have the SHA-256 of the case, or None."""
    actual = hashlib.sha256(content).hexdigest()
    if actual != case["sha256"]:
        return (f'{case["name"]}: the file at the pinned commit has SHA-256 {actual}, '
                f'and the list says {case["sha256"]}')
    return None


def fetch(url, path, problems, timeout=60):
    """The bytes of a URL, or None with a problem."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.read()
    except (OSError, ValueError) as error:
        problems.append((path, f"cannot fetch {url}: {error}"))
        return None


W4_NAME = re.compile(r"^[a-z0-9_]+$")


def check_entry(path, where, entry, problems):
    """A file of a W4 list: a relative path inside the design and a SHA-256."""
    if not isinstance(entry, dict) or not text(entry.get("path")) or not text(entry.get("sha256")):
        problems.append((path, f"{where} needs a path and a sha256"))
        return False
    target = Path(entry["path"])
    if target.is_absolute() or ".." in target.parts:
        problems.append((path, f"{where}.path is not a path inside the design: {entry['path']}"))
    if not SHA256.match(entry["sha256"]):
        problems.append((path, f"{where}.sha256 is not 64 lowercase hex digits: {entry['sha256']}"))
    return True


def table_list(path, data, key, problems, required=False):
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        problems.append((path, f"{key} is not an array of tables"))
        return []
    if required and not value:
        problems.append((path, f"{key} is missing or empty"))
    return value


def positive(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def check_w4_list(path, data, tools, problems):
    """Check the fields of one W4 design list, and return its tests."""
    check_schema(path, data, problems)
    if data.get("kind") != "rtlmeter":
        problems.append((path, f"kind is {data.get('kind')!r}, and a W4 list has \"rtlmeter\""))
    for key in ("name", "design", "configuration", "repository", "commit", "licence", "descriptor_sha256",
                "top", "main_clock"):
        if not text(data.get(key)):
            problems.append((path, f"{key} is missing or empty"))
    if text(data.get("name")) and not W4_NAME.match(data["name"]):
        problems.append((path, f"name is not lowercase letters, digits and _: {data['name']}"))
    check_repository(path, "repository", data.get("repository"), problems)
    check_commit(path, "commit", data.get("commit"), problems)
    if text(data.get("descriptor_sha256")) and not SHA256.match(data["descriptor_sha256"]):
        problems.append((path, "descriptor_sha256 is not 64 lowercase hex digits"))
    lines = data.get("pass_lines")
    if not isinstance(lines, list) or not lines or not all(text(line) for line in lines):
        problems.append((path, "pass_lines is not a list of lines"))
    check_entry(path, "post_hook", data.get("post_hook"), problems)
    for index, define in enumerate(table_list(path, data, "defines", problems), 1):
        if not text(define.get("name")) or not text(define.get("reason")):
            problems.append((path, f"defines[{index}] needs a name and a reason"))
    for key in ("options", "skip"):
        for index, entry in enumerate(table_list(path, data, key, problems), 1):
            if not text(entry.get("simulator")) or not text(entry.get("reason")):
                problems.append((path, f"{key}[{index}] needs a simulator and a reason"))
            elif entry["simulator"] not in tools:
                problems.append((path, f"{key}[{index}] names {entry['simulator']}, which the lock file does not pin"))
            if key == "options" and not (isinstance(entry.get("arguments"), list)
                                         and all(text(a) for a in entry["arguments"])):
                problems.append((path, f"options[{index}].arguments is not a list of arguments"))
    for index, origin in enumerate(table_list(path, data, "origin", problems, required=True), 1):
        check_repository(path, f"origin[{index}].repository", origin.get("repository"), problems)
        check_commit(path, f"origin[{index}].commit", origin.get("commit"), problems)
        if not text(origin.get("repository")) or not text(origin.get("commit")):
            problems.append((path, f"origin[{index}] needs a repository and a commit"))
    for key in ("licence_files", "sources", "includes", "cpp_sources", "cpp_includes"):
        required = key in ("licence_files", "sources")
        for index, entry in enumerate(table_list(path, data, key, problems, required=required), 1):
            check_entry(path, f"{key}[{index}]", entry, problems)
    for key in ("verilog_defines", "cpp_defines"):
        value = data.get(key, [])
        if not isinstance(value, list) or not all(text(item) for item in value):
            problems.append((path, f"{key} is not a list of defines"))
    if data.get("cpp_includes") and not data.get("cpp_sources"):
        problems.append((path, "cpp_includes is given without cpp_sources"))
    tests = table_list(path, data, "tests", problems, required=True)
    names = set()
    for index, test in enumerate(tests, 1):
        where = f"tests[{index}]" + (f" ({test['name']})" if text(test.get("name")) else "")
        if not text(test.get("name")):
            problems.append((path, f"{where}.name is missing or empty"))
        elif test["name"] in names:
            problems.append((path, f"{where}.name is used twice"))
        else:
            names.add(test["name"])
        if not positive(test.get("expected_cycles")):
            problems.append((path, f"{where}.expected_cycles is not a positive integer"))
        if "count" in test:
            if not positive(test["count"]):
                problems.append((path, f"{where}.count is not a positive integer"))
            small = test.get("cycles_small")
            if not isinstance(small, int) or isinstance(small, bool) or small < 0:
                problems.append((path, f"{where}.cycles_small is not a count of cycles"))
        files = test.get("files")
        if not isinstance(files, list) or not files:
            problems.append((path, f"{where}.files is missing or empty"))
            continue
        for position, entry in enumerate(files, 1):
            check_entry(path, f"{where}.files[{position}]", entry, problems)
    return tests


def check_w4(root, tools, problems, fetch_files):
    """Check every W4 design list; return the numbers of designs, tests and files fetched."""
    designs, tests, fetched, names = 0, 0, 0, set()
    for path in sorted((root / "workloads/w4").glob("*.toml")):
        data = load(path, problems)
        if data is None:
            continue
        designs += 1
        tests += len(check_w4_list(path, data, tools, problems))
        if text(data.get("name")):
            if data["name"] in names:
                problems.append((path, f"the name {data['name']} is used by another list"))
            names.add(data["name"])
        if not fetch_files or not all(text(data.get(k)) for k in ("repository", "commit", "design")):
            continue
        wanted = [{"path": "descriptor.yaml", "sha256": data.get("descriptor_sha256")}, data.get("post_hook"),
                  *data.get("licence_files", [])]
        for entry in wanted:
            if not isinstance(entry, dict) or not text(entry.get("path")) or not text(entry.get("sha256")):
                continue
            url = raw_url(data["repository"], data["commit"], f"designs/{data['design']}/{entry['path']}")
            content = fetch(url, path, problems)
            if content is None:
                continue
            actual = hashlib.sha256(content).hexdigest()
            if actual != entry["sha256"]:
                problems.append((path, f"{entry['path']}: the file at the pinned commit has SHA-256 {actual}, "
                                       f"and the list says {entry['sha256']}"))
            else:
                fetched += 1
    return designs, tests, fetched


def check(root, fetch_files=True):
    """The problems, the numbers of tools and cases, of files fetched, and of W4 designs and tests."""
    root = Path(root).resolve()
    problems = []
    lock_path = root / "simulators/lock.toml"
    list_path = root / "workloads/w1.toml"
    lock = load(lock_path, problems)
    tools = check_lock(lock_path, lock, problems) if lock is not None else set()
    workloads = load(list_path, problems)
    cases = check_workloads(list_path, workloads, tools, problems) if workloads is not None else []
    fetched = 0
    if fetch_files and workloads is not None:
        sources = workloads.get("sources") if isinstance(workloads.get("sources"), dict) else {}
        for case in cases:
            if not isinstance(case, dict) or not all(text(case.get(key)) for key in ("name", "path", "sha256")):
                continue
            source = sources.get(case.get("source"))
            if not isinstance(source, dict) or not text(source.get("repository")) or not text(source.get("commit")):
                continue
            url = raw_url(source["repository"], source["commit"], case["path"])
            content = fetch(url, list_path, problems)
            if content is None:
                continue
            problem = digest_problem(case, content)
            if problem:
                problems.append((list_path, problem))
            else:
                fetched += 1
    designs, tests, w4_fetched = check_w4(root, tools, problems, fetch_files)
    return problems, len(tools), len(cases), fetched + w4_fetched, (designs, tests)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                   help="the root of the repository (default: the parent of tools/)")
    p.add_argument("--no-fetch", action="store_true", help="check the fields only, without fetching the designs")
    a = p.parse_args(argv)
    root = a.root.resolve()
    problems, tools, cases, fetched, (designs, tests) = check(root, fetch_files=not a.no_fetch)
    prefix = str(root) + "/"
    for path, message in problems:
        name = str(path)
        print(f"{name[len(prefix):] if name.startswith(prefix) else name}: {message}")
    if problems:
        print(f"{len(problems)} problems in the lock file and the workload list", file=sys.stderr)
        return 1
    print(f"pins: {tools} tools; workloads: {cases} cases, {designs} W4 designs with {tests} tests, "
          f"{fetched} files fetched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
