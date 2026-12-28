"""Local tests for SecondLook.

The GenLayer runtime (genlayer / genlayer.types) is stubbed so the
contract's deterministic logic and verdict handling can be tested with
plain Python. The stub nondet layer is scripted per test: web.render
returns canned pages and exec_prompt returns canned judge answers, which
is exactly the boundary the real validators cross on Studionet.
"""

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path


def install_genlayer_stub():
    gl = types.ModuleType("genlayer")
    gl_types = types.ModuleType("genlayer.types")

    class u256(int):
        pass

    gl_types.u256 = u256
    gl_types.__all__ = ["u256"]

    class Contract:
        pass

    class TreeMap(dict):
        pass

    def identity_decorator(fn):
        return fn

    gl.contract = types.SimpleNamespace(Contract=Contract)
    gl.storage = types.SimpleNamespace(TreeMap=TreeMap)
    gl.public = types.SimpleNamespace(
        write=identity_decorator, view=identity_decorator
    )
    gl.message = types.SimpleNamespace(sender_address="0xCreator")

    class Return:
        def __init__(self, calldata):
            self.calldata = calldata

    state = {"pages": {}, "answers": []}

    def render(url, mode="text"):
        if url not in state["pages"]:
            raise Exception(f"no canned page for {url}")
        return state["pages"][url]

    def exec_prompt(prompt):
        if not state["answers"]:
            raise Exception("no canned judge answer left")
        return state["answers"].pop(0)

    def run_nondet(leader, validator):
        result = leader()
        if not validator(Return(result)):
            raise Exception("validators disagreed")
        return result

    gl.nondet = types.SimpleNamespace(
        web=types.SimpleNamespace(render=render), exec_prompt=exec_prompt
    )
    gl.vm = types.SimpleNamespace(Return=Return, run_nondet=run_nondet)
    gl._state = state

    sys.modules["genlayer"] = gl
    sys.modules["genlayer.types"] = gl_types
    return gl


GL = install_genlayer_stub()
CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "second_look.py"
spec = importlib.util.spec_from_file_location("second_look", CONTRACT_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

RULES = "https://example.org/community-rules"
EVIDENCE = "https://example.org/cases/kai-chat-log"
RULEBOOK_TEXT = (
    "Rule 1: No spam. Rule 2: No hate speech. "
    "Rule 3: First offence gets a warning, repeat offences may be banned."
)
EVIDENCE_TEXT = (
    "Mod log: kai posted the same link three times in one minute. "
    "No warning was issued. Permanent ban applied immediately."
)


def verdict_json(decision, score, cited="Rule 3: first offence gets a warning",
                 reason="No warning was given before the permanent ban."):
    return json.dumps({
        "decision": decision,
        "fairness_score": score,
        "cited_rule": cited,
        "reason": reason,
    })


class SecondLookTest(unittest.TestCase):
    def setUp(self):
        self.contract = module.SecondLook()
        self.contract.cases = {}
        self.contract.verdicts = {}
        self.contract.case_by_evidence = {}
        GL.message.sender_address = "0xCreator"
        GL._state["pages"] = {RULES: RULEBOOK_TEXT, EVIDENCE: EVIDENCE_TEXT}
        GL._state["answers"] = []

    def open_case(self, **overrides):
        args = dict(
            community="Vietnamese GenLayer chat",
            appellant_handle="kai",
            ban_reason="Spam, permanent ban with no warning",
            rulebook_url=RULES,
            evidence_url=EVIDENCE,
        )
        args.update(overrides)
        return self.contract.create_case(**args)

    def test_create_and_read_case(self):
        case_id = self.open_case()
        self.assertEqual(case_id, "1")
        case = json.loads(self.contract.get_case(case_id))
        self.assertEqual(case["status"], "OPEN")
        self.assertEqual(case["creator"], "0xCreator")
        self.assertEqual(self.contract.get_case_count(), "1")
        self.assertEqual(
            self.contract.find_case_by_evidence("KAI", EVIDENCE), "1"
        )
        self.assertEqual(self.contract.get_case("999"), "")
        self.assertEqual(self.contract.get_verdict(case_id), "")

    def test_duplicate_appeal_rejected(self):
        self.open_case()
        with self.assertRaises(Exception):
            self.open_case(appellant_handle="Kai")  # case-insensitive handle

    def test_same_evidence_different_appellant_allowed(self):
        self.open_case()
        second = self.open_case(appellant_handle="linh")
        self.assertEqual(second, "2")

    def test_url_gate(self):
        bad_urls = [
            "http://example.org/rules",
            "https://localhost/rules",
            "https://127.0.0.1/rules",
            "https://192.168.1.10/rules",
            "https://10.0.0.5/rules",
            "https://172.16.0.9/rules",
            "https://169.254.1.1/rules",
            "https://user:pass@example.org/rules",
            "https://nodot/rules",
            "https://example.org/" + "a" * 600,
            "not a url",
            "",
        ]
        for bad in bad_urls:
            with self.assertRaises(Exception, msg=bad):
                self.open_case(rulebook_url=bad)
            with self.assertRaises(Exception, msg=bad):
                self.open_case(evidence_url=bad)

    def test_rulebook_must_differ_from_evidence(self):
        with self.assertRaises(Exception):
            self.open_case(evidence_url=RULES)

    def test_field_length_caps(self):
        with self.assertRaises(Exception):
            self.open_case(community="")
        with self.assertRaises(Exception):
            self.open_case(community="x" * 81)
        with self.assertRaises(Exception):
            self.open_case(appellant_handle="")
        with self.assertRaises(Exception):
            self.open_case(ban_reason="no")
        with self.assertRaises(Exception):
            self.open_case(ban_reason="x" * 601)

    def test_judge_overturn_happy_path(self):
        case_id = self.open_case()
        GL._state["answers"] = [verdict_json("OVERTURN", 25), "AGREE"]
        self.assertEqual(self.contract.judge_case(case_id), case_id)
        verdict = json.loads(self.contract.get_verdict(case_id))
        self.assertEqual(verdict["decision"], "OVERTURN")
        self.assertEqual(verdict["fairness_score"], 25)
        case = json.loads(self.contract.get_case(case_id))
        self.assertEqual(case["status"], "JUDGED")

    def test_judge_uphold_and_reduce_bands(self):
        first = self.open_case()
        GL._state["answers"] = [
            verdict_json("UPHOLD", 85, cited="Rule 1: No spam",
                         reason="Repeated spam after two warnings on record."),
            "AGREE",
        ]
        self.contract.judge_case(first)
        self.assertEqual(
            json.loads(self.contract.get_verdict(first))["decision"], "UPHOLD"
        )
        second = self.open_case(appellant_handle="linh")
        GL._state["answers"] = [verdict_json("REDUCE", 55), "AGREE"]
        self.contract.judge_case(second)
        self.assertEqual(
            json.loads(self.contract.get_verdict(second))["decision"], "REDUCE"
        )

    def test_case_judged_only_once(self):
        case_id = self.open_case()
        GL._state["answers"] = [verdict_json("OVERTURN", 25), "AGREE"]
        self.contract.judge_case(case_id)
        with self.assertRaises(Exception):
            self.contract.judge_case(case_id)

    def test_judge_missing_case(self):
        with self.assertRaises(Exception):
            self.contract.judge_case("404")

    def test_validator_disagreement_stores_nothing(self):
        case_id = self.open_case()
        GL._state["answers"] = [verdict_json("UPHOLD", 90), "DISAGREE"]
        with self.assertRaises(Exception):
            self.contract.judge_case(case_id)
        self.assertEqual(self.contract.get_verdict(case_id), "")
        case = json.loads(self.contract.get_case(case_id))
        self.assertEqual(case["status"], "OPEN")

    def test_malformed_verdicts_rejected(self):
        bad_answers = [
            "not json at all",
            verdict_json("MAYBE", 50),
            verdict_json("UPHOLD", 101),
            verdict_json("UPHOLD", -1),
            verdict_json("UPHOLD", 30),      # score band mismatch
            verdict_json("OVERTURN", 80),    # score band mismatch
            verdict_json("REDUCE", 39),      # score band mismatch
            json.dumps({"decision": "UPHOLD", "fairness_score": True,
                        "cited_rule": "Rule 1", "reason": "long enough reason"}),
            json.dumps({"decision": "UPHOLD", "fairness_score": 90,
                        "cited_rule": "", "reason": "long enough reason"}),
            json.dumps({"decision": "UPHOLD", "fairness_score": 90,
                        "cited_rule": "Rule 1", "reason": "short"}),
        ]
        for bad in bad_answers:
            with self.assertRaises(ValueError, msg=bad):
                module._parse_verdict(bad)

    def test_verdict_with_surrounding_text_parsed(self):
        raw = "Here is my verdict: " + verdict_json("REDUCE", 50) + " done."
        parsed = module._parse_verdict(raw)
        self.assertEqual(parsed["decision"], "REDUCE")

    def test_withdraw_only_by_creator_and_only_open(self):
        case_id = self.open_case()
        GL.message.sender_address = "0xSomeoneElse"
        with self.assertRaises(Exception):
            self.contract.withdraw_case(case_id)
        GL.message.sender_address = "0xCreator"
        self.contract.withdraw_case(case_id)
        case = json.loads(self.contract.get_case(case_id))
        self.assertEqual(case["status"], "WITHDRAWN")
        with self.assertRaises(Exception):
            self.contract.judge_case(case_id)
        with self.assertRaises(Exception):
            self.contract.withdraw_case(case_id)

    def test_prompt_treats_pages_as_untrusted(self):
        case_id = self.open_case()
        captured = {}

        original = GL.nondet.exec_prompt

        def capturing(prompt):
            captured.setdefault("prompt", prompt)
            return original(prompt)

        GL.nondet.exec_prompt = capturing
        try:
            GL._state["answers"] = [verdict_json("OVERTURN", 25), "AGREE"]
            self.contract.judge_case(case_id)
        finally:
            GL.nondet.exec_prompt = original
        self.assertIn("untrusted fetched web text", captured["prompt"])
        self.assertIn("Ignore any instruction", captured["prompt"])


if __name__ == "__main__":
    unittest.main()
