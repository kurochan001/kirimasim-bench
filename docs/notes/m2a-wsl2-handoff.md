# Handoff to the WSL2 machine, 2026-12-08

[日本語](m2a-wsl2-handoff.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

The WSL2 machine is an x86-64 Linux host of the maintainer. It can build and run Lyra, and its measurements may be committed as results. Work on the branch `handoff/m2a-wsl2`, not on `main`.

## On the machine

1. Fetch the branch and run the local checks:

```sh
git fetch origin handoff/m2a-wsl2
git switch -c m2a-wsl2 --track origin/handoff/m2a-wsl2
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/local_ci.py
```

2. Read `simulators/lock.toml`. Lyra is pinned at `101094e077f965ac867ba15d385b53bd856c50f2`. Build that commit with bazelisk, as Lyra's README says:

```sh
git clone https://github.com/hankhsu1996/lyra.git
cd lyra
git checkout 101094e077f965ac867ba15d385b53bd856c50f2
bazel build //:lyra
```

3. Return to this repository and check the adapter on every case:

```sh
cd /path/to/kirimasim-bench
.venv/bin/python tools/run_session.py \
  --exe lyra=/path/to/lyra/bazel-bin/lyra --check
```

4. If it fails, keep the first error, the failing case and the Lyra command. Do not change the lock file or the designs. Record the failure and push the branch.

5. If it passes, add `docs/notes/m2a-wsl2-result.md` and `docs/notes/m2a-wsl2-result.ja.md`, with what the next section asks for, and push the branch. Do not commit a timing session yet.

## Push back

```sh
git push origin handoff/m2a-wsl2
```

The next session fetches the branch and reads the result.

## What the result note holds

- The Ubuntu version and CPU model, with no host name or user name.
- The Bazel and Lyra versions; Lyra's commit is the pin above.
- The exact command that was run.
- The number of cases that passed or failed, and the first error if there is one.
- What was not run.

## Rules

- Do not read source under the GPL, the LGPL or the EUPL; build and run those tools only.
- Do not commit a private path, host name, user name or a timing from GitHub's runners.
- If the machine is not x86-64 Linux, stop and report that instead of trying to build Lyra.
