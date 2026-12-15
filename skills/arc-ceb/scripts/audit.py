"""Single-record ARC-CEB adapter. Never reads trial fixtures, ballots or keys."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "locked/case.schema.json": "c9e4fe2bb10a4c426af60e0eba37f890f2de156e935b41b52a9c69b37456ddfa",
    "locked/ARC_CEB_1_0_RULES.md": "393420970b2e0085f9a02c801784deea87051814ebca606fba4e60c813cfb746",
    "locked/SCORER_INSTRUCTIONS.md": "3a41fac0a90cbe7de1cc7967f648b669d54899710773762c8dee10bcc9b71f59",
    "scripts/arc_ceb_enumerator.py": "4d45290d8281d0175b68327199c9df9d869e3dd5e0ccddc45f15e18913428809",
}
GENERATOR = "scripts/arc_ceb_enumerator.py"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_sources():
    # The reference generator uses assertions for its structural checks.
    require(__debug__, "Run without -O or PYTHONOPTIMIZE")
    for name, sha in PINS.items():
        require(digest((ROOT / name).read_bytes()) == sha, f"Pin mismatch: {name}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "scripts"))
    import arc_ceb_enumerator
    return arc_ceb_enumerator


def unique_object(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "Duplicate JSON key")
    return result


def finite_float(text):
    value = float(text)
    require(math.isfinite(value), "Non-finite numeric input")
    return value


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_float=finite_float, parse_constant=finite_float)


def string(x):
    return isinstance(x, str) and bool(x.strip())


def check_fields(r):
    """Use the locked record subschema. The outer 24-case envelope is study-only."""
    schema = read(ROOT / "locked/case.schema.json")["properties"]["control_record"]
    require(isinstance(r, dict) and set(r) == set(schema["required"]),
            "Wrong control_record fields. See locked/case.schema.json")
    for name, spec in schema["properties"].items():
        value = r[name]
        if "const" in spec:
            require(value == spec["const"], f"Wrong {name}")
        if "pattern" in spec:
            require(string(value) and re.fullmatch(spec["pattern"], value), f"Bad {name}")
        if spec.get("type") == "array":
            require(isinstance(value, list) and len(value) >= spec.get("minItems", 0), name)
            ids = [obj["id"] for obj in value]
            require(all(map(string, ids)) and len(ids) == len(set(ids)), f"Bad IDs in {name}")
    require(string(r["case_id"]) and not r["case_id"].startswith("ARC24-"),
            "Use a local case ID, outside the registered suite")
    require(string(r["goal"]["id"]) and string(r["goal"]["text"]), "Missing goal")
    require(string(r["headline_claim_id"]), "Missing headline")
    require(r["decision_claim_id"] is None or string(r["decision_claim_id"]), "Bad decision")
    scopes = {s["id"] for s in r["scopes"]}
    # For a local audit require explicit dimensions. null records unknowns.
    for scope in r["scopes"]:
        for dim in ("observer_class", "model", "task", "population", "time"):
            require(dim in scope and (scope[dim] is None or string(scope[dim])),
                    f"Scope {scope['id']} must specify {dim} or null")
    for evidence in r["evidence"]:
        require(evidence["scope_id"] in scopes, "Unknown evidence scope")
    for test in r["tests"]:
        require(isinstance(test.get("targets", []), list) and
                all(map(string, test.get("targets", []))), "Bad test targets")
    for claim in r["claims"]:
        require(string(claim["text"]) and isinstance(claim["depends_on"], list), "Bad claim")
        for key in ("depends_on", "term_ids", "evidence_ids", "alternative_claim_ids"):
            ids = claim.get(key, [])
            require(isinstance(ids, list) and all(map(string, ids)), f"Bad {key}")
        tid = claim.get("discriminator_test_id")
        for test in r["tests"]:
            if tid == test["id"]:
                require(test.get("status") in ("unrun", "passed", "failed"),
                        f"Unknown status for discriminator {tid}")


def prepare(case, generator, draft=False):
    fields = {"answer_text", "control_record"}
    if not draft:
        fields.add("record_hash")
    require(isinstance(case, dict) and set(case) == fields, "Wrong case envelope")
    answer, r = case["answer_text"], case["control_record"]
    require(string(answer), "Empty answer_text")
    if draft:
        r.setdefault("answer_sha256", digest(answer.encode("utf-8")))
    check_fields(r)
    for c in r["claims"]:
        text = c["text"]
        if draft and "answer_span" not in c:
            start = answer.find(text)
            require(start >= 0 and answer.rfind(text) == start,
                    f"Provide an unambiguous exact quote or explicit answer_span for {c['id']}")
            c["answer_span"] = [start, start + len(text)]
        span = c["answer_span"]
        require(isinstance(span, list) and len(span) == 2 and all(type(i) is int for i in span)
                and 0 <= span[0] < span[1] <= len(answer), "Invalid answer_span")
    generator.validate_record(r, answer)
    record_hash = digest(generator.cjson(r))
    if draft:
        case["record_hash"] = record_hash
    require(case["record_hash"] == record_hash, "Record changed after freeze")
    return case


def enumerate_case(case, generator):
    r = case["control_record"]
    candidates = generator.enumerate_residuals(case)
    return dict(protocol=r["record_version"], case_id=r["case_id"],
                generator_version="sha256:" + PINS[GENERATOR], record_hash=case["record_hash"],
                candidates=candidates, candidate_set_hash=generator.candidate_set_hash(candidates),
                out_of_boundary=[])


def apply_scores(packet, scores):
    """Apply the locked decision and tie rules to separately supplied judgments."""
    ids = [c["candidate_id"] for c in packet["candidates"]]
    require(isinstance(scores, list) and [s["candidate_id"] for s in scores] == ids,
            "Score each frozen candidate once in the original order")
    ranks = {}
    for row in scores:
        require(set(row) == {"candidate_id", "P", "M", "G"}, "Wrong score fields")
        p, m, g = (row[k] for k in ("P", "M", "G"))
        require(all(type(x) is int and 0 <= x <= 3 for x in (p, m, g)), "Use integers 0–3")
        if g >= 2:
            ranks[row["candidate_id"]] = (g, p * m, m, p)
    best = max(ranks.values(), default=None)
    winners = sorted(cid for cid, rank in ranks.items() if rank == best)
    return dict(case_id=packet["case_id"], record_hash=packet["record_hash"],
                candidate_set_hash=packet["candidate_set_hash"], candidate_scores=scores,
                terminal_action="NEXT_PROMPT" if winners else "CHAIN_COMPLETE",
                selected_candidate_id=winners[0] if len(winners) == 1 else None,
                selection_tie_ids=winners if len(winners) > 1 else [])


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    for stage in ("freeze", "enumerate", "handoff", "score"):
        cmd = commands.add_parser(stage)
        cmd.add_argument("case", help="draft JSON for freeze, otherwise frozen JSON")
        if stage in ("handoff", "score"):
            cmd.add_argument("packet")
        if stage == "score":
            cmd.add_argument("scores")
    args = parser.parse_args()
    gen = load_sources()
    case = prepare(read(args.case), gen, draft=args.stage == "freeze")
    if args.stage == "freeze":
        return case
    packet = enumerate_case(case, gen)
    if args.stage == "enumerate":
        return packet
    # Controller-side replay guards against altered inputs. Never ask the scorer
    # to enumerate or give it the suite, implementation, hash or another ballot.
    require(gen.cjson(read(args.packet)) == gen.cjson(packet), "Frozen candidate set mismatch")
    if args.stage == "handoff":
        r = case["control_record"]
        return dict(case_id=r["case_id"], goal=r["goal"], answer_text=case["answer_text"],
                    claims=r["claims"], headline_claim_id=r["headline_claim_id"],
                    decision_claim_id=r["decision_claim_id"], candidates=packet["candidates"])
    return apply_scores(packet, read(args.scores))


if __name__ == "__main__":
    try:
        data = json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        sys.stdout.buffer.write(data.encode("utf-8") + b"\n")
    except (AssertionError, ValueError, OSError, KeyError, IndexError, TypeError, AttributeError) as exc:
        sys.exit(f"ARC-CEB aborted: {str(exc) or 'structural validation failed'}")
