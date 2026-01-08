from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Callable, Tuple
import re
from .utils import get_fact

@dataclass
class RuleEval:
    rule_id: str
    passed: bool
    fact_value: Any
    expected: Any
    message: str
    hard: bool

@dataclass
class ProgramEval:
    program_id: str
    program_name: str
    eligible: bool
    fit_score: int
    rejection_reasons: List[str]
    rule_evals: List[RuleEval]

CustomFn = Callable[[Dict[str, Any], Dict[str, Any]], Tuple[bool, Any, Any, str]]

def _cmp(op: str, fv: Any, expected: Any) -> bool:
    if op == "exists":
        return fv is not None
    if op in (">=", "<=", ">", "<"):
        if fv is None:
            return False
        try:
            fv_num = float(fv)
            exp_num = float(expected)
        except Exception:
            return False
        if op == ">=": return fv_num >= exp_num
        if op == "<=": return fv_num <= exp_num
        if op == ">":  return fv_num > exp_num
        if op == "<":  return fv_num < exp_num
    if op in ("==", "!="):
        if op == "==": return fv == expected
        if op == "!=": return fv != expected
    if op == "in":
        return fv in (expected or [])
    if op == "not_in":
        return fv not in (expected or [])
    if op == "between":
        if fv is None or not isinstance(expected, (list, tuple)) or len(expected) != 2:
            return False
        lo, hi = expected
        try:
            return float(lo) <= float(fv) <= float(hi)
        except Exception:
            return False
    if op == "contains_any":
        if fv is None:
            return False
        if not isinstance(fv, list):
            return False
        exp = expected or []
        s = set(fv)
        return any(x in s for x in exp)
    if op == "regex":
        if fv is None or expected is None:
            return False
        return re.search(str(expected), str(fv)) is not None
    raise ValueError(f"Unknown operator: {op}")

def evaluate_policy(
    policy: Dict[str, Any],
    features: Dict[str, Any],
    custom_registry: Dict[str, CustomFn],
) -> Dict[str, Any]:
    programs = policy.get("programs", [])
    program_evals: List[ProgramEval] = []

    for p in programs:
        pid = p.get("program_id", "")
        pname = p.get("name", pid)
        hard_rules = p.get("hard_rules", [])
        soft_rules = p.get("soft_rules", [])

        eligible = True
        rejection: List[str] = []
        evals: List[RuleEval] = []

        # Hard rules
        for r in hard_rules:
            rid = r.get("id", "")
            op = r.get("op")
            reason = r.get("reason", "Rule failed.")
            fact_path = r.get("fact")
            expected = r.get("value")

            if op == "custom":
                fn_name = r.get("fn")
                fn = custom_registry.get(fn_name)
                if not fn:
                    passed, fv, exp, msg = False, None, expected, f"Missing custom fn: {fn_name}"
                else:
                    passed, fv, exp, msg = fn(features, r)
            else:
                fv = get_fact(features, fact_path) if fact_path else None
                passed = _cmp(op, fv, expected)
                msg = reason if passed else build_fail_message(reason, fact_path, fv, expected)

            evals.append(RuleEval(rid, passed, fv, expected, msg, hard=True))
            if not passed:
                eligible = False
                rejection.append(msg)

        fit = 0
        if eligible:
            fit = 100

            # Soft rules -> penalties
            for r in soft_rules:
                rid = r.get("id", "")
                op = r.get("op")
                reason = r.get("reason", "Soft rule failed.")
                fact_path = r.get("fact")
                expected = r.get("value")
                penalty = int(r.get("penalty", 0))

                if op == "custom":
                    fn_name = r.get("fn")
                    fn = custom_registry.get(fn_name)
                    if not fn:
                        passed, fv, exp, msg = False, None, expected, f"Missing custom fn: {fn_name}"
                    else:
                        passed, fv, exp, msg = fn(features, r)
                else:
                    fv = get_fact(features, fact_path) if fact_path else None
                    passed = _cmp(op, fv, expected)
                    msg = reason if passed else build_fail_message(reason, fact_path, fv, expected)

                evals.append(RuleEval(rid, passed, fv, expected, msg, hard=False))
                if not passed:
                    fit = max(0, fit - penalty)

            # Bonus: FICO above minimum if available
            try:
                fico = get_fact(features, "guarantor.fico")
                min_fico = _min_threshold(hard_rules, "guarantor.fico")
                if fico is not None and min_fico is not None and fico > min_fico:
                    fit += min(10, int((fico - min_fico) / 10) * 2)
            except Exception:
                pass

            # Bonus: time in business above min
            try:
                tib = get_fact(features, "business.time_in_business_years")
                min_tib = _min_threshold(hard_rules, "business.time_in_business_years")
                if tib is not None and min_tib is not None and tib > min_tib:
                    fit += min(10, int(tib - min_tib) * 2)
            except Exception:
                pass

            fit = min(100, max(0, fit))

        program_evals.append(ProgramEval(pid, pname, eligible, fit, rejection, evals))

    # choose best program
    eligible_programs = [pe for pe in program_evals if pe.eligible]
    if eligible_programs:
        best = sorted(eligible_programs, key=lambda x: x.fit_score, reverse=True)[0]
        return {
            "eligible": True,
            "selected_program_id": best.program_id,
            "fit_score": best.fit_score,
            "rejection_reasons": [],
            "rule_evaluations": [re_to_dict(e) for e in best.rule_evals],
        }

    # if none eligible: pick the "closest" (fewest hard failures), return reasons from that program
    if program_evals:
        def hard_fail_count(pe: ProgramEval) -> int:
            return sum(1 for e in pe.rule_evals if e.hard and not e.passed)
        closest = sorted(program_evals, key=lambda pe: (hard_fail_count(pe), len(pe.rejection_reasons)))[0]
        return {
            "eligible": False,
            "selected_program_id": None,
            "fit_score": 0,
            "rejection_reasons": closest.rejection_reasons[:10],
            "rule_evaluations": [re_to_dict(e) for e in closest.rule_evals],
        }

    return {
        "eligible": False,
        "selected_program_id": None,
        "fit_score": 0,
        "rejection_reasons": ["No programs configured."],
        "rule_evaluations": [],
    }

def build_fail_message(reason: str, fact_path: Optional[str], fv: Any, expected: Any) -> str:
    if fact_path:
        return f"{reason} (fact={fact_path}, got={fv}, expected={expected})"
    return reason

def _min_threshold(rules: List[Dict[str, Any]], fact: str) -> Optional[float]:
    vals = []
    for r in rules:
        if r.get("fact") == fact and r.get("op") in (">=", ">"):
            try:
                vals.append(float(r.get("value")))
            except Exception:
                pass
    if not vals:
        return None
    return max(vals)

def re_to_dict(e: RuleEval) -> Dict[str, Any]:
    return {
        "rule_id": e.rule_id,
        "passed": e.passed,
        "fact_value": e.fact_value,
        "expected": e.expected,
        "message": e.message,
        "hard": e.hard,
    }
