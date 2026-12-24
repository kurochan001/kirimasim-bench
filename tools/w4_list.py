#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-bench Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""Write a W4 design list from RTLMeter's descriptor.yaml.

docs/notes/rtlmeter-proposal.md, P4 A: each design's descriptor is written
once into TOML, with its SHA-256, so that a new pin of RTLMeter shows every
change. The tool reads a checkout of RTLMeter at the commit that the list
pins. It keeps the settings of kirimasim-bench that the list already has:
its name, the design and configuration, the tests it uses, the licence that
was read, the pass lines, a notice, the defines and the options for each
simulator with their reasons, the skips and the recorded cycle counts. It writes everything else from the
descriptor, with the SHA-256 of every file a run needs, the C++ files that a
testbench calls through DPI-C among them (docs/notes/rtlmeter-stage3-proposal.md, S4).

    python3 tools/w4_list.py --rtlmeter <checkout> workloads/w4/xuantie_c906.toml

The descriptor is combined as RTLMeter's docs/source/descriptor.rst says:
the root compile descriptor, then the configuration's; for each test, the
common execute descriptor, the test's, the configuration's common one, then
the configuration's test. Scalars are replaced, lists appended, mappings
merged. Only the subset of YAML that the descriptors use is read, so that no
YAML package is needed.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

# The settings of kirimasim-bench, kept when the list is written again.
SETTINGS = ("schema", "kind", "name", "design", "configuration", "repository", "commit", "licence",
            "pass_lines")
# Settings that a list may have.
OPTIONAL = ("notice",)
ITERATIONS = re.compile(r"^\+iterations=(\d+)$")
# A key may have blanks before its colon, as XiangShan's "NO_XS_ASSERT_BEFORE : 5".
KEY = re.compile(r"^(\w[\w.+-]*)[ \t]*:(?:\s+(.*))?$")


# A reader for the YAML of the descriptors.

def strip_comment(line: str) -> str:
    """The line without a comment, which starts with # at its start or after a space, outside quotes."""
    quote = None
    for index, char in enumerate(line):
        if quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1] in " \t"):
            return line[:index]
    return line


def depth(text: str) -> int:
    return text.count("[") + text.count("{") - text.count("]") - text.count("}")


def logical_lines(text: str) -> list[tuple[int, str]]:
    """The lines with their indentation, without comments and blank lines; a
    flow that spans lines is joined into one."""
    out, pending = [], None
    for raw in text.splitlines():
        line = strip_comment(raw).rstrip()
        if not line.strip():
            continue
        if line.strip() == "---":
            continue
        if pending is not None:
            pending[1] += " " + line.strip()
            if depth(pending[1]) <= 0:
                out.append((pending[0], pending[1]))
                pending = None
            continue
        indent = len(line) - len(line.lstrip(" "))
        if "\t" in line[:indent + 1]:
            raise ValueError(f"tabs are not read: {raw!r}")
        if depth(line) > 0:
            pending = [indent, line.strip()]
        else:
            out.append((indent, line.strip()))
    if pending is not None:
        raise ValueError(f"a flow is not closed: {pending[1]!r}")
    return out


def scalar(text: str):
    """A plain or quoted scalar, or a flow sequence or mapping of them."""
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [scalar(part) for part in split_flow(inner)] if inner else []
    if text.startswith("{") and text.endswith("}"):
        inner = text[1:-1].strip()
        out = {}
        for part in split_flow(inner) if inner else []:
            key, _, value = part.partition(":")
            out[key.strip()] = scalar(value) if value.strip() else None
        return out
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    if text in ("~", "null", ""):
        return None
    if text in ("true", "false"):
        return text == "true"
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if text[:1] in "&*|>!%@`":
        raise ValueError(f"this YAML is not read: {text!r}")
    return text


def split_flow(text: str) -> list[str]:
    parts, level, quote, start = [], 0, None, 0
    for index, char in enumerate(text):
        if quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char in "[{":
            level += 1
        elif char in "]}":
            level -= 1
        elif char == "," and level == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def block(lines: list, index: int, indent: int):
    """The node that starts at lines[index] with this indentation, and the index after it."""
    if lines[index][1] == "-" or lines[index][1].startswith("- "):
        items = []
        while index < len(lines) and lines[index][0] == indent and (
                lines[index][1] == "-" or lines[index][1].startswith("- ")):
            rest = lines[index][1][1:].strip()
            if not rest:
                if index + 1 < len(lines) and lines[index + 1][0] > indent:
                    value, index = block(lines, index + 1, lines[index + 1][0])
                else:
                    value, index = None, index + 1
            elif KEY.match(rest) and not rest.startswith(("[", "{")):
                # A mapping that starts on the line of its dash.
                lines[index] = (indent + 2, rest)
                value, index = block(lines, index, indent + 2)
            else:
                value, index = scalar(rest), index + 1
            items.append(value)
        return items, index
    mapping = {}
    while index < len(lines) and lines[index][0] == indent:
        match = KEY.match(lines[index][1])
        if not match:
            raise ValueError(f"not a key: {lines[index][1]!r}")
        key, rest = match.group(1), match.group(2)
        if key in mapping:
            raise ValueError(f"the key {key} is given twice")
        index += 1
        if rest is not None and rest.strip():
            mapping[key] = scalar(rest)
        elif index < len(lines) and (lines[index][0] > indent or (
                lines[index][0] == indent and lines[index][1].startswith("- "))):
            mapping[key], index = block(lines, index, lines[index][0])
        else:
            mapping[key] = None
    return mapping, index


def parse_yaml(text: str):
    lines = logical_lines(text)
    if not lines:
        return None
    value, index = block(lines, 0, lines[0][0])
    if index != len(lines):
        raise ValueError(f"cannot read the line {lines[index][1]!r}")
    return value


# Combining the descriptor, as RTLMeter's docs/source/descriptor.rst says.

def combine(earlier, later):
    if later is None:
        return earlier
    if earlier is None:
        return later
    if isinstance(earlier, list) and isinstance(later, list):
        return earlier + later
    if isinstance(earlier, dict) and isinstance(later, dict):
        return {**earlier, **later}
    return later


def combine_all(*descriptors) -> dict:
    out = {}
    for descriptor in descriptors:
        for key, value in (descriptor or {}).items():
            out[key] = combine(out.get(key), value)
    return out


def case_descriptors(descriptor: dict, configuration: str) -> tuple[dict, dict]:
    """The combined compile descriptor, and the combined execute descriptor of each test."""
    configurations = descriptor.get("configurations") or {}
    if configurations and configuration not in configurations:
        raise SystemExit(f"the descriptor has no configuration {configuration!r}: {', '.join(configurations)}")
    if not configurations and configuration != "default":
        raise SystemExit("the descriptor has no configurations; use \"default\"")
    chosen = configurations.get(configuration) or {}
    compile = combine_all(descriptor.get("compile"), chosen.get("compile"))
    execute = descriptor.get("execute") or {}
    chosen_execute = chosen.get("execute") or {}
    names = list(execute.get("tests") or {}) + [
        name for name in (chosen_execute.get("tests") or {}) if name not in (execute.get("tests") or {})]
    tests = {name: combine_all(execute.get("common"), (execute.get("tests") or {}).get(name),
                               chosen_execute.get("common"), (chosen_execute.get("tests") or {}).get(name))
             for name in names}
    return compile, tests


# Writing the list.

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def string(value: str) -> str:
    return json.dumps(value)


def strings(values: list) -> str:
    return "[" + ", ".join(string(v) for v in values) + "]"


def files_entry(folder: Path, path: str) -> dict:
    target = folder / path
    if not target.is_file():
        raise SystemExit(f"{target} does not exist")
    return {"path": path, "sha256": digest(target)}


def describe(settings: dict, checkout: Path) -> dict:
    """The list's content: the settings, and what the descriptor at the checkout says."""
    folder = checkout / "designs" / settings["design"]
    descriptor_path = folder / "descriptor.yaml"
    descriptor = parse_yaml(descriptor_path.read_text(encoding="utf-8"))
    compile, tests = case_descriptors(descriptor, settings["configuration"])
    data = {"descriptor_sha256": digest(descriptor_path), "top": compile["topModule"],
            "main_clock": compile["mainClock"],
            "verilog_defines": [name if value is None else f"{name}={value}"
                                for name, value in (compile.get("verilogDefines") or {}).items()],
            "verilator_arguments": [str(v) for v in compile.get("verilatorArgs") or []],
            "origin": [{"repository": entry["repository"], "commit": entry["revision"],
                        "licences": list(entry.get("licenses") or [])} for entry in descriptor["origin"]],
            "sources": [files_entry(folder, p) for p in compile.get("verilogSourceFiles") or []],
            "includes": [files_entry(folder, p) for p in compile.get("verilogIncludeFiles") or []],
            "cpp_defines": [name if value is None else f"{name}={value}"
                            for name, value in (compile.get("cppDefines") or {}).items()],
            "cpp_sources": [files_entry(folder, p) for p in compile.get("cppSourceFiles") or []],
            "cpp_includes": [files_entry(folder, p) for p in compile.get("cppIncludeFiles") or []]}
    data["licence_files"] = [files_entry(folder, name) for entry in data["origin"] for name in entry["licences"]]
    hooks = {test.get("postHook") for test in tests.values()}
    if len(hooks) != 1 or None in hooks:
        raise SystemExit("every test needs the same postHook")
    data["post_hook"] = files_entry(folder, hooks.pop())
    chosen = []
    recorded = {test["name"]: test for test in settings["tests"]}
    for name, test in recorded.items():
        if name not in tests:
            raise SystemExit(f"the descriptor has no test {name!r} in {settings['configuration']!r}")
        found = tests[name]
        entry = {"name": name}
        arguments = []
        for argument in found.get("args") or []:
            match = ITERATIONS.match(str(argument))
            if match:
                entry["count"] = int(match.group(1))
            else:
                arguments.append(str(argument))
        if arguments:
            entry["arguments"] = arguments
        entry["expected_cycles"] = found["expectedCycles"]
        if "count" in entry:
            entry["cycles_small"] = test.get("cycles_small", 0)
            if "count_slow" in test:
                entry.update({"count_slow": test["count_slow"], "cycles_slow": test.get("cycles_slow", 0)})
        entry["files"] = [files_entry(folder, p) for p in found.get("files") or []]
        chosen.append(entry)
    data["tests"] = chosen
    return data


HEADER = """\
# A design of W4 (docs/notes/rtlmeter-proposal.md), from RTLMeter at the
# pinned commit. tools/w4_list.py writes this file from the design's
# descriptor.yaml; it keeps the settings above [[origin]] that are ours
# (the keys before descriptor_sha256, [[defines]], [[options]], [[skip]],
# and the names, cycles_small, count_slow and cycles_slow of [[tests]]), and
# tools/check_lists.py checks it.
"""


def render(settings: dict, data: dict) -> str:
    out = [HEADER]
    for key in SETTINGS:
        value = settings[key]
        out.append(f"{key} = {strings(value) if isinstance(value, list) else string(value) if isinstance(value, str) else value}")
    for key in OPTIONAL:
        if key in settings:
            out.append(f"{key} = {string(settings[key])}")
    out.append(f"descriptor_sha256 = {string(data['descriptor_sha256'])}")
    out.append(f"post_hook = {{ path = {string(data['post_hook']['path'])}, sha256 = {string(data['post_hook']['sha256'])} }}")
    out.append(f"top = {string(data['top'])}")
    out.append(f"main_clock = {string(data['main_clock'])}")
    out.append(f"verilog_defines = {strings(data['verilog_defines'])}")
    out.append("# The descriptor's options of Verilator, kept to show what they were; W4 does not use them (P7).")
    out.append(f"verilator_arguments = {strings(data['verilator_arguments'])}")
    if data["cpp_defines"]:
        out.append(f"cpp_defines = {strings(data['cpp_defines'])}")
    for define in settings.get("defines", []):
        out += ["", "[[defines]]", f"name = {string(define['name'])}", f"reason = {string(define['reason'])}"]
    for option in settings.get("options", []):
        out += ["", "[[options]]", f"simulator = {string(option['simulator'])}",
                f"arguments = {strings(option['arguments'])}", f"reason = {string(option['reason'])}"]
    for skip in settings.get("skip", []):
        out += ["", "[[skip]]", f"simulator = {string(skip['simulator'])}", f"reason = {string(skip['reason'])}"]
    for entry in data["origin"]:
        out += ["", "[[origin]]", f"repository = {string(entry['repository'])}",
                f"commit = {string(entry['commit'])}", f"licences = {strings(entry['licences'])}"]
    for entry in data["licence_files"]:
        out += ["", "[[licence_files]]", f"path = {string(entry['path'])}", f"sha256 = {string(entry['sha256'])}"]
    for test in data["tests"]:
        out += ["", "[[tests]]", f"name = {string(test['name'])}"]
        if "count" in test:
            out.append(f"count = {test['count']}")
        if "arguments" in test:
            out.append(f"arguments = {strings(test['arguments'])}")
        out.append(f"expected_cycles = {test['expected_cycles']}")
        if "count" in test:
            out.append(f"cycles_small = {test['cycles_small']}")
        if "count_slow" in test:
            out += [f"count_slow = {test['count_slow']}", f"cycles_slow = {test['cycles_slow']}"]
        out.append("files = [")
        out += [f"  {{ path = {string(f['path'])}, sha256 = {string(f['sha256'])} }}," for f in test["files"]]
        out.append("]")
    for table in ("includes", "sources", "cpp_includes", "cpp_sources"):
        for entry in data[table]:
            out += ["", f"[[{table}]]", f"path = {string(entry['path'])}", f"sha256 = {string(entry['sha256'])}"]
    return "\n".join(out) + "\n"


def checkout_commit(checkout: Path) -> str:
    result = subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"{checkout} is not a git checkout: {result.stderr.strip()}")
    return result.stdout.strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rtlmeter", type=Path, required=True, help="a checkout of RTLMeter at the pinned commit")
    parser.add_argument("list", type=Path, help="the design list to write, such as workloads/w4/xuantie_c906.toml")
    args = parser.parse_args(argv)
    settings = tomllib.loads(args.list.read_text(encoding="utf-8"))
    missing = [key for key in SETTINGS if key not in settings]
    if missing or not settings.get("tests"):
        raise SystemExit(f"{args.list} needs {', '.join(missing + ([] if settings.get('tests') else ['[[tests]]']))}")
    commit = checkout_commit(args.rtlmeter)
    if commit != settings["commit"]:
        raise SystemExit(f"{args.rtlmeter} is at {commit}, and the list pins {settings['commit']}")
    data = describe(settings, args.rtlmeter)
    args.list.write_text(render(settings, data), encoding="utf-8")
    files = sum(len(data[key]) for key in ("sources", "includes", "cpp_sources", "cpp_includes")) \
        + sum(len(t["files"]) for t in data["tests"])
    print(f"{args.list}: {len(data['tests'])} tests, {files} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
