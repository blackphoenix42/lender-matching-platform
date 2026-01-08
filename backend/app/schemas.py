from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field

class BusinessIn(BaseModel):
    name: Optional[str] = None
    industry: str
    state: str
    time_in_business_months: int
    annual_revenue: Optional[float] = None
    industry_experience_years: Optional[int] = None
    fleet_size: Optional[int] = None

class GuarantorIn(BaseModel):
    fico: int
    is_us_citizen: Optional[bool] = None

    has_bankruptcy: bool = False
    bankruptcy_discharge_years_ago: Optional[int] = None

    has_tax_lien: bool = False
    has_judgement: bool = False
    has_foreclosure: bool = False
    has_repossession: bool = False
    recent_collections_or_chargeoffs_years: Optional[int] = None

class BusinessCreditIn(BaseModel):
    paynet_score: Optional[int] = None
    num_tradelines: Optional[int] = None
    comparable_installment_percent: Optional[int] = None

class EquipmentIn(BaseModel):
    type: str
    year: Optional[int] = None
    mileage: Optional[int] = None
    hours: Optional[int] = None
    purchase_type: Optional[str] = None  # dealer/private_party/sale_leaseback
    is_titled_asset: bool = False

class LoanRequestIn(BaseModel):
    amount: int
    term_months: int
    down_payment_percent: Optional[int] = None
    soft_cost_percent: Optional[int] = None

class LoanApplicationCreate(BaseModel):
    business: BusinessIn
    guarantor: GuarantorIn
    business_credit: BusinessCreditIn
    equipment: EquipmentIn
    loan_request: LoanRequestIn
    status: str = "submitted"

class LoanApplicationOut(BaseModel):
    id: int
    status: str
    business: BusinessIn
    guarantor: GuarantorIn
    business_credit: BusinessCreditIn
    equipment: EquipmentIn
    loan_request: LoanRequestIn

class LenderOut(BaseModel):
    id: str
    name: str
    active: bool

class PolicyVersionOut(BaseModel):
    id: int
    lender_id: str
    version: str
    status: str
    policy_json: Dict[str, Any]

class PolicyVersionCreate(BaseModel):
    version: str = Field(..., examples=["2025-11"])
    policy_json: Dict[str, Any]

class PolicyVersionUpdate(BaseModel):
    policy_json: Dict[str, Any]

class UnderwriteStartOut(BaseModel):
    run_id: int

class UnderwritingRunOut(BaseModel):
    id: int
    application_id: int
    status: str
    error: Optional[str] = None

class RuleEvaluationOut(BaseModel):
    rule_id: str
    passed: bool
    fact_value: Any = None
    expected: Any = None
    message: str

class MatchResultOut(BaseModel):
    lender_id: str
    lender_name: str
    eligible: bool
    selected_program_id: Optional[str]
    fit_score: int
    rejection_reasons: List[str]
    rule_evaluations: List[RuleEvaluationOut]
