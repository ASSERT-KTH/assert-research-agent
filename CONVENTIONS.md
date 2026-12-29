# Conventions of a research repository

A study is trustworthy when every claim in it can be traced, mechanically, to the evidence that supports it, and when every confirmatory claim can be shown to have been fixed before its data was seen.
This document states what a research repository must contain, and in which format, from the first pre-registration to the paper.
It is the single specification shared by two tools, which enforce it at two moments:

- the **research agent** (this repository: prompt, skills, hooks) enforces it *while the work is done*, by refusing actions;
- [**osaudit**](https://github.com/ASSERT-KTH/osaudit) checks it *afterwards*, from the repository alone, without trusting whoever did the work.

Each rule is normative (MUST) and names the failure it prevents. Rule ids (`study/…`, `numbers/…`) are those printed by `osaudit`; `hook:<name>` is the research-agent hook that enforces it during the work.

## Repository

- The repository root holds `osaudit.toml` (the former name `audit.toml` is read when no `osaudit.toml` exists), which declares where the study, the paper, the results and the ledgers are. Its first line is `schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/audit-v1.json"`; without it neither tool proceeds (osaudit exits 2, `hook:gate_run` refuses runs). *Prevents: an audit that silently checks nothing because it looked in the wrong place.*
- `[study]` in `osaudit.toml` names the study directories; every key is optional and read by both tools (the hooks also accept the environment variables `RESEARCH_PREREG_DIR`, `RESEARCH_EXPLORE_DIR`, `RESEARCH_RESULTS_DIR`, `RESEARCH_REPORT_FILES`, which take precedence). *Prevents: two tools disagreeing on where the pre-registrations are.*

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/audit-v1.json"

[study]
prereg = "prereg"            # pre-registrations, one .md per question
explore = "explore"          # exploration logs, and scripts that are exploratory by default
experiments = "experiments"  # experiments/<name>: confirmatory by default
results = "results"          # results JSON files (when [results] files is not declared)
report = ["REPORT.md", "NOTES.md", "README.md"]   # the written record
```
- The paper is LaTeX sources or a PDF. When both exist, the LaTeX sources are audited. *Prevents: auditing a stale PDF that no longer matches the sources.*
- A Markdown document that states results (a findings file, a report) carries TOML front matter (`+++ ... +++`) with its structured data, starting with `schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/document-v1.json"`, and is declared in `[paper] md`; its numbers are then audited as a paper's. A Markdown file without front matter is not audited. *Prevents: results stated in Markdown, the usual form of a findings file, escaping the audit that a paper gets.*
- Every structured data file names its schema in a mandatory `schema` key: the URL of a versioned JSON Schema in [`schemas/`](schemas/) of this repository (`https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/<name>-v<n>.json`). A missing or unknown URL is a defect (`schema/missing`, `schema/unknown`; refused by `hook:gate_run`). The schemas: [`audit-v1`](schemas/audit-v1.json) (`osaudit.toml`), [`prereg-v1`](schemas/prereg-v1.json) (pre-registration front matter), [`exploration-log-v1`](schemas/exploration-log-v1.json), [`document-v1`](schemas/document-v1.json) (front matter of an audited Markdown document), [`provenance-v1`](schemas/provenance-v1.json) (results provenance, written by `osaudit run`), [`experiment-v2`](schemas/experiment-v2.json) (`experiment.toml`, one per experiment; a file that names [`experiment-v1`](schemas/experiment-v1.json) stays valid as such), [`autoresearch-v1`](schemas/autoresearch-v1.json) (`autoresearch.toml`, the walls of a search loop), [`ledger-v1`](schemas/ledger-v1.json) (`ar/ledger.toml`, every attempt and confirmatory test of a search loop), [`claim-v1`](schemas/claim-v1.json) (`claims/<id>.toml`, a law or a contradiction registered before its test). *Prevents: a data file whose format cannot be found, checked or evolved; whoever finds one is led back to these conventions.*
- Every machine-readable file of the audit (configuration, derivations, ledgers) is TOML. *Prevents: two parsers, two sets of quoting rules, two ways to be wrong.*
- An entry of `osaudit.toml` that matches nothing in the paper is a defect, and is reported. *Prevents: allow-lists and derivations that outlive the text they justified.*

## Study

Every result is **confirmatory** or **exploratory**. This section is the one definition of the two; the prompt, the skills, the hooks and osaudit apply it.

- A result is confirmatory when a pre-registration fixed its analysis before anyone saw its data, and the repository proves it. Any other result is exploratory: the analysis could still change after seeing the data, or nothing shows that it could not. An unlabelled result is therefore exploratory. *Prevents: a result that counts as neither, and is read as the stronger one.*
- Only a confirmatory result confirms. An exploratory one estimates effect sizes and generates hypotheses; its p-values and intervals are not calibrated, and it has no verdict. *Prevents: a forked p-value read as a 5% false-positive rate.*
- The mode belongs to a run, and the run declares it: `osaudit run --prereg FILE` is confirmatory, `osaudit run --explore LOG` exploratory, wherever the script lives. The directory is only the default of a run that declares nothing: confirmatory under `experiments/`, exploratory under `explore/` (`hook:gate_run`). *Prevents: a pilot of an experiment refused, or labelled confirmatory, because of where its script is.*
- One experiment may have both: a pilot, logged, then its pre-registered test. The mode of the experiment is that of its verdict, confirmatory when it has such a test. *Prevents: an experiment's label applied to its pilot's numbers.*
- The mode is not the purpose: an `open-question` can be settled by a pre-registered test, an `explanation` can be explored. *Prevents: a mode inferred from why the work was done.*

### Pre-registration (confirmatory)

- A confirmatory run runs `experiments/<name>` (a script, or a directory of them) under a pre-registration `prereg/<yyyy-mm-dd>-<slug>.md` that names it, committed before the run with no uncommitted change, in the git work tree that runs it: a linked worktree's branch registers for the runs made in that worktree (`hook:gate_run`, `study/not-preregistered`). *Prevents: a bar written after the result, and a registration for one experiment used to license another.*
- A pre-registration is not a plan, and is never named `plan*`. Plans are working scratch, edited during execution and often not committed; predictions kept only in a plan have no verifiable date. *Prevents: "pre-registered" claims that rest on a gitignored file last touched seconds before the results were committed.*
- A pre-registration is Markdown that starts with TOML front matter between `+++` lines. Every field below is mandatory, except `amendments` (`hook:gate_run`, `study/not-preregistered`). *Prevents: a registration no tool can read, so its α, its m and its data are whatever someone later says they were.*

```toml
+++
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/prereg-v1.json"
mode = "confirmatory"
hypothesis = "the treatment raises the pass rate"
null = "the pass rate is unchanged"
experiments = ["experiments/passrate.py"]   # every experiment it licenses (paths or directories)
data = ["data/test"]                        # the data range: every input path, none seen yet
statistic = "one-sided Fisher exact test on pass counts"
alpha = 0.05
m = 3                                       # number of tests this registration makes
correction = "holm"                         # holm|bonferroni|hochberg|benjamini-hochberg|none
go = "Holm-adjusted p < 0.05 and +5 points over the lazy arm"
stop = "adjusted p >= 0.05, or under +5 points"
disaster = "baseline pass rate differs from the recorded baseline by > 2 points"

[[amendments]]                              # zero or more
date = "2026-10-21"
data_seen = false
what = "alpha 0.05 -> 0.01"
why = "three more tests added to the family"
+++
```

- `correction = "none"` only when `m = 1`. *Prevents: a family of tests, each at α.*
- Every input of a confirmatory run is inside `data`, and the command runs one of `experiments` (`study/prereg-mismatch`). *Prevents: a registration on the test set, run on the training set.*
- A committed pre-registration is changed only by appending an `[[amendments]]` entry in the same commit, with the human's approval (`hook:guard_prereg` asks on Claude Code, refuses on Codex; `hook:gate_run` refuses shell writes). An amendment made after any of the data was seen has `data_seen = true`, and the result is then exploratory (`study/amended`), unless the amendment has a `scope`: a registration may name its `decisions` (`decisions = ["H1", "H2"]`) and its checks with the decisions each gates (`[checks] integrity = ["H1", "H2"]`), and a post-data amendment's `scope` names the decisions and checks it touches. Then exactly the decisions in the scope, and every decision gated by a check in it, are exploratory; the others stay confirmatory, and `osaudit run --prereg` records each decision's mode in the provenance (`decisions`). *Prevents: a bar that moves until it passes, and a moved check laundering the decisions it lets through.*
- A result is judged against the pre-registration as committed at the run's commit; later edits do not change an earlier result. *Prevents: rewriting history to fit, and punishing an honest later amendment.*

### Exploration (exploratory)

- An exploratory run needs no pre-registration, but an exploration log, `explore/<yyyy-mm-dd>-<slug>.md`, with valid front matter: the log it names with `--explore`, or, for an undeclared run from `explore/`, any (`hook:gate_run`, `osaudit run --explore`). *Prevents: forks taken and never written down, and a malformed log whose `data_seen` no tool reads.*
- An exploration log starts with TOML front matter, and its body lists every fork as it is made. A fork is a choice of the analysis made after seeing data: what was chosen, over what, because of what was seen. *Prevents: an unknown number of tests behind every exploratory number.*

```toml
+++
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/exploration-log-v1.json"
mode = "exploratory"
holdout = ["data/test"]          # reserved before the first look, for the confirmatory run
data_seen = ["data/train.csv"]   # every path looked at, kept current
+++
```

- **The holdout is not explored.** No exploratory run reads the `holdout` of its own log, by path or as a copy under another name, before a confirmatory run has read it (`osaudit run --explore`, `study/holdout-touched`). *Prevents: reserved data spent by mistake, and noticed only when the confirmation is refused.*
- **Seen data is spent.** No input of a confirmatory run is an input of an exploratory or unlabelled run made no later than it (same sha256, under any name; ordered by the provenance `now`), nor overlaps the `data_seen` of a log committed before it: in the history of the run's commit (git ancestry, which survives a rebase), or else with a committer date no later than it (`study/data-reused`). Exploring a confirmatory result's data afterwards, for instance to check it for a confound, leaves that result confirmatory. The data is then spent: any later registration on it is refused by this same rule. *Prevents: confirming a hypothesis on the data that suggested it, without forbidding the audit of a confirmed result.*
- A row-level holdout is declared on both sides: the exploration log lists the rows it saw, by key (`seen_keys = [{path = "data/problems.parquet", key = "task_id", values = [...]}]`, or `file =` a list of values), and a confirmatory input made from seen data is declared with `osaudit run --derived-from INPUT SOURCE KEY`. Such an input holds no seen key value, and its source's seen rows are recorded (`study/data-reused`). An input that a committed script names together with seen data, without `--derived-from`, is reported (`study/derived-undeclared`). *Prevents: seen rows re-saved under a new name passing as unseen.*
- An exploratory finding becomes confirmatory only through a new pre-registration that fixes its forks as parameters and runs on data nobody has seen. *Prevents: relabelling.*

### Runs and reports

- Every run that produces a results file goes through `osaudit run`, labelled: `--prereg prereg/<file>.md` for a confirmatory run (refused unless the result would pass `osaudit study`), `--explore explore/<file>.md` for an exploratory one. A results file without a mode is unlabelled. *Prevents: a mode claimed after the fact.*
- Every entry of the report says `CONFIRMATORY` or `EXPLORATORY` (`hook:check_report`). A confirmatory entry carries its pre-registration and verdict; an exploratory one its log, fork count and effect sizes, and no verdict. *Prevents: an exploratory p-value reported under a confirmatory verdict.*
- A number of the paper traced to exploratory results (unlabelled ones included, once the study labels any) says "exploratory" in its paragraph (`numbers/exploratory-unlabelled`). *Prevents: a reader taking a forked p-value at face value.*

### Purpose (ideas and experiments)

- An idea and an experiment state why they are done, as one `purpose`: `open-question` (a question without a stated hypothesis when it was asked), `explanation` (why or how an already observed effect arises), `confirmation` (a pre-registered test of a stated hypothesis on unseen data, including a re-run of one's own result), `external-validity` (does a known result hold on other systems, data or settings), `instrument-validity` (is a measuring tool trustworthy) or `replication` (re-running a published paper's claim). *Prevents: a backlog that cannot be balanced or filtered by what each item would teach.*
- An explanation points at the observation it explains (`explains`: report sections or experiment ids); a replication names each paper and claim (`replicates = [{ paper, claim }]`), the paper linked to its related-work entry, which exists only once its full text was read. *Prevents: explaining an effect nobody measured, and "replicating" a paper from its abstract.*
- `purpose` is optional in the schemas, for backward compatibility; a repository makes it mandatory in its own checks.

### Ideas (what to do next)

- A candidate next experiment is an idea: one file `ideas/<id>.toml` ([idea-v1](schemas/idea-v1.json)), never a "Tasks" or "Future work" list in a report. It says what to do and what it would tell (`question`), where it comes from (`origin`) and its `status`: `open`, `started` (by an `experiment`), `done` (`answered_by` a report section) or `dropped` (with a `reason`). *Prevents: follow-ups scattered across reports, that nobody can rank, and ideas silently forgotten or done twice.*
- Priority is position, not a field: `ideas/queue.toml` ([idea-queue-v1](schemas/idea-queue-v1.json)) lists every open idea exactly once, the next one first, and only open ideas. Reprioritising edits one list. *Prevents: rank fields that drift, tie, and need renumbering.*
- An idea is not a plan (how to do it) nor a pre-registration (what it must show): taking it up starts with those. *Prevents: a wish list read as a commitment.*
- Novelty is checked before design, not at write-up: an idea of purpose `open-question`, `explanation` or `external-validity` states the `claim` it would make in one sentence, and is launched only once its `precheck` survives. The precheck records a live search (`engines`, `queries`), the closest open-access papers read in full, each with the full-text `url` read and verbatim `quotes` from it, and a verdict of one or two labels of the novelty scale, with its `known` and `ours` parts. A claim that does not survive (`known`, `known, new setting`, `new method, known result`) is dropped or rewritten as its delta, never launched. A verifier fetches each `url`, finds each quote, and records the texts' sha256 and the precheck's digest in `verified`. *Prevents: compute spent on a result a paper already reported, and "read in full" that nobody read.*

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/idea-v1.json"
id = "readout-probe"
title = "Probe values at the readout position instead of the use site"
question = "Probe at the readout position instead of the use site. Predict the curve from the patching plot, then measure it."
purpose = "explanation"
explains = ["findings-execution-state.md#where-the-value-is-computed", "exp09"]
status = "open"
added = "2026-12-05"
origin = ["findings-execution-state.md", "exp09"]
claim = "In short integer programs, a linear probe at the readout position decodes the value at an earlier layer than at the use site."

[precheck]
date = "2026-12-06"
by = "reader agent"
engines = ["semantic-scholar", "web"]
queries = ["probe readout position program execution value layer"]
verdict = ["known effect, new control"]
known = "Probes decode variable values from code models' hidden states (section 4)."
ours = "The readout position as a control: where the value is first decodable, not whether."

[[precheck.papers]]
ref = "arXiv:0000.00000"
url = "https://arxiv.org/html/0000.00000"
read_on = "2026-12-06"
location = "Section 4"
quotes = ["The values of program variables can be linearly decoded from the hidden states."]
```

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/idea-queue-v1.json"
order = ["readout-probe"]   # the next idea first
```

### Experiments

- Every experiment, confirmatory or exploratory, has a directory with an `experiment.toml` ([`experiment-v2`](schemas/experiment-v2.json)), the single source of its metadata: question, mode, status, dates, pre-registrations, models, scripts, and runs. Its README and any summary table listing experiments are generated from it, never edited by hand. *Prevents: an experiment that only re-ran other scripts with new flags, and so has no visible code or command.*
- An exploratory experiment names its `exploration_log` once it is started, or says why it has none (`no_log`); a confirmatory one also lists the logs of its pilots. *Prevents: exploratory experiments with no trace of their forks, and logs invented after the fact.*
- A run records the code it ran, the exact command (or `command not recorded`), the launch script, the results it wrote, and its instrument check with the check's outcome on the committed results. Every results entry belongs to exactly one run. *Prevents: results whose producing command is known only to a shell history on a remote machine.*
- What an experiment found is its `evidence`: one entry per claim, each with a strength **per model** (`strong`: present, and the checks and controls pass on that model; `moderate`: present, but a check or control fails on that model, or only in part of the conditions; `weak`: a trace only; `none`: tested and absent; a model not named was not tested for the claim), the numbers and cut that set each level (`basis`), and its findings section. Evidence is not a verdict: an exploratory experiment has evidence and no `verdict`; a confirmatory one also has a `verdict` once it is done, the outcome of each decision rule of its pre-registration (GO, STOP, DISASTER). *Prevents: an effect seen on one model reported as a property of all, and an exploratory strength read as a confirmatory decision.*
- A check passes iff `bash -e -c CHECK` exits 0, so a failure inside a loop fails the check, and `check_passes` is re-verified by running it. *Prevents: a loop of checks whose exit status is its last iteration's, recorded as passing.*
- Launch scripts are committed in the experiment directory before they run on a remote host. *Prevents: the provenance of a result living only on the machine that computed it.*

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/experiment-v2.json"
id = "exp06"
title = "Repairing the method readout"
question = "Does a value context (`_o = x.`) repair the method readout?"
purpose = "instrument-validity"
mode = "exploratory"
status = "done"
started = 2026-10-08
exploration_log = ["../../explore/2026-10-08-method-readout.md"]
table = "interventions"

models = ["Qwen/Qwen2.5-Coder-7B-Instruct", "poolside/Laguna-XS-2.1"]

[[evidence]]
claim = "one dominant head carries the type for method completion"
basis = "the top head alone restores: 7B 0.20, Laguna 0.05; threshold: >= 0.15 alone"
findings = "../../findings-type-circuit.md#takeaways"
strength = { "Qwen/Qwen2.5-Coder-7B-Instruct" = "strong", "poolside/Laguna-XS-2.1" = "none" }

[[runs]]
name = "method_assign"
host = "gpu1"
models = ["Qwen/Qwen2.5-Coder-7B-Instruct", "poolside/Laguna-XS-2.1"]
code = ["../exp02_type_binding/patch.py"]
command = "python patch.py RUN30/programs.jsonl RUN30 out --readout method_assign"
launch_scripts = ["run.sh"]
results = ["../../results/exp06_method_assign_30b/"]
check = "python check.py results/exp06_method_assign_30b"
check_passes = true
```

### Autoresearch (a search loop)

A search loop (an agent proposes a change, a run measures it, the change is kept if it is better) is an exploration with many forks. [autoresearch](https://github.com/ASSERT-KTH/autoresearch) (`ar`) runs one under these rules, as refusals in code.

- The objective and the walls are `autoresearch.toml` ([autoresearch-v1](schemas/autoresearch-v1.json)): the metric and its direction, the only files an attempt may change (`surface.mutable`), the files frozen since the baseline, the run command, the budget, the data searched on (`data.explore`) and the data held out (`data.confirm`). *Prevents: a loop whose rules live in a prompt the agent may ignore.*
- Every attempt, kept or not, is an `[[attempts]]` table of `ar/ledger.toml` ([ledger-v1](schemas/ledger-v1.json)), with its decision (`keep`, `discard`, `rejected`, `crash`, `timeout`) and reason; its commit stays reachable under `refs/ar/attempts/<n>`. The first is the baseline, whose noise over several seeds sets the keep threshold. *Prevents: an unknown number of forks behind the best result, and a "gain" that is seed noise.*
- Every attempt runs through `osaudit run --explore` on `data.explore`, which the exploration log lists in `data_seen`, with `data.confirm` as its `holdout`. The search's best commit is a claim only through a pre-registration run once on `data.confirm` (`study/data-reused` refuses it if the search read that data). *Prevents: a validation-set maximum reported as a result.*
- A search runs in rounds, each ending in its own pre-registered confirmation on its own held-out data (`data.confirm` with `{round}`, written by `data.holdout_command` when the round starts and listed in the log's `holdout`); a round's confirmation compares committed snapshots of its two arms, so later rounds leave it fresh. *Prevents: a second claim confirmed on spent data, and a past claim made stale by the search that went on.*
- A study that tests without end controls its false discovery rate online: each confirmatory test takes its level from LORD++ over the study's earlier tests (`[[tests]]` in `ar/ledger.toml`), and its pre-registration records the rule (`online_fdr`). *Prevents: false discoveries that accumulate with the number of rounds, unseen because each test looked fine alone.*
- A claim that the data could refute is a file `claims/<id>.toml` ([claim-v1](schemas/claim-v1.json)), committed before its test. A law registers its form, alternatives and held-out points, and a law whose prediction intervals are too wide to be refuted is not registered. A contradiction of a paper quotes it verbatim from its full text, and is `contradicts` only with a positive control that reproduces the paper, power at the paper's effect, and an equivalence test or the opposite sign. *Prevents: laws fitted on all points and called confirmed, and underpowered nulls reported as contradictions.*
- A prediction claim (a committed predictor against committed baselines) is judged on items drawn after its registration, and must beat every baseline. A claim rerun with other parameters (another model) that changes verdict is registered as a new claim, never edited. A search round that ends GO is a phenomenon: its explanations are child ideas, each vetted for novelty before it is tried or exported. *Prevents: predictors tuned on their test items, a claim silently rewritten when it stops holding, and a confirmed effect reported with an explanation nobody tested.*

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/autoresearch-v1.json"

[objective]
metric = "score"
direction = "max"
min_delta = 0.001

[surface]
mutable = ["train.py"]
frozen = ["prepare.py", "experiments/eval.py", "data/*"]

[run]
command = ["python", "experiments/eval.py", "--seed", "{seed}", "{data}"]

[budget]
run_seconds = 120
iterations = 20

[data]
explore = "data/val.jsonl"
confirm = "data/test.jsonl"

[agent]
backend = "claude-code"
```

```toml
schema = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/ledger-v1.json"

[[attempts]]
n = 0
decision = "baseline"
base = "0a08bddcc172ea4f0a290467a9486d5b1617bd07"
commit = "0a08bddcc172ea4f0a290467a9486d5b1617bd07"
results = "ar/attempts/0.json"
metric = -0.1937
noise_sd = 0.0052
threshold = 0.0105
reason = "noise floor over 5 seeds"
at = "2026-12-16T20:10:07+00:00"

[[attempts]]
n = 1
decision = "rejected"
base = "ddc980d3b2f1c0e4a5b6c7d8e9f0a1b2c3d4e5f6"
commit = "cacf55e5377e3c481ea7b726ae8fd3b065441971"
backend = "claude-code"
best = -0.1937
threshold = 0.0105
reason = "experiments/eval.py: not in surface.mutable (status M)"
at = "2026-12-16T20:12:31+00:00"
```

## Numbers

- Every number printed in the paper is a results value, a declared derivation of results values, or an allow-list entry with a reason (`numbers/untraced`). *Prevents: an untraced number, such as a breakdown found in no results file, and different when recomputed.*
- Results are JSON files produced by a committed instrument; a value is named `<file stem>.<key>.<key>…`. *Prevents: numbers copied by hand from a terminal.*
- A printed number with d decimals matches a value v when it equals v, or 100·v for a percent, within half a unit of its last digit. A minus sign right before it is its sign (`-0.19` is −0.19), unless glued to a word, a number or another dash (`10-20`). *Prevents: false alarms on correct rounding (0.6745 printed 67.5%, or 67.4% when rounding half to even).*
- Results files hold the cited quantities, not raw outputs; a number that matches a results value only as most numbers printed like it would (more than 50 of its 100 nearest neighbours with the same decimals) names its value in `[[numbers.derive]]` (`expr = "raw.scores[420]"`) (`numbers/chance-match`). *Prevents: a number "traced" to whichever of 87 767 per-layer values happens to round to it.*
- A number that is a sum, difference, product or share of results values is declared in `[[numbers.derive]]` with its expression (`value = "296"`, `expr = "survey.responses - survey.complete"`). *Prevents: derived numbers that no one can recompute, and a matcher that guesses derivations.*
- A declared derivation that evaluates to another value than the printed one is a defect (`numbers/derive-mismatch`). *Prevents: a number that drifted after the results were regenerated.*
- An expression that names a value absent from the results is a defect (`numbers/derive-unknown`). *Prevents: derivations over results that were renamed or removed.*
- A number that is not produced by the study (a year, a count published by a cited source, a parameter of the method) is allow-listed with `reason`, and with `cite` when it comes from a source (`[[numbers.allow]]`). *Prevents: an unexplained exemption.*
- A number taken from a cited source agrees with that source, verbatim. "Equals" is said only of equal numbers. *Prevents: a count claimed to equal a published count that differs from it in the fourth digit.*
- A number inside a verbatim quote is audited as part of the quote, not as a number. *Prevents: reporting a source's numbers as the study's.*
- Counts of parts add up to the whole that the text states, and each part is named ("8 runs: 6 pass, of which 1 with all tests skipped, 2 cannot start"). *Prevents: arithmetic that does not close.*
- The same quantity has the same value in every section; a different population is named and its difference explained ("1,204 of the 1,500 responses are complete, the 296 others are partial"). *Prevents: counts that silently differ across sections.*

## Results

- Every results file is a JSON object with a `provenance` block: `command` (argv), `cwd`, `inputs` (each `path` with its `sha256`), `commit` (git commit of the instruments), `now` (time anchor, ISO 8601 with time zone), and, for a labelled run, `mode` (`confirmatory` or `exploratory`) with `study` (the path of its pre-registration or exploration log). `osaudit run` writes it (`results/no-provenance`). *Prevents: results that cannot be tied to the command, the data and the registration they claim.*

```json
"provenance": {
  "schema": "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/provenance-v1.json",
  "command": ["python", "experiments/passrate.py", "data/test"],
  "cwd": ".",
  "inputs": [{"path": "data/test", "sha256": "9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c9f2c"}],
  "commit": "3b1e7a0c3b1e7a0c3b1e7a0c3b1e7a0c3b1e7a0c",
  "now": "2026-10-21T10:00:00+00:00",
  "mode": "confirmatory",
  "study": "prereg/2026-10-21-passrate.md",
  "osaudit": "0.4.0"
}
```
- Results are produced from committed instruments: the instruments (`[results] instruments` in `osaudit.toml`) are unchanged since the recorded commit (`results/stale`). A results file that depends on only some of them declares them in `[[results.depends]]` (`file`, `instruments`). A results file whose instruments changed in a way that cannot affect it is verified with `osaudit run --verify -o FILE`: the recorded command, rerun at HEAD on the recorded inputs and time anchor, prints the same results, and HEAD is appended to the provenance's `verified`, from which staleness is then measured. *Prevents: results of a version of the code that no longer exists, without rerunning every instrument for every change.*
- An input is inside the repository, so that anyone with a clone resolves it. An input that cannot be (a scratch directory, a dataset too large to commit) is declared with `osaudit run --external PATH SOURCE`, and its provenance entry records its `source`, a URL or a description of where to get it (refused by `osaudit run` otherwise). *Prevents: a provenance naming `/tmp/...`, which resolves for nobody else.*
- A run that reads no data (its stimuli live in the code of the experiment) says why with `osaudit run --no-input REASON`, recorded as `no_input` with empty `inputs`. *Prevents: an artificial input, or an amendment of the pre-registration, only to satisfy the tool.*
- A result computed where the local command cannot see (a remote GPU host) records what ran there: the instrument prints a top-level `environment` object with its results (`python`, `packages` as name: version, `models` as repository: revision, anything else), and `osaudit run` moves it into the provenance. A run whose python, package version or model revision differs from the first run of the same study and instruments is reported (`results/env-drift`). *Prevents: a silently updated remote venv, or a moved model snapshot, changing a result with no trace.*
- An input is a frozen snapshot: a directory input hashes as the manifest of its files, so a live directory (a log store that grows every day) never matches its record (`results/input-changed`, `results/input-missing`, with `--inputs`). *Prevents: results that no one can recompute, even with the same code.*
- Re-running the recorded command at the recorded time anchor prints the same results (`results/not-reproduced`, with `--rerun`). *Prevents: results that no instrument can produce any more, and numbers edited by hand.*
- An instrument never reads the clock or a file time: a time-dependent value (an age, a duration until now) is computed against the anchor in `$OSAUDIT_NOW`, recorded as `provenance.now` (`results/wall-clock`). A justified exception carries `osaudit: allow results/wall-clock -- <reason>` in a comment on the same line. *Prevents: values that shift between runs, such as ages computed against `now()` at analysis time, or against the modification time of a file.*
- A results file made by a person (a manual check of an automated classifier) is declared in `[[results.manual]]` with `file`, `by`, `date`, `reason`, and is exempt from provenance. *Prevents: a human judgment passed off as an instrument output, or rejected for not being one.*
- An exemption or a dependency entry that applies to nothing, inline or in `osaudit.toml`, is a defect (`results/unused`). *Prevents: exemptions that outlive the code they justified.*
- Every instrument is tested on a known-positive, a known-negative and a boundary case (`validate-instrument.md` of the `research-method` skill; not yet checked by a tool). *Prevents: trusting the numbers of an unvalidated instrument.*

## Quotes

- Every verbatim quote with a citation in the same sentence has an entry in the quote ledger, the `[[quotes]]` entries of `osaudit.toml` (`quotes/no-entry`). *Prevents: a quote no one checked.*
- A ledger entry records the citation `key`, the full sentence `text` verbatim, the `version` read (`publisher`, `author-pdf`, `preprint`, `reprint`, `abstract`, `secondary`), its `url`, the `page`, the `date` read and the `status` (`verified` or `unverified`), optionally the `claim` it supports. *Prevents: losing which text was actually read.*
- The quote of the paper is verbatim in the entry's text; `[...]` marks a cut (`quotes/mismatch`). *Prevents: a quote reworded, or attributed to a text that does not contain it.*
- The page cited is the page recorded (`quotes/page`), and an entry read in a paged version records its page (`quotes/no-page`). *Prevents: a page no one read.*
- Only a `verified` entry is quoted (`quotes/unverified`); an entry that matches no quote is removed (`quotes/unused`). *Prevents: quoting before checking, and a ledger that drifts from the paper.*
- A quote is `verified` only when its wording was matched against the version read; a summary by a search engine or a model is never a version read. *Prevents: a sentence that summaries attribute to an author, but that is not in the text.*
- The version read is the version cited; when they differ, the numbers and pages are those of the version cited, or the citation changes. *Prevents: citing a published version with the numbers of its preprint, which differ.*
- A quote from an abstract has no page and the ledger says `abstract`; a page read from a reprint is not the page of the original. *Prevents: invented page numbers.*
- A shortened quote keeps the scope of the full sentence; the ledger holds the full sentence. *Prevents: a truncated quote that widens the author's claim, such as a quote that drops "some of".*

## References

- A source is cited for a position it holds, not for one it refutes or does not address; the ledger entry records the claim the citation supports. *Prevents: citing a paper for the position it refutes, or a study of one measure for another measure.*
- Every BibTeX entry describes a paper that exists, with its authors, year and DOI: [check-hallucinations](https://github.com/ASSERT-KTH/check-hallucinations) is silent on the `.bib` (a separate tool, not an `osaudit` check). *Prevents: references with an invented title, or a real title with invented authors, year or DOI.*
- Every cross-reference resolves, and the text names what it points to. *Prevents: text pointing to an example removed in an earlier revision.*

## Reviews

- Every finding of an automated reviewer is a claim, verified by a tool before it is acted on. *Prevents: changing the author's prose for a style defect that the reviewer reported and the prose checker does not confirm.*
- A verified finding is reported with the tool output that confirms it; an unconfirmed finding is reported as unconfirmed, never acted on. *Prevents: reviewer hallucinations entering the paper as corrections.*
