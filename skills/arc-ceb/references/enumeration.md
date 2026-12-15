# Run one audit

Use Python 3.9+ with the standard library. Locate [audit.py](../scripts/audit.py)
relative to this skill. Work in a separate, empty directory per case. Use
an absolute path for the runner if the skill directory is read-only.
Use UTF-8 files and keep intermediate files private to the user's task.

## Controller and enumerator pass

1. Read [control-record.md](control-record.md) and prepare `draft.json`.
   Use a neutral local case ID outside the reserved `ARC24-` namespace.
2. Run each command in order. Stop on any nonzero exit. The examples assume
   the working directory is the skill folder. Adjust the runner path if needed.

```sh
python3 -I -B scripts/audit.py freeze draft.json > frozen.json
python3 -I -B scripts/audit.py enumerate frozen.json > packet.json
python3 -I -B scripts/audit.py handoff frozen.json packet.json > handoff.json
```

3. Preserve `frozen.json` and `packet.json`. Read the emitted candidates and
   map their target IDs to the exact claims. Report failed input checks as
   invalid records. Never interpret a failed call as a stop or a clean case.
4. Stop here for enumeration-only requests. For a requested decision, follow
   the separate [scoring pass](scoring.md). Keep judgments out of enumeration.

## Reproducibility

The runner verifies all four source pins before use, including the
[reference implementation](../scripts/arc_ceb_enumerator.py). It calls
`validate_record`, `enumerate_residuals` and `candidate_set_hash` directly.
It preserves the reference candidate fields, order and statement templates.
See [sections 12–15](../locked/ARC_CEB_1_0_RULES.md) for their definitions.

The answer hash covers the original UTF-8 text. The local record hash
covers the reference canonical JSON of the control record. The candidate
hash covers only the canonical ordered candidate array. The generator
identifier is the SHA-256 of the original Python file. Record hashes bind
a particular mapping. A matching candidate hash alone cannot prove the
input was identical. Store both hashes separately for comparisons.

The controller replays the frozen enumeration before handoff and before tally.
A scorer only needs the handoff and anchors. Any observations outside the
closed boundary stay separate and cannot change the candidate set.
