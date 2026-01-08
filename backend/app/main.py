import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from . import models
from .schemas import (
    LoanApplicationCreate, LoanApplicationOut,
    LenderOut, PolicyVersionOut, PolicyVersionCreate, PolicyVersionUpdate,
    UnderwriteStartOut, UnderwritingRunOut, MatchResultOut,
    BusinessIn, GuarantorIn, BusinessCreditIn, EquipmentIn, LoanRequestIn
)
from .seed import seed_if_needed
from .underwriting import run_underwriting
from datetime import datetime

app = FastAPI(title="Lender Matching Platform")

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in cors_origins if x.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    if os.getenv("SEED_ON_STARTUP", "true").lower() == "true":
        from .db import SessionLocal
        db = SessionLocal()
        try:
            seed_if_needed(db)
        finally:
            db.close()

def _app_to_out(app_obj: models.LoanApplication) -> LoanApplicationOut:
    return LoanApplicationOut(
        id=app_obj.id,
        status=app_obj.status,
        business=BusinessIn(
            name=app_obj.business.name,
            industry=app_obj.business.industry,
            state=app_obj.business.state,
            time_in_business_months=app_obj.business.time_in_business_months,
            annual_revenue=app_obj.business.annual_revenue,
            industry_experience_years=app_obj.business.industry_experience_years,
            fleet_size=app_obj.business.fleet_size,
        ),
        guarantor=GuarantorIn(
            fico=app_obj.guarantor.fico,
            is_us_citizen=app_obj.guarantor.is_us_citizen,
            has_bankruptcy=app_obj.guarantor.has_bankruptcy,
            bankruptcy_discharge_years_ago=app_obj.guarantor.bankruptcy_discharge_years_ago,
            has_tax_lien=app_obj.guarantor.has_tax_lien,
            has_judgement=app_obj.guarantor.has_judgement,
            has_foreclosure=app_obj.guarantor.has_foreclosure,
            has_repossession=app_obj.guarantor.has_repossession,
            recent_collections_or_chargeoffs_years=app_obj.guarantor.recent_collections_or_chargeoffs_years,
        ),
        business_credit=BusinessCreditIn(
            paynet_score=app_obj.business_credit.paynet_score,
            num_tradelines=app_obj.business_credit.num_tradelines,
            comparable_installment_percent=app_obj.business_credit.comparable_installment_percent,
        ),
        equipment=EquipmentIn(
            type=app_obj.equipment.type,
            year=app_obj.equipment.year,
            mileage=app_obj.equipment.mileage,
            hours=app_obj.equipment.hours,
            purchase_type=app_obj.equipment.purchase_type,
            is_titled_asset=app_obj.equipment.is_titled_asset,
        ),
        loan_request=LoanRequestIn(
            amount=app_obj.loan_request.amount,
            term_months=app_obj.loan_request.term_months,
            down_payment_percent=app_obj.loan_request.down_payment_percent,
            soft_cost_percent=app_obj.loan_request.soft_cost_percent,
        ),
    )

# ---------- Applications ----------
@app.post("/applications", response_model=LoanApplicationOut)
def create_application(payload: LoanApplicationCreate, db: Session = Depends(get_db)):
    b = models.Business(**payload.business.model_dump())
    g = models.Guarantor(**payload.guarantor.model_dump())
    bc = models.BusinessCredit(**payload.business_credit.model_dump())
    eq = models.Equipment(**payload.equipment.model_dump())
    lr = models.LoanRequest(**payload.loan_request.model_dump())

    db.add_all([b, g, bc, eq, lr])
    db.flush()

    app_obj = models.LoanApplication(
        business_id=b.id,
        guarantor_id=g.id,
        business_credit_id=bc.id,
        equipment_id=eq.id,
        loan_request_id=lr.id,
        status=payload.status,
    )
    db.add(app_obj)
    db.commit()

    app_obj = db.get(models.LoanApplication, app_obj.id)
    return _app_to_out(app_obj)

@app.get("/applications", response_model=list[LoanApplicationOut])
def list_applications(db: Session = Depends(get_db)):
    apps = db.query(models.LoanApplication).order_by(models.LoanApplication.created_at.desc()).all()
    return [_app_to_out(a) for a in apps]

@app.get("/applications/{app_id}", response_model=LoanApplicationOut)
def get_application(app_id: int, db: Session = Depends(get_db)):
    a = db.get(models.LoanApplication, app_id)
    if not a:
        raise HTTPException(404, "Application not found")
    return _app_to_out(a)

@app.put("/applications/{app_id}", response_model=LoanApplicationOut)
def update_application(app_id: int, payload: LoanApplicationCreate, db: Session = Depends(get_db)):
    a = db.get(models.LoanApplication, app_id)
    if not a:
        raise HTTPException(404, "Application not found")

    for k, v in payload.business.model_dump().items():
        setattr(a.business, k, v)
    for k, v in payload.guarantor.model_dump().items():
        setattr(a.guarantor, k, v)
    for k, v in payload.business_credit.model_dump().items():
        setattr(a.business_credit, k, v)
    for k, v in payload.equipment.model_dump().items():
        setattr(a.equipment, k, v)
    for k, v in payload.loan_request.model_dump().items():
        setattr(a.loan_request, k, v)

    a.status = payload.status
    db.commit()
    db.refresh(a)
    return _app_to_out(a)

# ---------- Lenders / Policies ----------
@app.get("/lenders", response_model=list[LenderOut])
def lenders(db: Session = Depends(get_db)):
    ls = db.query(models.Lender).order_by(models.Lender.name.asc()).all()
    return [LenderOut(id=l.id, name=l.name, active=l.active) for l in ls]

@app.get("/lenders/{lender_id}/policy_versions", response_model=list[PolicyVersionOut])
def policy_versions(lender_id: str, db: Session = Depends(get_db)):
    l = db.get(models.Lender, lender_id)
    if not l:
        raise HTTPException(404, "Lender not found")
    pvs = (
        db.query(models.PolicyVersion)
        .filter(models.PolicyVersion.lender_id == lender_id)
        .order_by(models.PolicyVersion.created_at.desc())
        .all()
    )
    return [PolicyVersionOut(id=p.id, lender_id=p.lender_id, version=p.version, status=p.status, policy_json=p.policy_json) for p in pvs]

@app.post("/lenders/{lender_id}/policy_versions", response_model=PolicyVersionOut)
def create_policy_version(lender_id: str, payload: PolicyVersionCreate, db: Session = Depends(get_db)):
    l = db.get(models.Lender, lender_id)
    if not l:
        raise HTTPException(404, "Lender not found")
    pv = models.PolicyVersion(
        lender_id=lender_id,
        version=payload.version,
        status="draft",
        policy_json=payload.policy_json,
    )
    db.add(pv)
    db.commit()
    db.refresh(pv)
    return PolicyVersionOut(id=pv.id, lender_id=pv.lender_id, version=pv.version, status=pv.status, policy_json=pv.policy_json)

@app.put("/policy_versions/{policy_version_id}", response_model=PolicyVersionOut)
def update_policy_version(policy_version_id: int, payload: PolicyVersionUpdate, db: Session = Depends(get_db)):
    pv = db.get(models.PolicyVersion, policy_version_id)
    if not pv:
        raise HTTPException(404, "Policy version not found")
    if pv.status == "archived":
        raise HTTPException(400, "Cannot edit archived policy")
    pv.policy_json = payload.policy_json
    db.commit()
    db.refresh(pv)
    return PolicyVersionOut(id=pv.id, lender_id=pv.lender_id, version=pv.version, status=pv.status, policy_json=pv.policy_json)

@app.post("/policy_versions/{policy_version_id}/activate", response_model=PolicyVersionOut)
def activate_policy_version(policy_version_id: int, db: Session = Depends(get_db)):
    pv = db.get(models.PolicyVersion, policy_version_id)
    if not pv:
        raise HTTPException(404, "Policy version not found")

    # archive existing active for lender
    db.query(models.PolicyVersion).filter(
        models.PolicyVersion.lender_id == pv.lender_id,
        models.PolicyVersion.status == "active",
        models.PolicyVersion.id != pv.id
    ).update({"status": "archived"})

    pv.status = "active"
    db.commit()
    db.refresh(pv)
    return PolicyVersionOut(id=pv.id, lender_id=pv.lender_id, version=pv.version, status=pv.status, policy_json=pv.policy_json)

# ---------- Underwriting ----------
@app.post("/applications/{app_id}/underwrite", response_model=UnderwriteStartOut)
def start_underwrite(app_id: int, db: Session = Depends(get_db)):
    a = db.get(models.LoanApplication, app_id)
    if not a:
        raise HTTPException(404, "Application not found")

    run = models.UnderwritingRun(application_id=app_id, status="pending", created_at=datetime.utcnow())
    db.add(run)
    db.commit()
    db.refresh(run)

    # run underwriting synchronously for simplicity (fits 48h); can be moved to worker/hatchet later
    try:
        run_underwriting(db, run)
    except Exception as e:
        run.status = "failed"
        run.error = str(e)
        run.finished_at = datetime.utcnow()
        db.commit()

    return UnderwriteStartOut(run_id=run.id)

@app.get("/underwriting_runs/{run_id}", response_model=UnderwritingRunOut)
def get_run(run_id: int, db: Session = Depends(get_db)):
    r = db.get(models.UnderwritingRun, run_id)
    if not r:
        raise HTTPException(404, "Run not found")
    return UnderwritingRunOut(id=r.id, application_id=r.application_id, status=r.status, error=r.error)

@app.get("/underwriting_runs/{run_id}/results", response_model=list[MatchResultOut])
def get_results(run_id: int, db: Session = Depends(get_db)):
    r = db.get(models.UnderwritingRun, run_id)
    if not r:
        raise HTTPException(404, "Run not found")

    lender_map = {l.id: l.name for l in db.query(models.Lender).all()}

    mrs = (
        db.query(models.MatchResult)
        .filter(models.MatchResult.run_id == run_id)
        .order_by(models.MatchResult.eligible.desc(), models.MatchResult.fit_score.desc())
        .all()
    )

    out = []
    for mr in mrs:
        evals = (
            db.query(models.RuleEvaluation)
            .filter(models.RuleEvaluation.match_result_id == mr.id)
            .order_by(models.RuleEvaluation.id.asc())
            .all()
        )
        out.append(MatchResultOut(
            lender_id=mr.lender_id,
            lender_name=lender_map.get(mr.lender_id, mr.lender_id),
            eligible=mr.eligible,
            selected_program_id=mr.selected_program_id,
            fit_score=mr.fit_score,
            rejection_reasons=mr.rejection_reasons or [],
            rule_evaluations=[
                {
                    "rule_id": e.rule_id,
                    "passed": e.passed,
                    "fact_value": e.fact_value,
                    "expected": e.expected,
                    "message": e.message,
                } for e in evals
            ],
        ))
    return out
