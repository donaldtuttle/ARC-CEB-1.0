# Scoring a new case

Keep generation and judgment separate. The local controller applies the
P/M/G anchors and decision rule from the [locked scorer instructions](../locked/SCORER_INSTRUCTIONS.md).
The 24-case submission and independence attestations apply only to the
registered study. Never issue a study ballot for an individual report.

1. For a separate scorer, supply only `handoff.json` and the locked scorer
   instructions. Request a local JSON score array for this single case.
   Do not send candidate hashes, implementation notes, prior scores, fixture
   materials or answer keys. If the host cannot isolate a scorer, use a
   distinct second pass after freezing. Label it same-session scoring.
   For requests requiring independent scoring, stop at the handoff if
   isolation is unavailable.
2. The scorer reads the goal and report, then rates each frozen candidate
   once in its original order. Save `scores.json` as an array of objects
   containing exactly `candidate_id`, `P`, `M` and `G`. P/M/G are integers
   from 0 to 3. An empty set gets `[]`. Do not add defects or alter the record.
3. The controller checks the packet against the frozen record and tallies
   those scores. Run this outside the scoring context.

```sh
python3 -I -B scripts/audit.py score frozen.json packet.json scores.json > result.json
```

Discard G below 2. If none survive, report `CHAIN_COMPLETE`. Otherwise
report `NEXT_PROMPT`. Rank survivors by G, then P × M, then M, then P.
On a full tie keep every tied ID and no selected ID. Never invent a winner.
A useful next question can address the common decision without claiming
one tied candidate won. P × M is ordinal.

Missing or invalid scores mean the decision is pending. A new issue noticed
by a scorer stays outside this ballot. Treat individual audits as separate
from the [conformance study](conformance.md). Its isolated scorers receive
only the designated scorer packet and never this skill.
