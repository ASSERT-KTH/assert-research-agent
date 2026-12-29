#!/usr/bin/env python3
"""PreToolUse(Bash): every run is either confirmatory or exploratory, and says so.

Directories come from `study(cwd)`: environment, else osaudit.toml [study] (CONVENTIONS.md).
An osaudit.toml without its schema URL (audit-v1) blocks every run until fixed.

A run is a command that executes a script: through an interpreter or runner
(python, bash, uv run, osaudit run, sbatch, ...) or by its path. Reading code
(cat, grep, git log) never is.

Each part of a command is judged in the git work tree where it runs: after `cd DIR` (or
`pushd DIR`) in the command, in DIR's tree; a script named by a path into another work tree,
in that tree. A linked worktree's committed pre-registrations license its runs: what makes a
run confirmatory is that its registration is committed before the data, not the branch.

The run declares its mode (`osaudit run --prereg FILE` or `--explore LOG`), wherever its script
lives. Without a flag, the directory of the script is the default.

- Confirmatory run: a run matching the run pattern (default: a path under
  experiments/), without `--explore`. Each experiment it invokes (experiments/<name>) must be
  named by a pre-registration committed in the prereg directory, with no
  uncommitted edits and a valid TOML front matter (hypothesis, data, α, m, ...)
  — i.e. fixed for *this* experiment before the data. When osaudit.toml exists,
  the run must also go through `osaudit run --prereg <file>`, so the result
  records its mode and osaudit refuses a run on data already seen. If a custom
  run pattern names no experiment, any committed pre-registration is accepted.
- Exploratory run: `osaudit run --explore LOG`, or an undeclared run matching the
  explore pattern (default: a path under explore/). Allowed without a
  pre-registration, but only with a valid exploration log (schema URL, mode,
  holdout, data_seen): the LOG it names, or any log of the explore directory
  when it names none. Data-dependent choices are written down as they are made.

Any shell command that writes a committed pre-registration (redirection,
tee, sed -i, mv/cp/rm, git checkout/restore…) is refused on both harnesses:
the edit tools are guarded by guard_prereg, and the shell must not be the
way around it. Writing a new, uncommitted pre-registration is allowed.
"""

from __future__ import annotations

from pathlib import Path

from _common import (
    AMEND_RULES,
    Run,
    Study,
    changed_paths,
    committed_preregs,
    emit,
    git,
    log_problems,
    prereg_problems,
    read_event,
    repo_root,
    runs,
    shell_write_targets,
    study,
)


def committed_preregs_naming(cwd: str, s: Study, ref: str) -> list[str]:
    """Pre-registrations whose committed (HEAD) text contains ref."""
    hits = git(cwd, "grep", "-l", "-F", ref, "HEAD", "--", f"{s.prereg}/*.md").splitlines()
    return [h.split(":", 1)[1] for h in hits]


def explore_way(s: Study) -> str:
    return (
        "or, to look at data first, use the research-method skill (explore.md) and run it as "
        f"`osaudit run --explore {s.explore}/<log>.md --input <data> -o {s.results}/<name>.json -- <command>` "
        "(the result is then EXPLORATORY)."
    )


def confirmatory_reason(cwd: str, s: Study, cmd: str, run: str) -> str | None:
    cwd = str(repo_root(cwd))  # the study's paths are repo-relative, git pathspecs are cwd-relative
    dirty = {p for p in changed_paths(cwd) if p.startswith(s.prereg + "/")}
    refs = sorted(set(s.experiment_pattern.findall(run)))
    if not refs:
        tracked = [p for p in git(cwd, "ls-files", s.prereg).splitlines() if p.endswith(".md")]
        if not tracked:
            return (
                f"No committed pre-registration in {s.prereg}/, so this run cannot be confirmatory. "
                f"Use the research-method skill (preregister.md) and commit it; {explore_way(s)}"
            )
        if dirty:
            return f"Pre-registration has uncommitted edits ({', '.join(sorted(dirty))}). Commit it before running, so the bar is fixed before the result."
        return None
    for ref in refs:
        preregs = committed_preregs_naming(cwd, s, ref)
        if not preregs:
            return (
                f"No committed pre-registration in {s.prereg}/ names {ref}, so this run cannot be confirmatory. "
                f"Use the research-method skill (preregister.md; its experiments list names {ref}) and commit it; {explore_way(s)}"
            )
        stale = sorted(dirty.intersection(preregs))
        if stale:
            return f"Pre-registration for {ref} has uncommitted edits ({', '.join(stale)}). Commit it before running, so the bar is fixed before the result."
        valid = [p for p in preregs if not prereg_problems(git(cwd, "show", f"HEAD:./{p}"))]
        if not valid:
            problems = "; ".join(prereg_problems(git(cwd, "show", f"HEAD:./{preregs[0]}")))
            return f"{preregs[0]} is not a machine-readable pre-registration: {problems}. See the research-method skill (preregister.md: TOML front matter), commit, then run."
        if s.osaudit_toml and not any(f"--prereg {p}" in cmd or f"--prereg={p}" in cmd for p in valid):
            return (
                f"osaudit.toml exists: run it as `osaudit run --prereg {valid[0]} --input <data> -o {s.results}/<name>.json -- <command>`, "
                "so the result records its mode and pre-registration (CONVENTIONS.md, Runs and reports)."
            )
    return None


def exploratory_reason(s: Study, run: Run) -> str | None:
    if run.explore is not None:
        log = Path(run.here) / run.explore
        problems = log_problems(log.read_text(encoding="utf-8")) if log.is_file() else ["it does not exist"]
        if problems:
            return f"{run.explore} is not a valid exploration log: {'; '.join(problems)}. See the research-method skill (explore.md)."
        return None
    logs = sorted((Path(run.tree) / s.explore).glob("*.md"))
    if not logs:
        return (
            f"Exploratory run without an exploration log. Use the research-method skill (explore.md): open {s.explore}/<date>-<slug>.md, "
            "reserve the holdout, then log every data-dependent choice as you make it."
        )
    if all(log_problems(p.read_text(encoding="utf-8")) for p in logs):
        problems = log_problems(logs[0].read_text(encoding="utf-8"))
        return (
            f"No valid exploration log in {s.explore}/ ({logs[0].name}: {'; '.join(problems)}). "
            "See the research-method skill (explore.md: TOML front matter with schema, mode, holdout, data_seen)."
        )
    return None


def run_reason(cmd: str, run: Run) -> str | None:
    """Why `run`, a part of `cmd`, must not happen."""
    s = study(run.tree)
    confirmatory, exploratory = s.run_pattern.search(run.text), s.explore_pattern.search(run.text)
    if s.audit_problem and (confirmatory or exploratory or run.explore is not None):
        return f"{s.audit_problem} (CONVENTIONS.md, Repository). Fix it before any run."
    if run.explore is not None and run.prereg is None:
        return exploratory_reason(s, run)
    if confirmatory:
        return confirmatory_reason(run.tree, s, cmd, run.text)
    if exploratory and run.prereg is None:
        return exploratory_reason(s, run)
    return None  # not a run of the study, or `--prereg` outside experiments/, which osaudit judges


event = read_event()
cmd = (event.get("tool_input") or {}).get("command", "")
cwd = event.get("cwd") or "."

# Each part of the command is judged where it runs: after `cd ../wt`, in that worktree.
written = sorted({p for here, t in shell_write_targets(cmd, cwd) for p in committed_preregs(here, t)})

reason = None
if written:
    reason = (
        f"{', '.join(written)}: committed pre-registration, written from the shell. Refused on every harness: "
        f"stop and ask the operator to make or approve the edit. {AMEND_RULES}"
    )
else:
    # only what executes a script is a run; reading code is not
    reason = next((r for run in runs(cmd, cwd) if (r := run_reason(cmd, run))), None)

if reason:
    emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}})
