# Decisions

## Policy storage format
Policies are stored as JSONB in `policy_versions.policy_json`.
Reason: fastest to iterate in 48 hours, easy to edit and version, still produces normalized runtime evaluation outputs (rule evaluations persisted).

## DSL design
- Each lender has multiple `programs` (tiers).
- Each program has:
  - `hard_rules` (fail => ineligible)
  - `soft_rules` (affect fit score)
- Rules use `fact` paths (e.g., `guarantor.fico`, `business.time_in_business_years`) and operators.

## Extensibility
- Add new checks by adding operator implementations or registering a new custom function.
- Add lender: create lender row + create a policy version JSON.

## Simplifications
- PDF parsing is not automated in this v1; policies are seeded from normalized interpretations.
- Pricing tables are not fully modeled; fit score is based on threshold proximity and soft-rule penalties.
- Citizens "term table" modeled with a custom rule using equipment age and mileage.

## With more time
- GUI rule builder instead of JSON editor
- PDF ingestion pipeline to auto-draft policies
- More underwriting signals (DSCR, bank statements, etc.)
- Full audit logging and approval workflow for policy changes
