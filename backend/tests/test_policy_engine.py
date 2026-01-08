from app.policy_engine import evaluate_policy

def test_basic_thresholds():
    policy = {
        "programs": [
            {
                "program_id": "p1",
                "name": "P1",
                "hard_rules": [
                    {"id":"fico", "fact":"guarantor.fico", "op":">=", "value":700, "reason":"FICO>=700"},
                ],
                "soft_rules": [
                    {"id":"paynet_soft", "fact":"business_credit.paynet_score", "op":">=", "value":650,
                     "penalty":10, "reason":"PayNet>=650"},
                ]
            }
        ]
    }

    features_ok = {"guarantor":{"fico":720}, "business_credit":{"paynet_score":640}}
    res = evaluate_policy(policy, features_ok, custom_registry={})
    assert res["eligible"] is True
    assert res["fit_score"] == 90

    features_bad = {"guarantor":{"fico":650}, "business_credit":{"paynet_score":700}}
    res2 = evaluate_policy(policy, features_bad, custom_registry={})
    assert res2["eligible"] is False
    assert res2["fit_score"] == 0
    assert len(res2["rejection_reasons"]) >= 1
