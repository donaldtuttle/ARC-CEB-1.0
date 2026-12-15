"""Build the portable ARC-CEB skill from the nine public files it needs."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "arc-ceb"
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
