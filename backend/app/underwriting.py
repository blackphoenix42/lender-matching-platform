from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from sqlalchemy.orm import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from .models import (
    LoanApplication, UnderwritingRun, Lender, PolicyVersion, MatchResult, RuleEvaluation
)
from .policy_engine import evaluate_policy

def derive_features(app: LoanApplication) -> Dict[str, Any]:
    now_year = datetime.utcnow().year
    eq_year = app.equipment.year
    equipment_age_years = None
    if eq_year:
        equipment_age_years = max(0, now_year - eq_year)

    is_trucking = (app.equipment.type.lower() in ["truck", "tractor", "semi"]) or (app.business.industry == "trucking")

    tib_years = app.business.time_in_business_months / 12.0

    return {
        "business": {
            "industry": app.business.industry,
            "state": app.business.state,
            "time_in_business_years": tib_years,
            "annual_revenue": app.business.annual_revenue,
            "industry_experience_years": app.business.industry_experience_years,
            "fleet_size": app.business.fleet_size,
        },
        "guarantor": {
            "fico": app.guarantor.fico,
            "is_us_citizen": app.guarantor.is_us_citizen,
            "has_bankruptcy": app.guarantor.has_bankruptcy,
            "bankruptcy_discharge_years_ago": app.guarantor.bankruptcy_discharge_years_ago,
            "has_tax_lien": app.guarantor.has_tax_lien,
            "recent_collections_or_chargeoffs_years": app.guarantor.recent_collections_or_chargeoffs_years,
        },
        "business_credit": {
            "paynet_score": app.business_credit.paynet_score,
            "num_tradelines": app.business_credit.num_tradelines,
            "comparable_installment_percent": app.business_credit.comparable_installment_percent,
        },
        "equipment": {
            "type": app.equipment.type,
            "year": app.equipment.year,
            "mileage": app.equipment.mileage,
            "purchase_type": app.equipment.purchase_type,
            "is_titled_asset": app.equipment.is_titled_asset,
        },
        "loan_request": {
            "amount": app.loan_request.amount,
            "term_months": app.loan_request.term_months,
            "down_payment_percent": app.loan_request.down_payment_percent,
        },
        "derived": {
            "equipment_age_years": equipment_age_years,
            "is_trucking": is_trucking,
        }
    }

# -------- Custom rules registry --------
def build_custom_registry():
    return {
        "citizens_term_allowed": citizens_term_allowed,
        "citizens_bankruptcy_ok": citizens_bankruptcy_ok,
        "stearns_bankruptcy_ok": stearns_bankruptcy_ok,
        "advantage_startup_override": advantage_startup_override,
    }

def citizens_bankruptcy_ok(features: Dict[str, Any], rule: Dict[str, Any]):
    g = features.get("guarantor", {})
    if not g.get("has_bankruptcy"):
        return True, g.get("has_bankruptcy"), "no_bk", "No bankruptcy."
    years = g.get("bankruptcy_discharge_years_ago")
    ok = years is not None and years >= 5
    msg = "Bankruptcy discharge >= 5 years." if ok else f"Bankruptcy discharge must be >=5 years; got {years}."
    return ok, years, 5, msg

def stearns_bankruptcy_ok(features: Dict[str, Any], rule: Dict[str, Any]):
    g = features.get("guarantor", {})
    if not g.get("has_bankruptcy"):
        return True, g.get("has_bankruptcy"), "no_bk", "No bankruptcy."
    years = g.get("bankruptcy_discharge_years_ago")
    ok = years is not None and years >= 7
    msg = "Bankruptcy discharge >= 7 years." if ok else f"No bankruptcy in last 7 years; got {years}."
    return ok, years, 7, msg

def citizens_term_allowed(features: Dict[str, Any], rule: Dict[str, Any]):
    # Simplified term rules:
    # - if truck and mileage > 600k => max term 36
    # - else if equipment age >= 8 => max term 36
    # - else => max term 60
    eq = features.get("equipment", {})
    derived = features.get("derived", {})
    req = features.get("loan_request", {})

    term = req.get("term_months")
    mileage = eq.get("mileage") or 0
    age = derived.get("equipment_age_years") or 0
    eq_type = (eq.get("type") or "").lower()

    max_term = 60
    if eq_type in ["truck", "tractor", "semi"] and mileage > 600_000:
        max_term = 36
    elif age >= 8:
        max_term = 36

    ok = term is not None and term <= max_term
    msg = f"Term <= {max_term} allowed." if ok else f"Requested term {term} exceeds max allowed {max_term}."
    return ok, {"term": term, "age": age, "mileage": mileage}, {"max_term": max_term}, msg

def advantage_startup_override(features: Dict[str, Any], rule: Dict[str, Any]):
    # Soft rule: if TIB < 2 yrs => require fico>=700 and industry_experience_years>=3
    b = features.get("business", {})
    g = features.get("guarantor", {})
    tib = b.get("time_in_business_years") or 0
    if tib >= 2:
        return True, tib, ">=2", "Not a startup (>=2 years)."

    fico = g.get("fico") or 0
    exp = b.get("industry_experience_years") or 0
    ok = (fico >= 700) and (exp >= 3)
    msg = "Startup override satisfied." if ok else f"Startup requires FICO>=700 and industry experience>=3; got FICO={fico}, exp={exp}."
    return ok, {"tib": tib, "fico": fico, "exp": exp}, {"fico": 700, "exp": 3}, msg

# -------- Parallel evaluation w/ retries --------
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.25, min=0.25, max=2))
def _eval_one(db_url: str, lender_id: str, policy: Dict[str, Any], features: Dict[str, Any]):
    # db_url unused here (kept to show how you'd isolate tasks or remote workers)
    # For "retry demo": any transient exception would be retried by tenacity.
    registry = build_custom_registry()
    return evaluate_policy(policy, features, registry)

def run_underwriting(db: Session, run: UnderwritingRun) -> None:
    run.status = "running"
    run.started_at = datetime.utcnow()
    db.commit()

    app = db.get(LoanApplication, run.application_id)
    features = derive_features(app)

    lenders: List[Lender] = db.query(Lender).filter(Lender.active == True).all()
    lender_to_policy: List[Tuple[str, PolicyVersion, Dict[str, Any]]] = []
    for l in lenders:
        pv = (
            db.query(PolicyVersion)
            .filter(PolicyVersion.lender_id == l.id, PolicyVersion.status == "active")
            .order_by(PolicyVersion.created_at.desc())
            .first()
        )
        if pv:
            lender_to_policy.append((l.id, pv, pv.policy_json))

    results_to_persist = []

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(lender_to_policy)))) as ex:
        futs = {}
        for lender_id, pv, policy in lender_to_policy:
            fut = ex.submit(_eval_one, "db", lender_id, policy, features)
            futs[fut] = (lender_id, pv)

        for fut in as_completed(futs):
            lender_id, pv = futs[fut]
            try:
                res = fut.result()
                results_to_persist.append((lender_id, pv, res))
            except Exception as e:
                # Persist failure as ineligible with error reason
                results_to_persist.append((lender_id, pv, {
                    "eligible": False,
                    "selected_program_id": None,
                    "fit_score": 0,
                    "rejection_reasons": [f"Evaluation failed: {str(e)}"],
                    "rule_evaluations": [],
                }))

    # Replace existing results for this run
    db.query(MatchResult).filter(MatchResult.run_id == run.id).delete()
    db.commit()

    for lender_id, pv, res in results_to_persist:
        mr = MatchResult(
            run_id=run.id,
            lender_id=lender_id,
            policy_version_id=pv.id,
            eligible=bool(res.get("eligible")),
            selected_program_id=res.get("selected_program_id"),
            fit_score=int(res.get("fit_score", 0)),
            rejection_reasons=res.get("rejection_reasons", []),
        )
        db.add(mr)
        db.flush()

        for reval in res.get("rule_evaluations", []):
            db.add(RuleEvaluation(
                match_result_id=mr.id,
                rule_id=reval.get("rule_id", ""),
                passed=bool(reval.get("passed")),
                fact_value=reval.get("fact_value"),
                expected=reval.get("expected"),
                message=reval.get("message", ""),
            ))

    run.status = "completed"
    run.finished_at = datetime.utcnow()
    db.commit()
