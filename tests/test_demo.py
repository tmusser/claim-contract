"""Instant gallery behavior, safety limits, and installed resource correctness."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from claim_contract.cli import main
from claim_contract.demo import CASE_SPECS, DEMO_SCOPE, demo


ROOT = Path(__file__).parents[1]


def test_default_demo_runs_all_three_real_verdicts(capsys):
    assert main(["demo"]) == 0
    result = capsys.readouterr().out
    assert "READY  |" in result
    assert "REVIEW  |" in result
    assert "BLOCK  |" in result
    assert result.index("READY  |") < result.index("REVIEW  |") < result.index("BLOCK  |")
    assert "CC203" in result
    assert "CC301" in result
    assert "scientific validation" in result.lower()
    assert "No REVIEW or BLOCK rules fired." in result
    assert "\x1b[" not in result  # non-TTY defaults to no color


def test_json_cases_have_true_verdicts_and_findings(capsys):
    assert main(["demo", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["type"] == "claim_contract.demo"
    assert payload["scientific_validation"] is False
    assert payload["automatic_adjudication"] is False
    assert payload["exported_to"] is None
    assert [c["case"] for c in payload["cases"]] == ["ready", "review", "block"]
    assert [c["report"]["verdict"] for c in payload["cases"]] == [
        "READY", "REVIEW", "BLOCK",
    ]
    assert [set(f["rule_id"] for f in c["report"]["findings"])
            for c in payload["cases"]] == [
        set(), {"CC203"}, {"CC203", "CC204", "CC301", "CC304"},
    ]
    assert all(c["report"]["scientific_validation"] is False for c in payload["cases"])
    assert all(c["report"]["not_evaluated"] for c in payload["cases"])


@pytest.mark.parametrize("choice,expected", [
    ("ready", "READY"),
    ("review", "REVIEW"),
    ("block", "BLOCK"),
])
def test_select_one_example_without_gating_verdict(capsys, choice, expected):
    code = main(["demo", "--case", choice, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0  # A demo must not gate on the bundled BLOCK.
    assert len(payload["cases"]) == 1
    assert payload["cases"][0]["case"] == choice
    assert payload["cases"][0]["report"]["verdict"] == expected


def test_markdown_is_copyable_and_preserves_scope(capsys):
    assert main(["demo", "--case", "block", "--format", "markdown"]) == 0
    result = capsys.readouterr().out
    assert result.startswith("# Claim-contract verdict gallery")
    assert "## BLOCK — Causal overclaim" in result
    assert "CC301" in result
    assert "scientific validation" in result
    assert "## READY" not in result


def test_color_control_and_no_color_environment(capsys, monkeypatch):
    assert main(["demo", "--case", "ready", "--color", "always"]) == 0
    assert "\x1b[32m" in capsys.readouterr().out

    monkeypatch.setenv("NO_COLOR", "1")
    assert main(["demo", "--case", "ready"]) == 0
    assert "\x1b[" not in capsys.readouterr().out
    assert main(["demo", "--case", "ready", "--color", "never"]) == 0
    assert "\x1b[" not in capsys.readouterr().out


def test_embedded_contract_bytes_match_reproducible_gallery_sources():
    for name, *_ in CASE_SPECS:
        embedded = files("claim_contract").joinpath(
            "demo_cases", f"{name}.yaml",
        ).read_bytes()
        original = (
            ROOT / "examples" /
            {"ready": "descriptive_summary", "review": "missing_uncertainty",
             "block": "onboarding_conversion"}[name] / "contract.yaml"
        ).read_bytes()
        assert embedded == original


def test_no_files_written_by_default(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    before = sorted(tmp_path.iterdir())
    assert main(["demo", "--json"]) == 0
    assert sorted(tmp_path.iterdir()) == before
    assert json.loads(capsys.readouterr().out)["type"] == "claim_contract.demo"


def test_exports_only_selected_synthetic_yaml_without_clobbering(tmp_path, capsys):
    target = tmp_path / "gallery"
    assert main(["demo", "--case", "review", "--export", str(target), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["exported_to"] == str(target)
    assert sorted(p.name for p in target.iterdir()) == ["README.md", "review.yaml"]
    assert target.joinpath("review.yaml").read_bytes() == (
        ROOT / "examples/missing_uncertainty/contract.yaml"
    ).read_bytes()
    assert "fictional" in (target / "README.md").read_text(encoding="utf-8").lower()

    before = (target / "review.yaml").read_bytes()
    assert main(["demo", "--export", str(target)]) == 2
    assert "already exists" in capsys.readouterr().err
    assert (target / "review.yaml").read_bytes() == before


def test_export_new_directory_for_all_cases(tmp_path, capsys):
    target = tmp_path / "exported"
    assert main(["demo", "--export", str(target)]) == 0
    result = capsys.readouterr().out
    assert "Exported editable fictional YAML" in result
    assert sorted(p.name for p in target.iterdir()) == [
        "README.md", "block.yaml", "ready.yaml", "review.yaml",
    ]
    assert not list(tmp_path.glob(".claim-contract-demo-*"))


def test_export_errors_return_machine_readable_input_error(tmp_path, capsys):
    target = tmp_path / "missing-parent" / "gallery"
    assert main(["demo", "--export", str(target), "--json"]) == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["type"] == "claim_contract.error"
    assert payload["scientific_validation"] is False
    assert not target.exists()


def test_demo_json_conforms_to_schema(capsys):
    schema = json.loads(
        (ROOT / "schemas/claim-demo-v1.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(schema)
    assert main(["demo", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    Draft202012Validator(schema).validate(result)


def test_bundled_example_drift_fails_closed(monkeypatch):
    import claim_contract.demo as gallery

    original = gallery._fixture
    def changed(name):
        if name == "ready":
            return original(name).replace(b"metric_definition_locked: true", b"metric_definition_locked: false")
        return original(name)
    monkeypatch.setattr(gallery, "_fixture", changed)
    with pytest.raises(ValueError, match="drifted"):
        gallery.demo()


def test_cli_help_discovers_demo(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["demo", "--help"])
    assert exc.value.code == 0
    result = capsys.readouterr().out
    assert "--export" in result and "--case" in result
