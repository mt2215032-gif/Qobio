import json
from pathlib import Path

import pytest

from app.agents.intent import classify_by_rules
from app.agents.scenario_params import extract_scenario
from app.agents.verification import verify_text

EVALS = Path(__file__).resolve().parents[1] / "evals"
ROUTING = json.loads((EVALS / "routing_cases.json").read_text(encoding="utf-8"))["cases"]
SCENARIOS = json.loads((EVALS / "scenario_cases.json").read_text(encoding="utf-8"))["cases"]
VERIFY = json.loads((EVALS / "verification_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", ROUTING, ids=lambda c: c["text"][:40])
def test_rule_routing(case):
    decision = classify_by_rules(case["text"])
    assert decision is not None, "no rule matched"
    assert decision.intent == case["intent"]
    if "role_key" in case:
        assert decision.role_key == case["role_key"]
    if "focus" in case:
        assert decision.focus == case["focus"]


@pytest.mark.parametrize("text", ["hello", "مرحبا", "thanks!", "؟؟"])
def test_small_talk_is_not_forced_into_an_intent(text):
    decision = classify_by_rules(text)
    assert decision is None or decision.intent in ("platform_help", "unclear")


@pytest.mark.parametrize("case", SCENARIOS, ids=lambda c: c["text"][:40])
def test_scenario_extraction(case):
    assert extract_scenario(case["text"]) == case["params"]


@pytest.mark.parametrize("case", VERIFY["cases"], ids=lambda c: c["text"][:40])
def test_verifier(case):
    assert verify_text(case["text"], VERIFY["facts"])["ok"] is case["ok"]
