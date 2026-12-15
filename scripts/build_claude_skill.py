"""Build the portable ARC-CEB skill offline, verifying its locked inputs."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "arc-ceb"
# SHA-256 of the unmodified ARC-CEB 1.0 schema, rules, scorer and enumerator.
LOCKED_SHA256 = {
    "locked/case.schema.json": "c9e4fe2bb10a4c426af60e0eba37f890f2de156e935b41b52a9c69b37456ddfa",
    "locked/ARC_CEB_1_0_RULES.md": "393420970b2e0085f9a02c801784deea87051814ebca606fba4e60c813cfb746",
    "locked/SCORER_INSTRUCTIONS.md": "3a41fac0a90cbe7de1cc7967f648b669d54899710773762c8dee10bcc9b71f59",
    "scripts/arc_ceb_enumerator.py": "4d45290d8281d0175b68327199c9df9d869e3dd5e0ccddc45f15e18913428809",
}
# An explicit list keeps the research suite and local working files out of uploads.
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/conformance.md",
    "references/control-record.md",
    "references/enumeration.md",
    "references/install.md",
    "references/r1-r8.md",
    "references/repo-hygiene.md",
    "references/scoring.md",
    *LOCKED_SHA256,
    "scripts/audit.py",
)


def build():
    """Return identical ZIP and .skill files, independent of source timestamps."""
    source = ROOT / "skills" / NAME
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for relative in FILES:
            path = source / relative
            if not path.is_file() or path.resolve() != path:
                raise ValueError(f"Expected a regular skill file at {path}")
            data = path.read_bytes()
            if not data.strip():
                raise ValueError(f"Empty skill file at {path}")
            if relative in LOCKED_SHA256 and sha256(data).hexdigest() != LOCKED_SHA256[relative]:
                raise ValueError(f"SHA-256 mismatch for locked skill file at {path}")
            # Fixed metadata and uncompressed bytes keep the ZIP reproducible.
            entry = ZipInfo(f"{NAME}/{relative}", date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    outputs = (dist / f"{NAME}.zip", dist / f"{NAME}.skill")
    for path in outputs:
        path.write_bytes(buffer.getvalue())
    return outputs


if __name__ == "__main__":
    for path in build():
        print(path)
