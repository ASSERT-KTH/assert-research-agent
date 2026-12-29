"""CONVENTIONS.md stays executable: its examples pass the validators that enforce it.

The pre-registration example must satisfy both the hooks (during the work) and osaudit (after);
a spec example that a tool rejects, or two tools that disagree, is a defect.
"""

from __future__ import annotations

import importlib
import os
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

from _common import log_problems, prereg_problems  # noqa: E402

CONVENTIONS = (ROOT / "CONVENTIONS.md").read_text(encoding="utf-8")
FRONT_MATTERS = re.findall(r"```toml\n(\+\+\+\n.*?\n\+\+\+)\n```", CONVENTIONS, re.DOTALL)


def osaudit_study():  # type: ignore[no-untyped-def]
    """osaudit's validator: mandatory in CI (it installs osaudit), skipped locally without it."""
    if os.environ.get("CI"):
        return importlib.import_module("osaudit._study")
    return pytest.importorskip("osaudit._study")


def example(mode: str) -> str:
    hits = [fm for fm in FRONT_MATTERS if f'mode = "{mode}"' in fm]
    assert len(hits) == 1, f"CONVENTIONS.md must hold exactly one {mode} front-matter example"
    return hits[0] + "\n"


def test_prereg_example_passes_hooks() -> None:
    assert prereg_problems(example("confirmatory")) == []


def test_prereg_example_passes_osaudit() -> None:
    study = osaudit_study()
    fm, why = study.front_matter(example("confirmatory"))
    assert fm is not None, why
    assert study.prereg_problems(fm) == []


def test_validators_agree_on_broken_examples() -> None:
    study = osaudit_study()
    good = example("confirmatory")
    for broken in (good.replace("alpha = 0.05", "alpha = 2"), good.replace("m = 3", "m = 0"),
                   good.replace('correction = "holm"', 'correction = "none"'),
                   good.replace("data_seen = false\n", "")):
        fm, _ = study.front_matter(broken)
        assert bool(prereg_problems(broken)) and bool(study.prereg_problems(fm)), broken


REFERENCES = ROOT / "skills" / "research-method" / "references"


def skill_template(name: str) -> str:
    block = re.search(r"```markdown\n(\+\+\+\n.*?)```", (REFERENCES / f"{name}.md").read_text(), re.DOTALL)
    assert block, f"{name}.md of the skill must hold a template with front matter"
    return block.group(1)


def log_examples() -> dict[str, str]:
    return {"CONVENTIONS.md": example("exploratory"), "explore.md": skill_template("explore")}


@pytest.mark.parametrize("where", ["CONVENTIONS.md", "explore.md"])
def test_exploration_log_examples_pass_every_validator(where: str) -> None:
    text = log_examples()[where]
    assert log_problems(text) == []
    study = osaudit_study()
    fm, why = study.front_matter(text)
    assert fm is not None, why
    assert study.log_problems(fm) == []
    jsonschema().validate(fm, schema("exploration-log-v1"))


def test_log_validators_agree_on_broken_logs() -> None:
    study, good = osaudit_study(), example("exploratory")
    head = 'mode = "exploratory"\n'
    for broken in (good.replace("exploration-log-v1", "exploration-log-v0"), good.replace(head, ""),
                   good.replace("holdout =", "held ="), good.replace('["data/train.csv"]', '"data/train.csv"'),
                   good.replace('["data/test"]', "[1]"), good.replace(head, head + 'seen_keys = [{path = "p"}]\n'),
                   good.replace(head, head + 'seen_keys = [{path = "p", key = "k", values = [], file = "f"}]\n')):
        fm, _ = study.front_matter(broken)
        assert broken != good and bool(log_problems(broken)) and bool(study.log_problems(fm)), broken
        with pytest.raises(jsonschema().ValidationError):
            jsonschema().validate(fm, schema("exploration-log-v1"))


def test_prereg_template_has_every_key() -> None:
    """Its values are placeholders; its keys are those of the specification."""
    keys = set(re.findall(r"^(\w+) = ", skill_template("preregister").split("+++")[1], re.M))
    assert set(schema("prereg-v1")["required"]) <= keys


DOCS = [ROOT / "CONVENTIONS.md", ROOT / "README.md", ROOT / "system-prompt.md", *sorted(ROOT.glob("skills/**/*.md")),
        *sorted(ROOT.glob("hooks/*.py")), *sorted(ROOT.glob("schemas/*.json"))]


def test_one_name_and_one_definition_of_exploratory() -> None:
    texts = {p: re.sub(r"\s+", " ", p.read_text(encoding="utf-8")) for p in DOCS}
    assert [p.name for p, t in texts.items() if re.search("fork log", t, re.I)] == []  # the exploration log
    assert [p.name for p, t in texts.items() if "no hypothesis yet; exploratory" in t or "no hypothesis yet, exploratory" in t] == []
    # An amendment after data is never described without its scope.
    for p, t in texts.items():
        if p.suffix == ".md" and re.search(r"data_seen = true|amend\w+ (made )?after", t, re.I):
            assert "scope" in t, p


def test_study_table_example_matches_hook_defaults(tmp_path: Path) -> None:
    from _common import study

    block = re.search(r"```toml\n(schema = [^\n]*\n\n\[study\]\n.*?)```", CONVENTIONS, re.DOTALL)
    assert block, "CONVENTIONS.md must show the [study] table"
    (tmp_path / "osaudit.toml").write_text(block.group(1))
    s = study(str(tmp_path))
    assert (s.prereg, s.explore, s.experiments, s.results) == ("prereg", "explore", "experiments", "results")
    assert s.report == ["REPORT.md", "NOTES.md", "README.md"]
    assert s.audit_problem is None
    jsonschema().validate(tomllib.loads(block.group(1)), schema("audit-v1"))


SCHEMA_DIR = ROOT / "schemas"
BASE = "https://github.com/ASSERT-KTH/assert-research-agent/blob/main/schemas/"


def jsonschema():  # type: ignore[no-untyped-def]
    """The JSON Schema validator: mandatory in CI, skipped locally without it."""
    if os.environ.get("CI"):
        return importlib.import_module("jsonschema")
    return pytest.importorskip("jsonschema")


def schema(name: str) -> dict:
    import json

    return json.loads((SCHEMA_DIR / f"{name}.json").read_text())


@pytest.mark.parametrize("path", sorted(SCHEMA_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_schema_points_to_itself(path: Path) -> None:
    import json

    s = json.loads(path.read_text())
    url = BASE + path.name
    assert s["$id"] == url and s["properties"]["schema"]["const"] == url and "schema" in s["required"]
    jsonschema().Draft202012Validator.check_schema(s)


@pytest.mark.parametrize("mode, name", [("confirmatory", "prereg-v1"), ("exploratory", "exploration-log-v1")])
def test_front_matter_examples_validate(mode: str, name: str) -> None:
    fm = tomllib.loads(example(mode).strip().strip("+").strip())
    jsonschema().validate(fm, schema(name))
    del fm["schema"]
    with pytest.raises(jsonschema().ValidationError):  # mandatory
        jsonschema().validate(fm, schema(name))


def test_provenance_example_validates() -> None:
    import json

    block = re.search(r'```json\n("provenance": \{.*?\n\})\n```', CONVENTIONS, re.DOTALL)
    assert block, "CONVENTIONS.md must show the provenance block"
    jsonschema().validate(json.loads("{" + block.group(1) + "}")["provenance"], schema("provenance-v1"))


def test_prereg_schema_and_hook_agree_on_m_without_correction() -> None:
    fm = tomllib.loads(example("confirmatory").strip().strip("+").strip())
    fm["correction"] = "none"
    with pytest.raises(jsonschema().ValidationError):
        jsonschema().validate(fm, schema("prereg-v1"))


def test_idea_examples_validate() -> None:
    blocks = re.findall(r'```toml\n(schema = "[^"]*/schemas/(idea(?:-queue)?-v1)\.json"\n.*?)```', CONVENTIONS, re.DOTALL)
    found = {name: tomllib.loads(text) for text, name in blocks}
    assert set(found) == {"idea-v1", "idea-queue-v1"}, "CONVENTIONS.md must show an idea and a queue example"
    idea, queue = found["idea-v1"], found["idea-queue-v1"]
    jsonschema().validate(idea, schema("idea-v1"))
    jsonschema().validate(queue, schema("idea-queue-v1"))
    assert idea["id"] in queue["order"]
    broken = [
        {**idea, "status": "done"},  # done needs answered_by
        {**idea, "status": "started"},  # started needs its experiment
        {**idea, "status": "dropped"},  # dropped needs a reason
        {**idea, "rank": 1},  # priority is the queue's order, not a field
        {k: v for k, v in idea.items() if k != "origin"},
        {k: v for k, v in idea.items() if k != "explains"},  # an explanation points at its observation
        {**idea, "purpose": "replication"},  # a replication names its paper and claim
        {**idea, "purpose": "replication", "replicates": [{"paper": "related-work.md#x"}]},  # ... and the claim
        {k: v for k, v in idea.items() if k != "claim"},  # a precheck checks a claim
        {**idea, "precheck": {**idea["precheck"], "papers": [{**idea["precheck"]["papers"][0], "quotes": []}]}},  # read means quoted
        {**idea, "precheck": {**idea["precheck"], "papers": [{k: v for k, v in idea["precheck"]["papers"][0].items() if k != "url"}]}},  # the text read
        {**idea, "precheck": {**idea["precheck"], "verdict": ["partly known"]}},  # not a label of the scale
    ]
    for b in broken:
        with pytest.raises(jsonschema().ValidationError):
            jsonschema().validate(b, schema("idea-v1"))
    with pytest.raises(jsonschema().ValidationError):  # an id is queued once
        jsonschema().validate({**queue, "order": [idea["id"], idea["id"]]}, schema("idea-queue-v1"))


def test_experiment_example_validates() -> None:
    import copy

    block = re.search(r'```toml\n(schema = "[^"]*experiment-v2.json"\n.*?)```', CONVENTIONS, re.DOTALL)
    assert block, "CONVENTIONS.md must show an experiment.toml example"
    data = tomllib.loads(block.group(1))
    data["started"] = data["started"].isoformat()  # TOML dates are validated as ISO strings
    jsonschema().validate(data, schema("experiment-v2"))
    no_schema = {k: v for k, v in data.items() if k != "schema"}
    unregistered = {**data, "mode": "confirmatory"}  # confirmatory needs prereg and verdict
    exploratory_verdict = {**data, "verdict": [{"name": "H1", "decision": "GO"}]}  # evidence is not a verdict
    bad_level = copy.deepcopy(data)
    bad_level["evidence"][0]["strength"] = {"m": "Strong"}  # levels are lowercase, from the fixed scale
    no_outcome = copy.deepcopy(data)
    del no_outcome["runs"][0]["check_passes"]  # a check without its outcome
    registered = {**data, "mode": "confirmatory", "prereg": ["prereg/2026-01-01-x.md"]}
    jsonschema().validate({**registered, "status": "running"}, schema("experiment-v2"))  # no verdict yet
    undecided = {**registered, "status": "done"}  # a finished confirmatory experiment records its verdict
    legacy = {k: v for k, v in data.items() if k != "purpose"}
    jsonschema().validate(legacy, schema("experiment-v2"))  # optional: files written before the field stay valid
    unexplained = {**data, "purpose": "explanation"}  # an explanation points at its observation
    replicated = {**data, "purpose": "replication", "replicates": [{"paper": "related-work.md#x", "claim": "Table 1"}]}
    jsonschema().validate(replicated, schema("experiment-v2"))
    unnamed = {**data, "purpose": "replication"}  # a replication names its paper and claim
    unlogged = {k: v for k, v in data.items() if k != "exploration_log"}
    jsonschema().validate({**unlogged, "no_log": "run before the conventions"}, schema("experiment-v2"))
    jsonschema().validate({**unlogged, "status": "planned"}, schema("experiment-v2"))  # nothing explored yet
    v1 = {**unlogged, "schema": BASE + "experiment-v1.json"}
    jsonschema().validate(v1, schema("experiment-v1"))  # files written before v2 stay valid
    piloted = {**registered, "status": "running", "exploration_log": data["exploration_log"]}
    jsonschema().validate(piloted, schema("experiment-v2"))  # a pilot, then its test: one experiment
    with pytest.raises(jsonschema().ValidationError):
        jsonschema().validate(v1, schema("experiment-v2"))
    for broken in (unlogged, {**unlogged, "exploration_log": []}, {**unlogged, "no_log": ""}, {**data, "no_log": "x"},
                   no_schema, unregistered, no_outcome, exploratory_verdict, bad_level, undecided, unexplained, unnamed):
        with pytest.raises(jsonschema().ValidationError):
            jsonschema().validate(broken, schema("experiment-v2"))


def test_autoresearch_examples_validate() -> None:
    blocks = re.findall(r'```toml\n(schema = "[^"]*/schemas/(autoresearch-v1|ledger-v1)\.json"\n.*?)```',
                        CONVENTIONS, re.DOTALL)
    found = {name: tomllib.loads(text) for text, name in blocks}
    assert set(found) == {"autoresearch-v1", "ledger-v1"}, "CONVENTIONS.md must show both examples"
    config, ledger = found["autoresearch-v1"], found["ledger-v1"]
    jsonschema().validate(config, schema("autoresearch-v1"))
    jsonschema().validate(ledger, schema("ledger-v1"))
    assert ledger["attempts"][0]["decision"] == "baseline"
    broken_config = [
        {k: v for k, v in config.items() if k != "data"},  # no held-out data
        {**config, "objective": {**config["objective"], "direction": "up"}},
        {**config, "prompt": "be careful"},  # rules are fields, never prose
    ]
    for b in broken_config:
        with pytest.raises(jsonschema().ValidationError):
            jsonschema().validate(b, schema("autoresearch-v1"))
    broken_attempt = {**ledger["attempts"][1], "decision": "maybe"}
    with pytest.raises(jsonschema().ValidationError):
        jsonschema().validate({**ledger, "attempts": [broken_attempt]}, schema("ledger-v1"))


def test_skill_lists_exactly_its_reference_files() -> None:
    skill = (REFERENCES.parent / "SKILL.md").read_text()
    assert set(re.findall(r"references/([\w-]+\.md)", skill)) == {p.name for p in REFERENCES.iterdir()}


def test_skill_files_work_outside_this_repository() -> None:
    """The skill is also installed alone: no relative link may leave its folder, no text may name a skill that is gone."""
    for p in REFERENCES.parent.rglob("*.md"):
        text = p.read_text()
        assert "](../" not in text, p
        assert not re.search(r"`(explore|preregister|validate-instrument|add-control|report-result)` skill", text), p


def test_skill_requires_the_osaudit_that_ci_tests() -> None:
    required = re.search(r"^  requires: osaudit(>=\S+)$", (REFERENCES.parent / "SKILL.md").read_text(), re.M)
    assert required
    assert f"'osaudit{required.group(1)}'" in (ROOT / ".github" / "workflows" / "ci.yml").read_text()
