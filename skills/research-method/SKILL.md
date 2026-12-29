---
name: research-method
description: How to get a number that someone will believe - explore data honestly, pre-register the decision before a run, validate the measuring script, add a control arm, report the result, negative ones included. Use before writing or running any experiment, benchmark, ablation, A/B test or evaluation, when asked "does X help?" or "what's in the data?", when a measurement script is new, changed or gives a surprising number, and before stating a rate, a speedup or a success count.
metadata:
  requires: osaudit>=0.9.0
---

# Research method

A number is worth what could have proved it wrong. Two modes, and every result says which one it is:

- **EXPLORATORY**: the analysis could still change after seeing the data. It gives effect sizes and hypotheses, never a verdict.
- **CONFIRMATORY**: hypothesis, data and decision rule were committed before the run, on data nobody has looked at. Only this
  gives GO, STOP or DISASTER.

Open the file of the step you are at, and follow it. Paths are relative to this skill's directory.

1. **Looking at data, no hypothesis fixed yet**: `references/explore.md`. Set data aside first, log each choice.
2. **A script measures something**: `references/validate-instrument.md`, before believing any number it prints.
3. **Comparing**: `references/add-control.md`. Baseline and laziest alternative, in the same run, interleaved.
4. **A run will decide something**: `references/preregister.md`. Write the GO / STOP / DISASTER table and commit it, then run.
5. **A run gave a number**: `references/report-result.md`, before telling anyone. Negative results are reported as loudly.

Steps 2 and 3 are fields of the pre-registration of step 4: do them before it is committed.

## Runs go through osaudit

`osaudit run` writes the results file with its provenance, and refuses a run that breaks the rules above:

```sh
osaudit run --explore explore/<file>.md --input <data> -o results/<name>.json -- <command>
osaudit run --prereg prereg/<file>.md --input <data> -o results/<name>.json -- <command>   # --dry-run checks only
osaudit results; osaudit study                                                             # audit; silent when clean
```

File formats and the full rules: [CONVENTIONS.md](https://github.com/ASSERT-KTH/assert-research-agent/blob/main/CONVENTIONS.md).
The hooks that some steps mention (run gate, guard, report check) act only where the `research-agent` plugin is installed.
Without them, the same rules hold and nothing stops you: check yourself.
