package gateway_test

import data.gateway

base := {"who": {"agent": {"id":"agent", "scopes":["email_customers"]}, "org":{"id":"org"}},
         "what": {"tool":"email_customers", "action":"send"},
         "context":{"risk_level":"low","data_labels":["internal"]}}

test_scoped_read {
    gateway.decision == "allowed" with input as base
}

test_unscoped_low_risk {
    gateway.decision == "denied" with input as base with input.who.agent.scopes as []
}

test_high_risk {
    gateway.decision == "require_approval" with input as base with input.context.risk_level as "high"
}

test_deny_precedes_approval {
    gateway.decision == "denied" with input as base with input.context.risk_level as "high" with input.who.agent.scopes as []
}

test_knowledge_grant_required {
    gateway.decision == "denied" with input as base with input.on_what.resource_type as "knowledge_item"
}
