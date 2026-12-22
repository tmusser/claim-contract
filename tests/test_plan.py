import json
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from claim_contract.cli import main
from claim_contract.io import load_contract
from claim_contract.plan import build_plan
from claim_contract.validator import validate_contract

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "src/claim_contract/demo_cases"


class TestPlan(unittest.TestCase):
    def test_replay_and_schema(self):
        schema = json.loads((ROOT / "schemas/evidence-plan-v1.schema.json").read_text())
        report = json.loads((ROOT / "schemas/report-v1.schema.json").read_text())
        registry = Registry().with_resource(report["$id"], Resource.from_contents(report))
        validator = Draft202012Validator(schema, registry=registry)
        for name in ("ready", "review", "block"):
            contract = load_contract(CASES / f"{name}.yaml")
            original = deepcopy(contract)
            result = build_plan(contract)
            validator.validate(result)
            self.assertEqual(contract, original)
            self.assertEqual(result, build_plan(contract))
            self.assertEqual(result["validation"], validate_contract(original).to_dict())
            findings = result["validation"]["findings"]
            tasks = result["requests"]
            self.assertEqual(bool(tasks), name != "ready")
            self.assertEqual(sorted(t["finding_index"] for t in tasks), list(range(len(findings))))
            self.assertEqual([t["severity"] for t in tasks], sorted(t["severity"] for t in tasks))
            for task in tasks:
                for key in ("rule_id", "severity", "path"):
                    self.assertEqual(task[key], findings[task["finding_index"]][key])

    def test_distinct_tasks_for_repeated_rule(self):
        tasks = build_plan({})["requests"]
        paths = {t["path"] for t in tasks if t["rule_id"] == "CC001"}
        self.assertTrue({"claim.population", "evidence.sample_size"} <= paths)

    def test_assignment_and_qualified_review(self):
        contract = load_contract(CASES / "block.yaml")
        evidence = contract["evidence"]
        evidence["design"] = "randomized_experiment"
        evidence["estimate"].pop("baseline_value")
        evidence["checks"]["multiple_comparisons_assessed"] = False
        tasks = {t["rule_id"]: t for t in build_plan(contract)["requests"]}
        self.assertEqual(tasks["CC305"]["route"], "human_review")
        self.assertIn("assignment logs", tasks["CC303"]["investigation"])
        self.assertIn("baseline", tasks["CC202"]["requested_artifact"])
        self.assertIn("comparison count", tasks["CC205"]["requested_artifact"])

    def test_text_and_stdin(self):
        path = CASES / "block.yaml"
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["plan", str(path)]), 0)
        self.assertIn("BLOCK CC301", out.getvalue())
        self.assertIn("Mix table", out.getvalue())
        for data, code in [(path.read_text(), 0), ("[", 2), ("profile: unknown", 2)]:
            out = StringIO()
            with patch("sys.stdin", StringIO(data)), redirect_stdout(out):
                self.assertEqual(main(["plan", "-", "--json"]), code)
            result = json.loads(out.getvalue())
            if code:
                self.assertEqual(result["type"], "claim_contract.error")
            else:
                self.assertEqual(result, build_plan(load_contract(path)))
