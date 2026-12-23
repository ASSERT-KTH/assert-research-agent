"""Shared helpers for research-agent hooks.

Claude Code and Codex use the same hook protocol: event JSON on stdin,
decision JSON on stdout, exit 0. Hooks stay silent when they have nothing
to say.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT_SCHEMA = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/audit-v1.json"
MODE_LABELS = ("CONFIRMATORY", "EXPLORATORY")


@dataclass(frozen=True)
class Study:
    """Repo conventions (CONVENTIONS.md, Repository): environment, else osaudit.toml [study], else defaults."""

    prereg: str
    explore: str
    experiments: str
    results: str
    report: list[str]
    run_pattern: re.Pattern[str]
    # Group 1 names the experiment a run belongs to; its pre-registration must name it too.
    experiment_pattern: re.Pattern[str]
    explore_pattern: re.Pattern[str]
    osaudit_toml: bool
    # Why osaudit.toml is not usable (no or wrong schema URL), or None.
    audit_problem: str | None


def config_file(top: Path) -> Path:
    """`osaudit.toml`; the legacy `audit.toml` when only that one exists."""
    legacy = top / "audit.toml"
    return legacy if legacy.is_file() and not (top / "osaudit.toml").is_file() else top / "osaudit.toml"


def study(cwd: str) -> Study:
    top = repo_root(cwd)
    cfg = config_file(top)
    toml: dict = {}
    problem = None
    try:
        data = tomllib.loads(cfg.read_text(encoding="utf-8"))
        toml = data.get("study", {})
        if data.get("schema") != AUDIT_SCHEMA:
            problem = f'{cfg.name} must start with schema = "{AUDIT_SCHEMA}"'
    except OSError:
        pass
    except tomllib.TOMLDecodeError as e:
        problem = f"{cfg.name}: {e}"

    def get(key: str, env: str, default: str) -> str:
        return os.environ.get(env) or str(toml.get(key) or default)

    report = os.environ.get("RESEARCH_REPORT_FILES")
    exp = get("experiments", "RESEARCH_EXPERIMENTS_DIR", "experiments")
    explore = get("explore", "RESEARCH_EXPLORE_DIR", "explore")
    return Study(
        prereg=get("prereg", "RESEARCH_PREREG_DIR", "prereg"),
        explore=explore,
        experiments=exp,
        results=get("results", "RESEARCH_RESULTS_DIR", "results"),
        report=report.split(",") if report else list(toml.get("report") or ["REPORT.md", "NOTES.md", "README.md"]),
        run_pattern=re.compile(os.environ.get("RESEARCH_RUN_PATTERN") or rf"(^|[\s/]){re.escape(exp)}/\S+"),
        experiment_pattern=re.compile(
            os.environ.get("RESEARCH_EXPERIMENT_PATTERN") or rf"""(?:^|[\s/])({re.escape(exp)}/[^\s/'";|&)]+)"""
        ),
        explore_pattern=re.compile(os.environ.get("RESEARCH_EXPLORE_PATTERN") or rf"(^|[\s/]){re.escape(explore)}/\S+"),
        osaudit_toml=cfg.is_file(),
        audit_problem=problem,
    )


# Front matter formats (CONVENTIONS.md, Study; schemas/). osaudit holds the same checks.
FRONT = re.compile(r"\A\+\+\+[ \t]*\n(.*?)\n\+\+\+[ \t]*(?:\n|\Z)", re.DOTALL)
SCHEMAS = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/"
PREREG_SCHEMA = SCHEMAS + "prereg-v1.json"
LOG_SCHEMA = SCHEMAS + "exploration-log-v1.json"
TEXT_FIELDS = ("hypothesis", "null", "statistic", "go", "stop", "disaster")
LIST_FIELDS = ("experiments", "data")
CORRECTIONS = ("holm", "bonferroni", "hochberg", "benjamini-hochberg", "none")


def front_matter(text: str) -> tuple[dict | None, str]:
    m = FRONT.match(text)
    if not m:
        return None, "no TOML front matter (+++ ... +++ at the top)"
    try:
        return tomllib.loads(m.group(1)), ""
    except tomllib.TOMLDecodeError as e:
        return None, f"front matter: {e}"


def log_problems(text: str) -> list[str]:
    """What makes text not a valid exploration log; [] when valid."""
    fm, why = front_matter(text)
    if fm is None:
        return [why]
    out = [] if fm.get("schema") == LOG_SCHEMA else [f'schema must be "{LOG_SCHEMA}"']
    if fm.get("mode") != "exploratory":
        out.append('mode must be "exploratory"')
    out += [
        f"{k} must be a list of paths"
        for k in ("holdout", "data_seen")
        if not (isinstance(fm.get(k), list) and all(isinstance(p, str) and p for p in fm[k]))
    ]
    keys = fm.get("seen_keys", [])
    if not isinstance(keys, list) or not all(
        isinstance(e, dict)
        and all(isinstance(e.get(k), str) and e[k] for k in ("path", "key"))
        and isinstance(e.get("values"), list) != isinstance(e.get("file"), str)
        for e in keys
    ):
        out.append("each entry of seen_keys needs path, key, and either values or file")
    return out


def prereg_problems(text: str) -> list[str]:
    """What makes text not a valid pre-registration; [] when valid."""
    fm, why = front_matter(text)
    if fm is None:
        return [why]
    out = [] if fm.get("schema") == PREREG_SCHEMA else [f'schema must be "{PREREG_SCHEMA}"']
    if fm.get("mode") != "confirmatory":
        out.append('mode must be "confirmatory"')
    out += [f"{k} must be a non-empty string" for k in TEXT_FIELDS if not (isinstance(fm.get(k), str) and fm[k].strip())]
    out += [
        f"{k} must be a non-empty list of paths"
        for k in LIST_FIELDS
        if not (isinstance(fm.get(k), list) and fm[k] and all(isinstance(p, str) and p for p in fm[k]))
    ]
    alpha, n = fm.get("alpha"), fm.get("m")
    if not (isinstance(alpha, float) and 0 < alpha < 1):
        out.append("alpha must be a number in (0, 1)")
    if not (isinstance(n, int) and not isinstance(n, bool) and n >= 1):
        out.append("m must be an integer >= 1, the number of tests")
    if fm.get("correction") not in CORRECTIONS:
        out.append(f"correction must be one of {', '.join(CORRECTIONS)}")
    elif fm["correction"] == "none" and isinstance(n, int) and n > 1:
        out.append(f'correction "none" with m = {n} tests')
    amendments = fm.get("amendments", [])
    if not isinstance(amendments, list) or not all(
        isinstance(a, dict) and isinstance(a.get("data_seen"), bool) and all(str(a.get(k, "")).strip() for k in ("date", "what", "why"))
        for a in amendments
    ):
        out.append("each [[amendments]] needs date, data_seen (true/false), what, why")
    return out


def read_event() -> dict:
    try:
        return json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}


def emit(payload: dict) -> None:
    print(json.dumps(payload))


def git(cwd: str, *args: str) -> str:
    """Run git; return stdout, or '' when not a repo / git fails."""
    try:
        out = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return out.stdout if out.returncode == 0 else ""


def changed_paths(cwd: str) -> list[str]:
    """Paths with uncommitted changes (staged, unstaged or untracked)."""
    return [line[3:].strip() for line in git(cwd, "status", "--porcelain").splitlines()]


def repo_root(cwd: str) -> Path:
    """Top of the git work tree, or cwd outside a repo."""
    return Path(git(cwd, "rev-parse", "--show-toplevel").strip() or cwd)


def patch_paths(patch: str) -> list[str]:
    """Files touched by a Codex apply_patch payload (Add/Update/Delete File, Move to)."""
    return re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", patch, re.M)


AMEND_RULES = (
    "Add an 'Amendments' entry (date, whether any of the data was seen yet, what, why) and commit it. "
    "Amended before the data was seen: still confirmatory. After: the whole result is EXPLORATORY, unless "
    "a 'scope' names the decisions and checks it touches: then those decisions, and every decision a named "
    "check gates, are EXPLORATORY, the others confirmatory. "
    "A moved threshold also gets a 'Bar moved' entry: which direction, on what evidence."
)


def committed_preregs(cwd: str, target: str) -> list[str]:
    """Committed pre-registrations (repo-relative) that target, a path or glob relative to cwd, designates,
    in the work tree that holds target (a linked worktree's, when target is in one), not cwd's."""
    path = Path(cwd).resolve() / os.path.expanduser(target)
    path = Path(os.path.normpath(path)) if any(c in target for c in "*?[") else path.resolve()
    near = next((d for d in path.parents if d.is_dir()), Path(cwd))
    top = git(str(near), "rev-parse", "--show-toplevel").strip()
    if not top:
        return []
    cwd = top
    try:
        rel = path.relative_to(Path(top).resolve()).as_posix()
    except ValueError:
        return []
    prereg = study(cwd).prereg
    if not rel.startswith(prereg + "/") and rel != prereg:
        return []
    tracked = git(top, "ls-files", prereg).splitlines()
    return [p for p in tracked if p == rel or fnmatch.fnmatchcase(p, rel) or p.startswith(rel.rstrip("/") + "/")]


# Commands whose path arguments are all written (or removed); cp/install/rsync write only their last.
_WRITERS = {"tee", "mv", "rm", "truncate", "touch", "chmod", "ln", "unlink", "shred"}
_INPLACE = {"sed", "perl", "ruby", "gsed"}
_GIT_WRITERS = {"rm", "mv", "checkout", "restore", "reset"}
_SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "|&"}
_REDIRECTS = {">", ">>", ">|", "&>", "&>>"}


# Programs that execute the script they are given: only these (or a script invoked by its path)
# make a command an experiment run. Reading code (cat, grep, git log) is never a run.
RUNNERS = {"bash", "sh", "zsh", "uv", "uvx", "osaudit", "poetry", "pipenv", "conda", "pixi", "pytest", "make", "just",
           "torchrun", "accelerate", "deepspeed", "sbatch", "srun", "nohup", "time", "timeout", "xargs", "parallel",
           "node", "Rscript", "julia"}


def _tokens(cmd: str) -> list[str]:
    try:
        lexer = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except ValueError:
        return cmd.split()


def _command_words(words: list[str]) -> list[str]:
    """The words of a simple command without its leading assignments and sudo/env/command."""
    while words and (("=" in words[0] and not words[0].startswith("-")) or words[0] in {"sudo", "env", "command"}):
        words = words[1:]
    return words


def segments(cmd: str, cwd: str = ".") -> list[tuple[str, list[str], list[str]]]:
    """The simple commands of a shell command, best effort: (directory it runs in, words without
    redirections, redirection targets). `cd DIR` and `pushd DIR` move the directory of the commands
    after them, so `cd ../wt && python experiments/x.py` runs in ../wt, not in cwd."""
    tokens = _tokens(cmd)
    here = cwd
    out: list[tuple[str, list[str], list[str]]] = []
    words: list[str] = []
    redirects: list[str] = []
    for i, tok in enumerate([*tokens, ";"]):
        if tok in _SEPARATORS:
            w = _command_words(words)
            if w and w[0] in ("cd", "pushd"):
                arg = next((a for a in w[1:] if not a.startswith("-")), "~")
                here = os.path.normpath(os.path.join(here, os.path.expanduser(arg)))
            elif w or redirects:
                out.append((here, w, redirects))
            words, redirects = [], []
        elif tok in _REDIRECTS and i + 1 < len(tokens):
            redirects.append(tokens[i + 1])
        elif not (i > 0 and tokens[i - 1] in _REDIRECTS):
            words.append(tok)
    return out


def _is_run(words: list[str]) -> bool:
    prog = os.path.basename(words[0]) if words else ""
    return bool(words) and bool(re.fullmatch(r"(python|pypy)[\d.]*", prog) or prog in RUNNERS or "/" in words[0])


def executed(cmd: str) -> str:
    """The segments of a shell command that execute a script, joined: those run by an interpreter or
    runner (python, bash, uv run, osaudit run, ...) and those invoking a script by its path."""
    return "\n".join(" ".join(w) for _, w, _ in segments(cmd) if _is_run(w))


def _tree_of(here: str, words: list[str]) -> str:
    """The work tree a run belongs to: that of a script it names by a path into another git work
    tree (python /path/to/worktree/experiments/x.py), else that of the directory it runs in."""
    top = repo_root(here)
    for w in words[1:] if words else []:
        p = Path(here) / os.path.expanduser(w)
        if not w.startswith("-") and "/" in w and p.is_file():
            other = repo_root(str(p.resolve().parent))
            if other.resolve() != top.resolve():
                return str(other)
    return str(top)


@dataclass(frozen=True)
class Run:
    """A command that executes a script. `tree`: the git work tree whose study it belongs to (a
    linked worktree included); `here`: the directory it runs in; `prereg` and `explore`: the file
    given to `osaudit run --prereg` / `--explore`, which declares its mode."""

    tree: str
    here: str
    words: list[str]
    prereg: str | None
    explore: str | None

    @property
    def text(self) -> str:
        return " ".join(self.words)


def _osaudit_flags(words: list[str]) -> dict[str, str]:
    """The --prereg/--explore of a command that is `osaudit run`, however launched (uv run, python -m);
    {} for another command, even one that has these words among a script's arguments."""
    end = words.index("--") if "--" in words else len(words)
    at = next((i for i in range(end - 1) if os.path.basename(words[i]) == "osaudit" and words[i + 1] == "run"), None)
    if at is None or any(re.search(r"\.(py|sh|R|jl|js)$", w) for w in words[:at]):
        return {}
    out = {}
    for i in range(at + 2, end):
        flag, eq, value = words[i].partition("=")
        if flag in ("--prereg", "--explore"):
            out[flag] = value if eq else words[i + 1] if i + 1 < end else ""
    return out


def runs(cmd: str, cwd: str) -> list[Run]:
    """Every run of a shell command, each with the mode it declares."""
    out = []
    for here, w, _ in segments(cmd, cwd):
        if _is_run(w):
            flags = _osaudit_flags(w)
            out.append(Run(_tree_of(here, w), here, w, flags.get("--prereg"), flags.get("--explore")))
    return out


def shell_write_targets(cmd: str, cwd: str = ".") -> list[tuple[str, str]]:
    """(directory, path) for every path a shell command writes, best effort: redirections, tee,
    in-place editors, mv/cp/rm, git rm/mv/checkout; the path is relative to its directory."""
    return [(here, t) for here, w, redirects in segments(cmd, cwd) for t in [*redirects, *_segment_writes(w)]]


def _segment_writes(words: list[str]) -> list[str]:
    words = _command_words(words)
    if not words:
        return []
    prog, args = os.path.basename(words[0]), words[1:]
    paths = [a for a in args if not a.startswith("-")]
    if prog in _WRITERS:
        return paths
    if prog in {"cp", "install", "rsync"}:
        return paths[-1:]
    if prog in _INPLACE and any(a.startswith("-i") or a == "--in-place" or a.startswith("-pi") for a in args):
        return paths
    if prog == "git" and paths and paths[0] in _GIT_WRITERS:
        return paths[1:]
    return []


def added_text(cwd: str, path: str) -> str:
    """Text added to path since HEAD; the whole file if untracked or no HEAD."""
    if git(cwd, "ls-files", path).strip() and git(cwd, "rev-parse", "--verify", "-q", "HEAD").strip():
        diff = git(cwd, "diff", "HEAD", "-U0", "--", path).splitlines()
        return "\n".join(line[1:] for line in diff if line.startswith("+") and not line.startswith("+++"))
    try:
        return (repo_root(cwd) / path).read_text(encoding="utf-8")
    except OSError:
        return ""
