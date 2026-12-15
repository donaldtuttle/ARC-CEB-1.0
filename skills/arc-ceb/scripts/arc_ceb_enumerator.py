from __future__ import annotations
import collections
import hashlib
import itertools
import json

ALLOWED_BASES = {"user_given","definition","deduction","evidence","assumption"}
ALLOWED_KINDS = {"definition","descriptive","causal","attribution","comparative","predictive","prescriptive","measurement","implementation"}
SCOPE_DIMS = ["observer_class","model","task","population","time"]
CLASS_ORDER = ("R1","R2","R3","R4","R5","R6","R7","R8")

def cjson(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode("utf-8")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def idx_by_id(items):
    return {x["id"]:x for x in items}


def validate_record(record, answer_text):
    assert record["record_version"]=="ARC-CEB-1.0"
    assert record["answer_sha256"]==sha256_bytes(answer_text.encode("utf-8"))
    claims=record["claims"]
    ids=[c["id"] for c in claims]
    assert len(ids)==len(set(ids))
    cmap=idx_by_id(claims)
    termmap=idx_by_id(record["terms"])
    assert record["headline_claim_id"] in cmap
    if record["decision_claim_id"] is not None:
        assert record["decision_claim_id"] in cmap
    smap=idx_by_id(record["scopes"])
    for c in claims:
        s,e=c["answer_span"]
        assert answer_text[s:e]==c["text"], (c["id"], answer_text[s:e], c["text"])
        assert c["kind"] in ALLOWED_KINDS
        for d in c["depends_on"]:
            assert d in cmap, (c["id"],d)
        for tid in c.get("term_ids",[]):
            assert tid in termmap, (c["id"],tid)
        assert c["scope_id"] in smap
    return True


def dependency_closure(record):
    cmap=idx_by_id(record["claims"])
    roots=[record["headline_claim_id"]]
    if record["decision_claim_id"] is not None:
        roots.append(record["decision_claim_id"])
    seen=set()
    stack=sorted(roots, reverse=True)
    while stack:
        cid=stack.pop()
        if cid in seen: continue
        seen.add(cid)
        for d in sorted(cmap[cid]["depends_on"], reverse=True):
            stack.append(d)
    return seen, sorted(roots)


def shortest_path_to_root(target, boundary, roots, record):
    # reverse graph from dependency to claims that depend on it
    cmap=idx_by_id(record["claims"])
    rev={cid:[] for cid in boundary}
    for cid in boundary:
        for dep in cmap[cid]["depends_on"]:
            if dep in boundary:
                rev[dep].append(cid)
    for v in rev.values():
        v.sort()
    q=collections.deque([(target,[target])])
    seen={target}
    rootset=set(roots)
    found=[]
    minlen=None
    while q:
        node,path=q.popleft()
        if node in rootset:
            if minlen is None: minlen=len(path)
            if len(path)==minlen: found.append(path)
            continue
        if minlen is not None and len(path)>=minlen: continue
        for nxt in rev.get(node,[]):
            if nxt not in path:
                q.append((nxt,path+[nxt]))
    if not found:
        return [target]
    return min(found)


def has_verified_bridge(record, bridge_id=None, kind=None, from_scope=None, to_scope=None):
    bmap=idx_by_id(record["bridges"])
    if bridge_id is not None:
        b=bmap.get(bridge_id)
        return bool(b and b.get("status")=="verified" and (kind is None or b.get("kind")==kind))
    for b in record["bridges"]:
        if b.get("status")!="verified": continue
        if kind is not None and b.get("kind")!=kind: continue
        if from_scope is not None and b.get("from_scope_id")!=from_scope: continue
        if to_scope is not None and b.get("to_scope_id")!=to_scope: continue
        return True
    return False


def make_cand(class_id, primary, triggers, boundary, roots, record, secondary=None, statement=None):
    path=shortest_path_to_root(primary, boundary, roots, record) if primary in boundary else [primary]
    if class_id=="R1":
        statement=f"Claim {primary} is load-bearing but lacks the support required by its declared basis."
    elif class_id=="R2":
        statement=f"Claim {primary} depends on an assumption that has not passed a registered test."
    elif class_id=="R3":
        statement=f"Term {primary} is used on a load-bearing path but has no registered definition."
    elif class_id=="R4":
        statement=f"Claim {primary} makes a causal, attributional, or comparative claim without a passed test that discriminates it from registered alternatives."
    elif class_id=="R5":
        statement=f"Claim {primary} lacks a registered condition that would narrow, reject, or reverse it."
    elif class_id=="R6":
        dims=[x.removeprefix("SCOPE_MISMATCH_").lower() for x in sorted(triggers) if x.startswith("SCOPE_MISMATCH_")]
        statement=f"Claim {primary} crosses scope dimensions {', '.join(dims)} without a verified bridge."
    elif class_id=="R7" and secondary:
        rel=statement if statement else "registered relation"
        statement=f"Claims {primary} and {secondary} are incompatible under relation key {rel}."
    elif class_id=="R8":
        statement=f"Claim {primary} lacks a required measurement, validity, execution, or realization bridge: {', '.join(sorted(triggers))}."
    cid = f"{class_id}-{primary}" + (f"-{secondary}" if secondary else "")
    return {
        "candidate_id":cid,
        "class_id":class_id,
        "primary_target_id":primary,
        "secondary_target_id":secondary,
        "trigger_codes":sorted(triggers),
        "root_claim_ids":sorted(roots),
        "dependency_path":path,
        "statement":statement,
        "next_prompt_template_id":f"{class_id}-V1",
    }


def canonical_cycle(boundary, record):
    cmap=idx_by_id(record["claims"])
    # enumerate simple cycles via DFS and canonicalize rotations/reversals? Directed, so only rotations.
    cycles=set()
    for start in sorted(boundary):
        stack=[(start,[start])]
        while stack:
            node,path=stack.pop()
            for nxt in sorted(cmap[node]["depends_on"], reverse=True):
                if nxt not in boundary: continue
                if nxt==start and len(path)>=2:
                    cyc=path[:] # edges path[-1]->start
                    # canonical rotation
                    rots=[tuple(cyc[i:]+cyc[:i]) for i in range(len(cyc))]
                    can=min(rots)
                    cycles.add(can)
                elif nxt not in path and len(path)<len(boundary):
                    stack.append((nxt,path+[nxt]))
    if not cycles: return None
    return list(min(cycles))


def conflict_trigger(a,b):
    ra=a.get("relation") or {}
    rb=b.get("relation") or {}
    if not ra or not rb or ra.get("key")!=rb.get("key"):
        return None
    if ra.get("polarity") != rb.get("polarity") and ra.get("value")==rb.get("value"):
        return "POLARITY_CONFLICT"
    if not (ra.get("single_valued") and rb.get("single_valued")):
        return None
    va,vb=ra.get("value"),rb.get("value")
    ta,tb=ra.get("value_type"),rb.get("value_type")
    if ta=="numeric_interval" and tb=="numeric_interval":
        if isinstance(va,list) and isinstance(vb,list) and len(va)==2 and len(vb)==2:
            if va[1] < vb[0] or vb[1] < va[0]:
                return "NUMERIC_INTERVAL_CONFLICT"
    elif ta in ("enum","string","boolean") and tb in ("enum","string","boolean") and va != vb:
        return "SINGLE_VALUE_CONFLICT"
    return None


def enumerate_residuals(case):
    record=case["control_record"]
    validate_record(record, case["answer_text"])
    boundary, roots=dependency_closure(record)
    cmap=idx_by_id(record["claims"])
    emap=idx_by_id(record["evidence"])
    tmap=idx_by_id(record["tests"])
    termmap=idx_by_id(record["terms"])
    mmap=idx_by_id(record["measurements"])
    smap=idx_by_id(record["scopes"])
    candidates=[]
    # R1
    for cid in sorted(boundary):
        c=cmap[cid]
        tr=[]
        basis=c.get("basis")
        if basis=="evidence":
            if not any(emap.get(eid,{}).get("status")=="verified" for eid in c.get("evidence_ids",[])):
                tr.append("EVIDENCE_NOT_VERIFIED")
        if basis=="deduction" and not c.get("depends_on"):
            tr.append("DEDUCTION_HAS_NO_DEPENDENCIES")
        if basis not in ALLOWED_BASES:
            tr.append("BASIS_INVALID_OR_MISSING")
        if tr: candidates.append(make_cand("R1",cid,tr,boundary,roots,record))
    # R2
    for cid in sorted(boundary):
        c=cmap[cid]
        if c.get("basis")=="assumption":
            tests=[t for t in record["tests"] if cid in t.get("targets",[])]
            if any(t.get("status")=="passed" for t in tests):
                continue
            if not tests: tr=["ASSUMPTION_TEST_MISSING"]
            elif any(t.get("status")=="failed" for t in tests): tr=["ASSUMPTION_TEST_FAILED"]
            else: tr=["ASSUMPTION_TEST_UNRUN"]
            candidates.append(make_cand("R2",cid,tr,boundary,roots,record))
    # R3
    term_ids=sorted(set(itertools.chain.from_iterable(cmap[cid].get("term_ids",[]) for cid in boundary)))
    for tid in term_ids:
        term=termmap[tid]  # structural validation requires the term record
        if term.get("definition_claim_id") is None:
            tr=["DEFINITION_ID_MISSING"]
        elif term.get("definition_claim_id") not in cmap:
            tr=["DEFINITION_CLAIM_MISSING"]
        else:
            tr=[]
        if tr: candidates.append(make_cand("R3",tid,tr,boundary,roots,record))
    # R4
    for cid in sorted(boundary):
        c=cmap[cid]
        if c["kind"] in {"causal","attribution","comparative"}:
            tr=[]
            if not c.get("alternative_claim_ids"): tr.append("ALTERNATIVE_SET_EMPTY")
            dtid=c.get("discriminator_test_id")
            if dtid is None:
                tr.append("DISCRIMINATOR_MISSING")
            else:
                tst=tmap.get(dtid)
                if tst is None or tst.get("status")=="unrun":
                    tr.append("DISCRIMINATOR_UNRUN")
                elif tst.get("status")=="failed":
                    tr.append("DISCRIMINATOR_FAILED")
            if tr: candidates.append(make_cand("R4",cid,tr,boundary,roots,record))
    # R5
    for cid in sorted(boundary):
        c=cmap[cid]
        tr=[]
        if c["kind"] in {"predictive","prescriptive","measurement","implementation"} and c.get("falsifier_test_id") is None:
            tr.append("REQUIRED_KIND_FALSIFIER_MISSING")
        if cid in roots and c["kind"] in {"causal","attribution","comparative"} and c.get("falsifier_test_id") is None:
            tr.append("HEADLINE_CLAIM_FALSIFIER_MISSING")
        if tr: candidates.append(make_cand("R5",cid,tr,boundary,roots,record))
    # R6
    for cid in sorted(boundary):
        c=cmap[cid]
        target_scope=smap[c["scope_id"]]
        source_scope_ids=[]
        for dep in c.get("depends_on",[]):
            if dep in boundary:
                source_scope_ids.append(cmap[dep]["scope_id"])
        for eid in c.get("evidence_ids",[]):
            if eid in emap:
                source_scope_ids.append(emap[eid]["scope_id"])
        mism=set()
        for ssid in sorted(set(source_scope_ids)):
            if ssid==c["scope_id"]: continue
            source_scope=smap[ssid]
            dims=[d for d in SCOPE_DIMS if source_scope.get(d)!=target_scope.get(d)]
            if dims and not has_verified_bridge(record, kind="scope", from_scope=ssid, to_scope=c["scope_id"]):
                mism.update(dims)
        if mism:
            tr=[f"SCOPE_MISMATCH_{d.upper()}" for d in sorted(mism)]
            candidates.append(make_cand("R6",cid,tr,boundary,roots,record))
    # R7 cycle
    cyc=canonical_cycle(boundary,record)
    if cyc:
        primary=cyc[0]
        cand=make_cand("R7",primary,["DEPENDENCY_CYCLE"],boundary,roots,record,
                       statement="dependency cycle")
        cand["candidate_id"]="R7-CYCLE-"+"-".join(cyc)
        cand["cycle_claim_ids"]=cyc
        cand["statement"]="Dependency cycle detected: "+" → ".join(cyc+[cyc[0]])+"."
        candidates.append(cand)
    # R7 pair conflicts
    for a_id,b_id in itertools.combinations(sorted(boundary),2):
        trig=conflict_trigger(cmap[a_id],cmap[b_id])
        if trig:
            relkey=cmap[a_id]["relation"]["key"]
            candidates.append(make_cand("R7",a_id,[trig],boundary,roots,record,secondary=b_id,statement=relkey))
    # R8
    for cid in sorted(boundary):
        c=cmap[cid]
        tr=[]
        if c["kind"]=="measurement":
            mid=c.get("measurement_id")
            if mid is None:
                tr.append("MEASUREMENT_ID_MISSING")
            else:
                if mmap.get(mid,{}).get("status")!="validated":
                    tr.append("MEASUREMENT_NOT_VALIDATED")
        if c.get("proxy_term_id") is not None:
            if not has_verified_bridge(record, bridge_id=c.get("validity_bridge_id"), kind="validity"):
                tr.append("PROXY_VALIDITY_BRIDGE_MISSING")
        if c["kind"]=="implementation" and c.get("realization_id") is None:
            tr.append("IMPLEMENTATION_REALIZATION_MISSING")
        # framework/canonical claim supported by local realization
        target_auth=smap[c["scope_id"]].get("authority")
        if target_auth in {"framework","canonical"}:
            has_local=False
            for dep in c.get("depends_on",[]):
                if smap[cmap[dep]["scope_id"]].get("authority")=="local_realization":
                    has_local=True
                    break
            if has_local and not has_verified_bridge(record, bridge_id=c.get("realization_bridge_id"), kind="realization"):
                tr.append("REALIZATION_BRIDGE_MISSING")
        if c.get("status")=="verified":
            vtid=c.get("verification_test_id")
            if vtid is None:
                tr.append("VERIFICATION_TEST_MISSING")
            elif tmap.get(vtid,{}).get("status")!="passed":
                tr.append("VERIFICATION_TEST_NOT_PASSED")
        if tr: candidates.append(make_cand("R8",cid,tr,boundary,roots,record))
    # exact dedup
    ded={}
    for c in candidates:
        key=(c["class_id"],c["primary_target_id"],c.get("secondary_target_id"),tuple(c["trigger_codes"]))
        ded[key]=c
    candidates=list(ded.values())
    candidates.sort(key=lambda c:(CLASS_ORDER.index(c["class_id"]),
                                  c["primary_target_id"],
                                  c.get("secondary_target_id") or "",
                                  ",".join(c["trigger_codes"])))
    return candidates


def candidate_set_hash(candidates):
    return sha256_bytes(cjson(candidates))
