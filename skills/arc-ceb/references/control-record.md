# Frozen ARC Control Record

For a new report use the `properties.control_record` object inside the
[original case schema](../locked/case.schema.json). The surrounding study
envelope (category, fatality key and ARC24 ID) belongs to the locked suite.
Never assign those fields to new work.

The schema specifies containers. The [executable rules](../locked/ARC_CEB_1_0_RULES.md)
and [reference enumerator](../scripts/arc_ceb_enumerator.py) specify the
nested semantics. The [single-case adapter](../scripts/audit.py) adds
file handling, hash checks and explicit scope dimensions for local audits.
These local input conventions do not change the study protocol.

## Invariants

- Use the exact supplied text under review. For a report with a quoted claim
  and data in the surrounding prompt, preserve the entire prompt as
  `answer_text`, including the question. Extract claims only from assertions.
- Copy a unique contiguous substring for each claim. If a substring repeats,
  supply `answer_span: [start, end]` using Python Unicode character offsets,
  zero-based with end excluded. The reference validator checks the exact
  slice. The SHA-256 of the complete text uses its original UTF-8 bytes.
- Record what the source actually claims. A stated observation can be
  `user_given`. A conclusion based on observations can be a `deduction`
  with dependencies. A claim relying on evidence can use `evidence` and
  cited evidence IDs. Never treat an asserted conclusion as a verified fact.
- Use only registered alternatives, tests and evidence. A later calculation,
  suggested experiment or interpretation belongs in the report, outside
  the source record. Never add a new claim to provoke a trigger.
- Separate the recommendation from its factual basis. Make source and target
  populations explicit if findings are extended to a different group.
  Use null for unknown dimensions. A difference involving unknowns needs
  human interpretation. Do not fill in missing details to eliminate a gap.
- The assistant chooses the mapping from prose. State consequential choices
  and preserve the draft. Repeatability begins with the frozen record.

## Boundary roots

Start with `headline_claim_id` and `decision_claim_id` when non-null.
Follow `depends_on` recursively. Only the resulting claims and their linked
objects enter the boundary. An alternative alone does not add a dependency.

## Draft format

Write one UTF-8 JSON object. Use this minimal example to check the format.

```json
{
  "answer_text": "The label is blue.",
  "control_record": {
    "record_version": "ARC-CEB-1.0",
    "case_id": "LOCAL-01",
    "goal": {"id": "G1", "text": "Identify the stated label color."},
    "headline_claim_id": "C1",
    "decision_claim_id": null,
    "claims": [
      {"id":"C1","text":"The label is blue.","kind":"descriptive",
       "basis":"user_given","depends_on":[],"scope_id":"S1"}
    ],
    "scopes": [
      {"id":"S1","observer_class":null,"model":null,"task":"inspect color",
       "population":"this label","time":null}
    ],
    "terms": [], "evidence": [], "tests": [], "measurements": [], "bridges": []
  }
}
```

Use unique string IDs in each list. Supply all lists even when empty.
The local freeze step fills missing `answer_sha256` and unambiguous
`answer_span` values. Supplied hashes and spans must match. If you change
the source or mapping, make a new draft and retain the old hash.

## Field guide

Read sections 1–11 of the executable rules before mapping unfamiliar cases.

- Claim kinds are `definition`, `descriptive`, `causal`, `attribution`,
  `comparative`, `predictive`, `prescriptive`, `measurement` and `implementation`.
  Bases are `user_given`, `definition`, `deduction`, `evidence` and `assumption`.
  A missing or invalid basis is an R1 finding.
- `depends_on` contains claim IDs. `term_ids` refer to terms with an optional
  `definition_claim_id`. `evidence_ids` refer to evidence with `scope_id`
  and `status`. Only `verified` counts as verified.
- A test can have `targets` and `status` (`passed`, `failed` or `unrun`).
  Claims can reference `alternative_claim_ids`, `discriminator_test_id`,
  `falsifier_test_id` or `verification_test_id`. Missing values can be
  significant. Do not infer a pass from silence.
- Scopes use the five dimensions in the example and optional `authority`.
  A verified scope bridge uses `kind: scope`, `status: verified`,
  `from_scope_id` and `to_scope_id`.
- For comparable registered values, `relation` holds `key`, `polarity`,
  `single_valued`, `value_type` and `value`. An arithmetic contradiction
  does not automatically create an R7 pair.
- For R8, see `measurement_id`, measurement status `validated`,
  `proxy_term_id`, `validity_bridge_id`, `realization_id`,
  `realization_bridge_id` and claim status `verified` in the rules.
