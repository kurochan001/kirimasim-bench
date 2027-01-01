# Contributing to kirimasim-bench

[日本語](CONTRIBUTING.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

These rules were written on 2026-12-07 as a start, from those of kirimasim-regress. M0 of the [plan](docs/PLAN.md) proposes their final form, and the maintainer approves it. AI assistants follow [AGENTS.md](AGENTS.md) as well.

## What we accept for now

kirimasim-bench has its [plan](docs/PLAN.md), its runners and its workloads, and no result yet. For now it accepts issues: questions about the plan, proposals of simulators or workloads, and reports of a measurement that looks wrong. Pull requests are not accepted; collaborators push to `main`.

In an issue, do not paste the output of a commercial simulator, the text, figures or example code of IEEE 1800, code written by others, or confidential information of an employer. Cite clause numbers, describe things in your own words, and write your own small examples.

## Who decides

The maintainer decides what the plan lists in "Approvals this plan needs": the plan itself, the licence, these rules, each new dependency, the formats of files, the simulators and workloads, and what moves from kirimasim. Work on any of them starts with a proposal.

## Proposals

- Each milestone, or each part of one, starts with a note `docs/notes/<name>-proposal.md` and its Japanese version.
- A proposal gives the choices, a recommended one, what is not confirmed, and what it changes in the plan.
- The implementation follows the approval, in later commits.

## Documents

- Every document is written in English, with a Japanese version beside it: `X.md` and `X.ja.md`, changed in the same commit. The English text is the main version. Each figure is `X.svg`, with `X.ja.svg`.
- Sentences are short and plain. Bold is not used.
- What was not checked is written as "not confirmed" (未確認), with a way to check it. Versions are those that were looked up.
- Public text names no private path, host or machine, no person other than by a GitHub account, and nothing about a workplace.

## Measurements

- A result names every tool's version or commit, the options, and the CPU model, cores, memory and OS of the machine, and nothing that identifies the machine or a person.
- Results are committed as they were measured. A session found to be wrong is marked, not rewritten.
- Timings from GitHub's shared runners are not results.
- Timings that an AI assistant takes on the maintainer's machine may be committed as reference values when the maintainer says so. They go in a note that says so at its top and gives the machine, the load and the commands. They are not results: no figure, summary or comparison uses them.

## Clean room

- Do not read source code under the GPL, the LGPL or the EUPL, in any version: Icarus Verilog and Verilator among others. Build and run those tools, and read their documentation. Do not copy their code or tests into this repository.
- Commercial simulators: never run one for this project, and never commit or post its output.
- Do not copy the text, figures or example code of IEEE 1800. Give clause numbers and your own words.

## Commits

- One purpose in a commit. Messages are in English, with a first line of at most 72 characters.
- A commit made with an AI tool carries the trailer `Assisted-by: <tool>:<model id>`. It carries no `Co-Authored-By` for the tool, and no `Signed-off-by`: the project does not use the DCO.
- The author address of commits is the GitHub noreply address.

## Before a push

- `main` takes direct pushes. Run `python3 tools/local_ci.py` before a push; it checks the licence lines, lint, the tests and the documents, and prints a summary.

## AI assistance and verification evidence

Follow the [AI policy](AI_POLICY.md). Record AI assistance with `Assisted-by: <tool>:<model and version>`. Do not credit AI as a co-author. Separate changes to existing test expectations from implementation.

### Use of commercial simulators and other commercial EDA tools

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, and publication of comparisons and evaluation results.

To avoid license violations, keep development independent and make verification reproducible, this project prohibits the following activities regardless of the license terms of any individual product.

- Running commercial simulators or other commercial electronic design automation (EDA) tools for the purpose of development, investigation, comparison, or verification within this project
- Comparing behavior, performance or results with those of these products
- Reverse engineering these products or investigating how they work internally
- Asking a third party to perform any of the above activities
- Using or posting output or diagnostics from these products

This prohibition also covers third-party results, anonymized excerpts and summaries. Sharing this material through file attachments or external links is also prohibited.

Base implementation and verification on published standards and specifications, minimal examples you create to reproduce the behavior, analytical solutions, independent reference models and [open-source tools approved by the project](docs/OPEN_SOURCE_TOOLS.md).

When reporting a problem, cite the relevant clause or specification section and provide your own minimal example.
