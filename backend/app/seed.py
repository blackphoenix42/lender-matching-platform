from sqlalchemy.orm import Session
from .models import Lender, PolicyVersion

def seed_if_needed(db: Session):
    # lenders
    lenders = [
        ("advantage", "Advantage+ Financing"),
        ("apex", "Apex Commercial Capital"),
        ("citizens", "Citizens Bank"),
        ("stearns", "Stearns Bank"),
        ("falcon", "Falcon Equipment Finance"),
    ]
    for lid, name in lenders:
        if not db.get(Lender, lid):
            db.add(Lender(id=lid, name=name, active=True))
    db.commit()

    # active policy versions (simple v1)
    existing = db.query(PolicyVersion).count()
    if existing > 0:
        return

    policies = build_seed_policies()
    for lender_id, policy in policies.items():
        pv = PolicyVersion(
            lender_id=lender_id,
            version="v1",
            status="active",
            policy_json=policy
        )
        db.add(pv)
    db.commit()

def build_seed_policies():
    # NOTE: These are simplified, editable v1 policies (JSON DSL).
    # You can expand or add more rules/tables without changing engine code.

    excluded_industries_generic = ["adult_entertainment", "weapons", "gambling", "cannabis", "oil_and_gas"]

    advantage = {
        "lender_id": "advantage",
        "version": "v1",
        "programs": [
            {
                "program_id": "icp_75k",
                "name": "Broker ICP (<=75K, non-trucking)",
                "hard_rules": [
                    {"id":"amt_min", "fact":"loan_request.amount", "op":">=", "value":10000,
                     "reason":"Minimum loan amount is $10,000."},
                    {"id":"amt_max", "fact":"loan_request.amount", "op":"<=", "value":75000,
                     "reason":"Maximum loan amount is $75,000."},
                    {"id":"term_max", "fact":"loan_request.term_months", "op":"<=", "value":60,
                     "reason":"Maximum term is 60 months."},
                    {"id":"citizen", "fact":"guarantor.is_us_citizen", "op":"==", "value":True,
                     "reason":"US citizenship required."},
                    {"id":"fico_min", "fact":"guarantor.fico", "op":">=", "value":680,
                     "reason":"Minimum FICO is 680."},
                    {"id":"no_tax_lien", "fact":"guarantor.has_tax_lien", "op":"==", "value":False,
                     "reason":"Tax liens are not allowed."},
                    {"id":"no_recent_collections",
                     "fact":"guarantor.recent_collections_or_chargeoffs_years", "op":"between", "value":[3, 100],
                     "reason":"Collections/charge-offs within last 3 years are not allowed."},
                ],
                "soft_rules": [
                    {"id":"startup_fico_700", "op":"custom", "fn":"advantage_startup_override", "penalty":25,
                     "reason":"Startups require 700+ FICO and 3+ years industry experience."},
                ],
            }
        ],
    }

    apex = {
        "lender_id": "apex",
        "version": "v1",
        "programs": [
            {
                "program_id": "standard_A",
                "name": "Standard A",
                "hard_rules": [
                    {"id":"state_ex", "fact":"business.state", "op":"not_in", "value":["CA","NV","ND","VT"],
                     "reason":"State not supported."},
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in", "value":excluded_industries_generic,
                     "reason":"Industry not supported."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":5,
                     "reason":"Minimum 5 years in business required for A."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":700,
                     "reason":"Minimum FICO 700 required for A."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":660,
                     "reason":"Minimum PayNet 660 required for A."},
                ],
                "soft_rules": [
                    {"id":"no_private_party", "fact":"equipment.purchase_type", "op":"!=", "value":"private_party",
                     "penalty":15, "reason":"Private party purchases reduce fit."},
                    {"id":"equip_age_warn", "fact":"derived.equipment_age_years", "op":"<=", "value":15,
                     "penalty":10, "reason":"Equipment over 15 years reduces fit."},
                ],
            },
            {
                "program_id": "standard_B",
                "name": "Standard B",
                "hard_rules": [
                    {"id":"state_ex", "fact":"business.state", "op":"not_in", "value":["CA","NV","ND","VT"],
                     "reason":"State not supported."},
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in", "value":excluded_industries_generic,
                     "reason":"Industry not supported."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":3,
                     "reason":"Minimum 3 years in business required for B."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":680,
                     "reason":"Minimum FICO 680 required for B."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":650,
                     "reason":"Minimum PayNet 650 required for B."},
                ],
                "soft_rules": [
                    {"id":"no_private_party", "fact":"equipment.purchase_type", "op":"!=", "value":"private_party",
                     "penalty":15, "reason":"Private party purchases reduce fit."},
                ],
            },
            {
                "program_id": "standard_C",
                "name": "Standard C",
                "hard_rules": [
                    {"id":"state_ex", "fact":"business.state", "op":"not_in", "value":["CA","NV","ND","VT"],
                     "reason":"State not supported."},
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in", "value":excluded_industries_generic,
                     "reason":"Industry not supported."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":2,
                     "reason":"Minimum 2 years in business required for C."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":660,
                     "reason":"Minimum FICO 660 required for C."},
                ],
                "soft_rules": [
                    {"id":"paynet_soft", "fact":"business_credit.paynet_score", "op":">=", "value":630,
                     "penalty":10, "reason":"PayNet below 630 reduces fit."},
                ],
            },
            {
                "program_id": "a_plus",
                "name": "A+ (Prime Collateral)",
                "hard_rules": [
                    {"id":"state_ex", "fact":"business.state", "op":"not_in", "value":["CA","NV","ND","VT"],
                     "reason":"State not supported."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":720,
                     "reason":"Minimum FICO 720 required for A+."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":680,
                     "reason":"Minimum PayNet 680 required for A+."},
                    {"id":"equip_age", "fact":"derived.equipment_age_years", "op":"<=", "value":5,
                     "reason":"Collateral age must be <= 5 years for A+."},
                    {"id":"no_private_party", "fact":"equipment.purchase_type", "op":"!=", "value":"private_party",
                     "reason":"Private party purchases not allowed for A+."},
                ],
                "soft_rules": [],
            },
        ],
    }

    citizens = {
        "lender_id": "citizens",
        "version": "v1",
        "programs": [
            {
                "program_id": "ef_standard",
                "name": "Equipment Finance Standard",
                "hard_rules": [
                    {"id":"no_ca", "fact":"business.state", "op":"!=", "value":"CA",
                     "reason":"California not supported."},
                    {"id":"citizen", "fact":"guarantor.is_us_citizen", "op":"==", "value":True,
                     "reason":"US citizenship required."},
                    {"id":"bk_age", "op":"custom", "fn":"citizens_bankruptcy_ok",
                     "reason":"Bankruptcy discharge must be at least 5 years ago."},
                    {"id":"no_sale_leaseback", "fact":"equipment.purchase_type", "op":"!=", "value":"sale_leaseback",
                     "reason":"Sale-leaseback not supported."},
                    {"id":"term_table", "op":"custom", "fn":"citizens_term_allowed",
                     "reason":"Requested term not allowed given collateral age/mileage."},
                ],
                "soft_rules": [
                    {"id":"fico_soft", "fact":"guarantor.fico", "op":">=", "value":680,
                     "penalty":10, "reason":"FICO below 680 reduces fit."},
                ],
            }
        ],
    }

    stearns = {
        "lender_id": "stearns",
        "version": "v1",
        "programs": [
            {
                "program_id": "tier_1",
                "name": "Tier 1",
                "hard_rules": [
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in",
                     "value":["adult_entertainment","weapons","gambling","cannabis","oil_and_gas","gaming"],
                     "reason":"Industry not supported."},
                    {"id":"bk_7", "op":"custom", "fn":"stearns_bankruptcy_ok",
                     "reason":"No bankruptcy in last 7 years."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":740,
                     "reason":"Tier 1 requires FICO >= 740."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":5,
                     "reason":"Tier 1 requires >= 5 years in business."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":700,
                     "reason":"Tier 1 requires PayNet >= 700."},
                ],
                "soft_rules": [],
            },
            {
                "program_id": "tier_2",
                "name": "Tier 2",
                "hard_rules": [
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in",
                     "value":["adult_entertainment","weapons","gambling","cannabis","oil_and_gas","gaming"],
                     "reason":"Industry not supported."},
                    {"id":"bk_7", "op":"custom", "fn":"stearns_bankruptcy_ok",
                     "reason":"No bankruptcy in last 7 years."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":700,
                     "reason":"Tier 2 requires FICO >= 700."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":3,
                     "reason":"Tier 2 requires >= 3 years in business."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":660,
                     "reason":"Tier 2 requires PayNet >= 660."},
                ],
                "soft_rules": [],
            },
            {
                "program_id": "tier_3",
                "name": "Tier 3",
                "hard_rules": [
                    {"id":"ind_ex", "fact":"business.industry", "op":"not_in",
                     "value":["adult_entertainment","weapons","gambling","cannabis","oil_and_gas","gaming"],
                     "reason":"Industry not supported."},
                    {"id":"bk_7", "op":"custom", "fn":"stearns_bankruptcy_ok",
                     "reason":"No bankruptcy in last 7 years."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":660,
                     "reason":"Tier 3 requires FICO >= 660."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":2,
                     "reason":"Tier 3 requires >= 2 years in business."},
                ],
                "soft_rules": [
                    {"id":"paynet_soft", "fact":"business_credit.paynet_score", "op":">=", "value":620,
                     "penalty":10, "reason":"PayNet below 620 reduces fit."},
                ],
            },
        ],
    }

    falcon = {
        "lender_id": "falcon",
        "version": "v1",
        "programs": [
            {
                "program_id": "standard",
                "name": "Standard",
                "hard_rules": [
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":3,
                     "reason":"Minimum 3 years in business required."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":680,
                     "reason":"Minimum FICO 680 required."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":660,
                     "reason":"Minimum PayNet 660 required."},
                ],
                "soft_rules": [
                    {"id":"comp_credit", "fact":"business_credit.comparable_installment_percent", "op":">=", "value":70,
                     "penalty":20, "reason":"Comparable installment credit should be >= 70% of requested amount."},
                ],
            },
            {
                "program_id": "trucking",
                "name": "Trucking (A/B credits only)",
                "hard_rules": [
                    {"id":"is_trucking", "fact":"derived.is_trucking", "op":"==", "value":True,
                     "reason":"Program applies to trucking only."},
                    {"id":"fleet", "fact":"business.fleet_size", "op":">=", "value":5,
                     "reason":"Fleet size must be >= 5 for trucking program."},
                    {"id":"tib", "fact":"business.time_in_business_years", "op":">=", "value":5,
                     "reason":"Minimum 5 years in business required for trucking."},
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":700,
                     "reason":"Minimum FICO 700 required for trucking."},
                    {"id":"paynet", "fact":"business_credit.paynet_score", "op":">=", "value":680,
                     "reason":"Minimum PayNet 680 required for trucking."},
                    {"id":"equip_age", "fact":"derived.equipment_age_years", "op":"<=", "value":6,
                     "reason":"Truck age must be <= 6 years for trucking."},
                ],
                "soft_rules": [],
            },
        ],
    }

    return {
        "advantage": advantage,
        "apex": apex,
        "citizens": citizens,
        "stearns": stearns,
        "falcon": falcon,
    }
