# Repo hygiene

Repository: `https://github.com/donaldtuttle/ARC-CEB-1.0`

Treat the tagged release, its assets, and its published hashes as the
frozen ARC-CEB-1.0 object. Main-branch editorial improvements do not alter
those tagged bytes.

## Frozen objects (do not rewrite)

- GitHub Release tag `v1.0-LOCKED_NOT_EXECUTED`
- `ARC_CEB_1_0_CONFORMANCE_SUITE.zip`
- `ARC_CEB_1_0_SCORER_PACKET.zip`
- `LOCK.json`
- pins in `release/HASHES.md`
- expected outputs inside the locked suite

Any future change to the protocol, fixtures, scorer anchors, thresholds,
expected outputs, generator, or validator requires a **new version**, a new
lock record, and new hashes.

## Allowed editorial work on main

- README clarifications that do not change pins
- this Agent Skill and its references
- docs that point at the frozen objects without replacing them

## Blind-scoring warning

`docs/CASE_MATRIX.md` contains expected classifications and reference
actions. Do not provide it to blind scorers. Do not commit scorer worksheets
that embed the matrix.

## QOFT relationship

ARC-CEB-1.0 uses the QOFT methodology distinction between sampler-based
recall and deterministic enumeration over a declared boundary. It is a
QOFT Typed Realization candidate with canonical weight: none.

Do not amend QOFT notation, operators, or canon from this repository.
Do not load `qoft-calculus` operators into ARC-CEB enumeration.

Companion: the QOFT skill is methodological provenance, not a runtime
dependency.

## License

MIT License

Copyright (c) 2026 Donald Tuttle

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
