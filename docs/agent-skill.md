# Run a single ARC-CEB audit

Use the [portable folder](../skills/arc-ceb/) in a Python-capable host such as Claude with code execution enabled. The [root contract](../AGENT_CONTRACT.md) uses repository paths. The [portable copy](../skills/arc-ceb/SKILL.md) uses the installed paths.

## What is automated

The assistant maps source prose to a typed draft. An author can inspect the claims, evidence and scope choices before freezing. The reference generator computes the same candidate array for the same accepted record. The human or model scorer judges P, M and G. The runner verifies the inputs and tallies the scores. Neither the mapping nor the ratings become objective by hashing them.

A numerical check needs its own evidence. For instance, R7 can compare registered intervals but does not calculate an unregistered ratio. Check the underlying arithmetic separately. Report the difference between the observed facts and the structural findings.

## Walkthrough

From the repository root, save the example JSON from the [control record guide](../skills/arc-ceb/references/control-record.md#draft-format) as `draft.json` in a private work directory. The following commands use a POSIX shell in that directory. Set `runner` to the actual file, or invoke it directly with Python 3.9+ on Windows. Use UTF-8 for file redirection.

```sh
runner=/path/to/skills/arc-ceb/scripts/audit.py
python3 -I -B "$runner" freeze draft.json > frozen.json
python3 -I -B "$runner" enumerate frozen.json > packet.json
python3 -I -B "$runner" handoff frozen.json packet.json > handoff.json
```

Inspect the results after each step. Stop on any error. In this example the stated observation has no detected defects. With an empty candidate list, the corresponding score array is empty.

```sh
printf '[]\n' > scores.json
python3 -I -B "$runner" score frozen.json packet.json scores.json > result.json
```

The example returns `CHAIN_COMPLETE`. With findings, give only the handoff and [scorer instructions](../skills/arc-ceb/locked/SCORER_INSTRUCTIONS.md) to a separate scorer. Supply one row per candidate, e.g. `[{"candidate_id":"R1-C1","P":2,"M":2,"G":2}]` when that is the only candidate and those are the scorer's judgments. See [scoring](../skills/arc-ceb/references/scoring.md) for ties and isolation. A missing score or a changed packet aborts the tally.

## Source and limits

The following files are unmodified copies from [the locked release](https://github.com/donaldtuttle/ARC-CEB-1.0/releases/tag/v1.0-LOCKED_NOT_EXECUTED). The [builder](../scripts/build_claude_skill.py) and [runner](../skills/arc-ceb/scripts/audit.py) check the original file digests. The source archives and lock record retain their [published pins](../release/HASHES.md).

| Original member | Bundled copy |
|---|---|
| Suite `schemas/case.schema.json` | [Case schema](../skills/arc-ceb/locked/case.schema.json) |
| Suite `docs/ARC_CEB_1_0_RULES.md` | [Rules and templates](../skills/arc-ceb/locked/ARC_CEB_1_0_RULES.md) |
| Suite `src/arc_ceb_enumerator.py` | [Reference generator](../skills/arc-ceb/scripts/arc_ceb_enumerator.py) |
| Scorer packet `SCORER_INSTRUCTIONS.md` | [Anchors and decision rules](../skills/arc-ceb/locked/SCORER_INSTRUCTIONS.md) |

The new local adapter uses the schema's control-record portion, the release validator inside the enumerator and extra checks for local input quality. It does not manufacture trial IDs, expected answers or a fatality key. It cannot validate whether an author chose the correct dependencies. For reproducibility, keep the frozen input alongside the packet, scores and result. Compare hashes against a separately saved receipt.

## Research boundary

The skill contains no trial fixtures or answer keys. A single case cannot establish conformance. Keep the registered study's scorer packet isolated from this skill, all implementation materials and other scorers. No study thresholds, fixtures, tagged files or published hashes change with the packaging. QOFT canonical weight remains none.
