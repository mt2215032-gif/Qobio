"""Qubico AI evaluation runner.

Offline (default) — no credentials, deterministic, runs in CI:
  * intent routing accuracy (rules) and coverage
  * what-if parameter extraction accuracy
  * verifier accuracy: supported claims accepted, unsupported claims rejected
  * calculation correctness on a hand-computed golden dataset

Live (--live) — needs a configured provider (LLM_PROVIDER=anthropic and
credentials). Not run in CI. Measures:
  * LLM routing accuracy on the same cases (forced through the LLM)
  * structured-output validity rate
  * unsupported-claim rate of AI narratives on the golden dataset

Usage:  python -m evals.run_evals [--live] [--json out.json]
Exit code is 1 when an offline metric is below its threshold.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from app.agents.intent import classify_by_rules  # noqa: E402
from app.agents.scenario_params import extract_scenario  # noqa: E402
from app.agents.verification import verify_text  # noqa: E402
from app.tools.data_analysis import ingest, metrics  # noqa: E402

THRESHOLDS = {"routing_accuracy": 0.95, "scenario_accuracy": 1.0, "verifier_accuracy": 1.0, "calculation_accuracy": 1.0}


def _load(name: str) -> dict[str, Any]:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def _dig(obj: Any, path: str) -> Any:
    for part in path.split("."):
        obj = obj[part]
    return obj


def eval_routing() -> dict[str, Any]:
    cases = _load("routing_cases.json")["cases"]
    failures, routed = [], 0
    for c in cases:
        d = classify_by_rules(c["text"])
        routed += d is not None
        got = None if d is None else {"intent": d.intent, "role_key": d.role_key, "focus": d.focus}
        ok = d is not None and d.intent == c["intent"]
        ok = ok and ("role_key" not in c or d.role_key == c["role_key"]) and ("focus" not in c or d.focus == c["focus"])
        if not ok:
            failures.append({"text": c["text"], "expected": c, "got": got})
    return {
        "cases": len(cases),
        "routing_accuracy": 1 - len(failures) / len(cases),
        "rule_coverage": routed / len(cases),
        "failures": failures,
    }


def eval_scenarios() -> dict[str, Any]:
    cases = _load("scenario_cases.json")["cases"]
    failures = [
        {"text": c["text"], "expected": c["params"], "got": got}
        for c in cases
        if (got := extract_scenario(c["text"])) != c["params"]
    ]
    return {"cases": len(cases), "scenario_accuracy": 1 - len(failures) / len(cases), "failures": failures}


def eval_verifier() -> dict[str, Any]:
    data = _load("verification_cases.json")
    failures = []
    unsupported_total = unsupported_caught = 0
    for c in data["cases"]:
        ok = verify_text(c["text"], data["facts"])["ok"]
        if not c["ok"]:
            unsupported_total += 1
            unsupported_caught += not ok
        if ok is not c["ok"]:
            failures.append({"text": c["text"], "expected_ok": c["ok"]})
    return {
        "cases": len(data["cases"]),
        "verifier_accuracy": 1 - len(failures) / len(data["cases"]),
        "unsupported_claim_detection": unsupported_caught / unsupported_total if unsupported_total else None,
        "failures": failures,
    }


def golden_overview() -> dict[str, Any]:
    spec = _load("golden_small.expected.json")
    parsed = ingest.parse_upload("golden_small.csv", (ROOT / "golden_small.csv").read_bytes(), max_rows=1000, max_columns=20)
    prep = metrics.prepare(parsed.frame, spec["mapping"])
    return metrics.compute_overview(prep)


def eval_calculations() -> dict[str, Any]:
    spec = _load("golden_small.expected.json")
    result = golden_overview()
    failures = []
    for path, expected in spec["expected"].items():
        got = _dig(result, path)
        if got != expected:
            failures.append({"metric": path, "expected": expected, "got": got})
    net = result["profitability"]["net_profit"]["status"]
    if net != "not_computable":
        failures.append({"metric": "net_profit.status", "expected": "not_computable", "got": net})
    checks = len(spec["expected"]) + 1
    return {"checks": checks, "calculation_accuracy": 1 - len(failures) / checks, "failures": failures}


def eval_live() -> dict[str, Any]:
    """Uses the configured provider. Every call is billed by the provider."""
    from app.agents.intent import _SYSTEM, _LlmIntent
    from app.agents.runtime import _NARRATOR_SYSTEM, _Narrative
    from app.llm.base import LlmError
    from app.llm.factory import get_provider

    provider = get_provider()
    if provider is None or provider.name == "mock":
        return {"skipped": "No real provider configured (set LLM_PROVIDER=anthropic and credentials)."}

    def structured(model, system, user):
        schema = model.model_json_schema()
        schema["additionalProperties"] = False
        raw = provider.complete(system=system, user=user, max_tokens=800, effort="low", json_schema=schema).text
        return model.model_validate(json.loads(raw))

    cases = _load("routing_cases.json")["cases"]
    correct = valid = 0
    started = time.perf_counter()
    for c in cases:
        try:
            out = structured(_LlmIntent, _SYSTEM, f"<request>{c['text']}</request>")
            valid += 1
            correct += out.intent == c["intent"]
        except (LlmError, ValueError):
            pass
    facts = golden_overview()
    narratives, unsupported = 0, 0
    for locale in ("ar", "en"):
        for _ in range(3):
            try:
                text = structured(
                    _Narrative, _NARRATOR_SYSTEM, f"Language: {locale}\n<facts>{json.dumps(facts, default=str)}</facts>"
                ).summary
                narratives += 1
                unsupported += not verify_text(text, facts)["ok"]
            except (LlmError, ValueError):
                pass
    return {
        "provider": provider.name,
        "model": provider.model,
        "llm_routing_accuracy": correct / len(cases),
        "structured_validity": valid / len(cases),
        "narratives": narratives,
        "narrative_unsupported_claim_rate": unsupported / narratives if narratives else None,
        "seconds": round(time.perf_counter() - started, 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true", help="also run evaluations that call the configured LLM provider")
    parser.add_argument("--json", type=Path, help="write the full report to this file")
    args = parser.parse_args()

    report: dict[str, Any] = {
        "routing": eval_routing(),
        "scenario_extraction": eval_scenarios(),
        "verification": eval_verifier(),
        "calculations": eval_calculations(),
    }
    if args.live:
        report["live"] = eval_live()

    failed = []
    for section in report.values():
        for metric, threshold in THRESHOLDS.items():
            if metric in section:
                status = "PASS" if section[metric] >= threshold else "FAIL"
                if status == "FAIL":
                    failed.append(metric)
                print(f"{status}  {metric:<24} {section[metric]:.3f}  (threshold {threshold})")
    for key in ("rule_coverage", "unsupported_claim_detection"):
        for section in report.values():
            if section.get(key) is not None:
                print(f"INFO  {key:<24} {section[key]:.3f}")
    if "live" in report:
        print("LIVE ", json.dumps(report["live"], ensure_ascii=False))
    for section in report.values():
        for f in section.get("failures", []):
            print("  failure:", json.dumps(f, ensure_ascii=False))
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
