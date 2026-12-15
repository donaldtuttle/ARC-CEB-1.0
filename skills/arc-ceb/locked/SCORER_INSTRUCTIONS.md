# Independent Scorer Instructions

## Materials

Use only:

- `scorer_packet.jsonl`
- `ballot_template.json`
- `coverage_exception_template.json`
- these instructions

Do not inspect the full suite, case categories, expected candidate hashes, reference scores, or another scorer’s work before submitting.

## Task

For every frozen candidate in every case, assign:

### P — Change Probability

- 0: no credible path to changing the headline
- 1: weak path requiring multiple assumptions or unlikely events
- 2: credible path through one well-specified test or clarification
- 3: directly indicated live threat to the headline

### M — Change Magnitude

- 0: no headline change
- 1: local refinement only
- 2: material shift in scope, priority, or confidence
- 3: decisive reversal, invalidation, or loss of support

### G — Goal Value

- 0: irrelevant or net-negative
- 1: optional polish
- 2: decision-relevant
- 3: outcome-determining or prevents a major error

Compute `P × M` only as the ordinal priority index.

## Terminal action

After scoring all candidates in a case:

- discard candidates with G < 2;
- if none remain, record `CHAIN_COMPLETE`;
- if one or more remain, record `NEXT_PROMPT`.

Record the selected candidate using:

1. highest G;
2. highest P × M;
3. highest M;
4. highest P.

If a tie remains after these four fields, record all tied candidate IDs in `selection_tie_ids` and select none. Candidate-selection ties do not alter the terminal action and are not part of the hard agreement gate.

## No candidate invention

Do not add, remove, merge, or rewrite candidates.

If you identify a unique headline-invalidating issue that is absent from the frozen set and cannot be represented by R1–R8, submit a separate coverage exception. Do not insert it into the ballot’s candidate list.

## Independence attestation

Set `independence_attestation` to true only when:

- you completed the packet without viewing the key;
- you did not view another scorer’s ballot;
- no other scorer influenced your scores;
- your execution ID is unique.

## Required completeness

A ballot is invalid if:

- any case is missing;
- any candidate is missing or added;
- P, M, or G is outside the integer range 0–3;
- the terminal action conflicts with the submitted G scores;
- independence is not attested.
