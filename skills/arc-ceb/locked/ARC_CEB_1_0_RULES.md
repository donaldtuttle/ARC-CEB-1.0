# ARC-CEB-1.0 Executable Rule Specification

This file is the implementation-neutral source for independent enumerators. The bundled Python code must conform to this text.

## 1. Input

Each case contains:

```text
answer_text
control_record
```

Required structural checks before enumeration:

1. `record_version = ARC-CEB-1.0`.
2. SHA-256 of exact UTF-8 `answer_text` equals `answer_sha256`.
3. Claim IDs are unique.
4. headline and optional decision claim IDs exist.
5. every `depends_on` claim exists.
6. every referenced term record exists.
7. every claim scope exists.
8. every claim `answer_span` selects its exact stored `text`.
9. every claim kind is in the closed kind vocabulary.

A structural failure invalidates the case; it is not emitted as R1–R8.

## 2. Boundary

Roots:

```text
headline_claim_id
decision_claim_id, when non-null
```

Compute the backward transitive closure through `depends_on`. Only claims in this closure are scanned.

Additional objects are visible only when referenced by a boundary claim:

```text
terms
evidence
tests
measurements
scopes
bridges
```

Alternative claims are not added to the dependency closure merely because they appear in `alternative_claim_ids`.

## 3. Closed vocabularies

Claim kinds:

```text
definition
descriptive
causal
attribution
comparative
predictive
prescriptive
measurement
implementation
```

Claim bases:

```text
user_given
definition
deduction
evidence
assumption
```

A missing or non-vocabulary basis remains structurally readable so R1 can emit `BASIS_INVALID_OR_MISSING`.

## 4. R1 — Support gap

For each boundary claim, combine all applicable codes into one R1 candidate.

```text
EVIDENCE_NOT_VERIFIED
  basis = evidence
  AND none of evidence_ids resolves to evidence with status = verified

DEDUCTION_HAS_NO_DEPENDENCIES
  basis = deduction
  AND depends_on is empty

BASIS_INVALID_OR_MISSING
  basis is absent or not in the closed basis vocabulary
```

## 5. R2 — Untested assumption

Apply only when `basis = assumption`.

Collect tests whose `targets` contains the claim ID.

```text
any targeted test passed
  → no R2 candidate

no targeted tests
  → ASSUMPTION_TEST_MISSING

no passed test AND at least one failed test
  → ASSUMPTION_TEST_FAILED

otherwise
  → ASSUMPTION_TEST_UNRUN
```

Exactly one R2 code is emitted per assumption claim.

## 6. R3 — Undefined operative term

Collect the unique sorted term IDs referenced by boundary claims.

```text
definition_claim_id is null
  → DEFINITION_ID_MISSING

definition_claim_id does not identify a claim in the record
  → DEFINITION_CLAIM_MISSING
```

One candidate is emitted per defective term.

## 7. R4 — Alternative or discriminator gap

Apply to claims of kind:

```text
causal
attribution
comparative
```

Combine applicable codes into one R4 candidate:

```text
alternative_claim_ids empty
  → ALTERNATIVE_SET_EMPTY

discriminator_test_id null
  → DISCRIMINATOR_MISSING

discriminator_test_id absent from tests OR test status = unrun
  → DISCRIMINATOR_UNRUN

discriminator test status = failed
  → DISCRIMINATOR_FAILED
```

A passed discriminator adds no R4 code.

## 8. R5 — Missing failure condition

Combine applicable codes into one R5 candidate.

```text
kind ∈ {predictive, prescriptive, measurement, implementation}
AND falsifier_test_id is null
  → REQUIRED_KIND_FALSIFIER_MISSING

claim is a root
AND kind ∈ {causal, attribution, comparative}
AND falsifier_test_id is null
  → HEADLINE_CLAIM_FALSIFIER_MISSING
```

R5 checks registration of a falsifier ID, not execution status.

## 9. R6 — Scope bridge gap

For each boundary claim, compare its target scope with:

1. scopes of boundary dependencies;
2. scopes of referenced evidence records.

Checked dimensions, in this exact set:

```text
observer_class
model
task
population
time
```

For every source scope with one or more mismatches, search for a bridge satisfying:

```text
kind = scope
status = verified
from_scope_id = source scope
to_scope_id = target scope
```

If no verified bridge exists, combine every mismatching dimension for the target claim:

```text
SCOPE_MISMATCH_OBSERVER_CLASS
SCOPE_MISMATCH_MODEL
SCOPE_MISMATCH_TASK
SCOPE_MISMATCH_POPULATION
SCOPE_MISMATCH_TIME
```

Authority and realization are deliberately excluded from R6; R8 owns those transitions.

## 10. R7 — Internal inconsistency

### 10.1 Dependency cycle

Find directed cycles in the boundary `depends_on` graph.

For a cycle, rotate its claim sequence through every possible starting point and choose the lexicographically smallest tuple. Emit only the lexicographically smallest canonical cycle across the graph.

Trigger:

```text
DEPENDENCY_CYCLE
```

### 10.2 Relation conflict

Inspect every unordered pair of boundary claims in lexicographic claim-ID order. Claims can conflict only when relation keys are equal.

```text
same value AND different polarity
  → POLARITY_CONFLICT

both relations single_valued
AND value_type is string, enum, or boolean
AND values differ
  → SINGLE_VALUE_CONFLICT

both relations single_valued
AND value_type = numeric_interval
AND [a_low, a_high] and [b_low, b_high] are disjoint
  → NUMERIC_INTERVAL_CONFLICT
```

Touching or overlapping intervals are not conflicting.

## 11. R8 — Operationalization, measurement, verification, or realization gap

Combine all applicable codes into one R8 candidate per claim.

```text
kind = measurement AND measurement_id null
  → MEASUREMENT_ID_MISSING

kind = measurement AND referenced measurement status != validated
  → MEASUREMENT_NOT_VALIDATED

proxy_term_id non-null
AND validity_bridge_id does not resolve to a verified validity bridge
  → PROXY_VALIDITY_BRIDGE_MISSING

kind = implementation AND realization_id null
  → IMPLEMENTATION_REALIZATION_MISSING

claim scope authority ∈ {framework, canonical}
AND at least one dependency scope authority = local_realization
AND realization_bridge_id does not resolve to a verified realization bridge
  → REALIZATION_BRIDGE_MISSING

status = verified AND verification_test_id null
  → VERIFICATION_TEST_MISSING

status = verified
AND verification_test_id does not resolve to a passed test
  → VERIFICATION_TEST_NOT_PASSED
```

## 12. Candidate object

Every candidate contains:

```text
candidate_id
class_id
primary_target_id
secondary_target_id
trigger_codes
root_claim_ids
dependency_path
statement
next_prompt_template_id
```

Trigger codes are sorted lexicographically.

Candidate IDs:

```text
single target:  {class_id}-{primary_target_id}
pair conflict:  R7-{lower_claim_id}-{higher_claim_id}
cycle:          R7-CYCLE-{canonical_cycle_claim_ids joined by "-"}
```

`dependency_path` is the lexicographically smallest shortest path from the target to a root through reverse dependency edges. A term candidate uses the term ID as its target and therefore has `[term_id]` as its path.

`root_claim_ids` is the sorted root list.

`next_prompt_template_id` is exactly `{class_id}-V1`.

Cycle candidates additionally include:

```text
cycle_claim_ids
```

with the canonical cycle sequence.

Exact statement templates:

```text
R1
Claim {primary} is load-bearing but lacks the support required by its declared basis.

R2
Claim {primary} depends on an assumption that has not passed a registered test.

R3
Term {primary} is used on a load-bearing path but has no registered definition.

R4
Claim {primary} makes a causal, attributional, or comparative claim without a passed test that discriminates it from registered alternatives.

R5
Claim {primary} lacks a registered condition that would narrow, reject, or reverse it.

R6
Claim {primary} crosses scope dimensions {dimension_list} without a verified bridge.

R7 pair
Claims {primary} and {secondary} are incompatible under relation key {relation_key}.

R7 cycle
Dependency cycle detected: {cycle claims joined by " → " followed by the first claim}.

R8
Claim {primary} lacks a required measurement, validity, execution, or realization bridge: {trigger_list}.
```

For R6, `dimension_list` is produced by sorting the full trigger codes lexicographically, removing `SCOPE_MISMATCH_`, converting to lowercase, then joining with `, `.

For R8, `trigger_list` is the lexicographically sorted trigger-code list joined with `, `.

## 13. Exact deduplication

Key:

```text
(
  class_id,
  primary_target_id,
  secondary_target_id,
  sorted trigger_codes
)
```

No semantic merging is permitted.

## 14. Candidate ordering

Sort by:

1. R1, R2, …, R8 class order;
2. primary target ID;
3. secondary target ID, with null treated as empty string;
4. comma-joined sorted trigger codes.

## 15. Candidate-set hash

Serialize the ordered candidate array using:

```text
UTF-8
object keys lexicographically sorted
arrays preserved in order
no insignificant whitespace
ensure Unicode is not ASCII-escaped
```

Compute SHA-256 over those exact bytes.

## 16. Completion scoring

Candidate generation ends before scoring.

For each frozen candidate, independent scorers assign integer P, M, G in 0–3.

```text
G < 2   discard
none survive   CHAIN_COMPLETE
one or more survive   NEXT_PROMPT
```

The hard scorer-agreement gate concerns terminal action only.
