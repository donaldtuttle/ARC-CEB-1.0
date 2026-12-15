# Install ARC-CEB

Use the complete [portable folder](https://github.com/donaldtuttle/ARC-CEB-1.0/tree/main/skills/arc-ceb). Keep the folder name `arc-ceb` and the relative paths intact. The root copy of `SKILL.md` uses links meant for the repository.

The [archive builder](https://github.com/donaldtuttle/ARC-CEB-1.0#build-the-skill-archive) creates `dist/arc-ceb.zip` and an identical `.skill` file. Extract either one to get these 14 files.

```text
arc-ceb/
  SKILL.md
  agents/openai.yaml
  locked/ARC_CEB_1_0_RULES.md
  locked/case.schema.json
  locked/SCORER_INSTRUCTIONS.md
  scripts/arc_ceb_enumerator.py
  scripts/audit.py
  references/conformance.md
  references/control-record.md
  references/enumeration.md
  references/install.md
  references/r1-r8.md
  references/repo-hygiene.md
  references/scoring.md
```

A new-case audit requires Python 3.9+ and all 14 files. The four pinned
inputs must retain their original bytes. Keep the installed directory
structure intact. Use a local terminal if your chat host cannot run Python.
A text-only upload can explain the rules but cannot verify execution.

Use this pack for protocol work. Keep the [locked release](https://github.com/donaldtuttle/ARC-CEB-1.0/releases/tag/v1.0-LOCKED_NOT_EXECUTED) separate. A blind scorer should receive only the designated scorer packet, in a session without access to the skill, the case matrix or implementation materials.

## ChatGPT and Codex

1. In ChatGPT, open **Plugins → Skills → Add → Upload from your computer**. [Skill access](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) depends on your account and workspace.
2. Choose `arc-ceb.zip` if the picker accepts ZIPs. Otherwise use **Create with chat**, attach the complete archive and ask ChatGPT to install the entire `arc-ceb` folder with all 14 files intact. Review the result before installing.
3. In a new chat, type `@` and select **ARC-CEB-1.0** or `arc-ceb`. Run the [reference check](#check-the-installation).

For [Codex](https://learn.chatgpt.com/docs/build-skills), copy the entire `arc-ceb/` folder into `~/.agents/skills/` for personal use or `.agents/skills/` in the project. Keep the bundled `agents/openai.yaml`. Type `$arc-ceb` before your request.

## Claude

1. In Claude.ai, enable **Create and edit files** (also called **Code execution and file creation**) under **Settings → Capabilities**. A managed workspace may require administrator access.
2. Open [Plugins](https://claude.ai/plugins) → **Add → Upload plugin**. If your sidebar still shows **Customize**, go to **Customize → Skills → + → Create skill → Upload a skill**.
3. Select `dist/arc-ceb.zip`, enable the skill and ask Claude to use ARC-CEB in a fresh chat. See [Anthropic’s upload guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

For [Claude Code](https://code.claude.com/docs/en/skills), check `/skills` first in case Claude.ai already synced the skill. To install locally, copy `arc-ceb/` into `~/.claude/skills/` or the project’s `.claude/skills/`. Invoke it with `/arc-ceb`.

## Grok

1. If your Grok interface supports full skill imports, supply the complete folder above. Ask Grok to [create a reusable skill](https://grok.com/news/grok-skills) named `arc-ceb` and preserve the reference paths.
2. Review the result in [Grok Skills](https://grok.com/skills). Try the [reference check](#check-the-installation) in a new chat. If your interface cannot preserve the files, use the folder installation below.

For the [Grok Build terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces), look in `/skills` for an existing copy. If needed, copy `arc-ceb/` into `~/.grok/skills/` for personal use or `.grok/skills/` for one project. Start a new session and use `/arc-ceb`.

## Cursor and other clients

For clients that support the [Agent Skills format](https://agentskills.io/specification), copy the whole folder into the client’s skills directory. In a project that only supports attachments, include the instructions and references for reading only. This fallback requires checking reference access in each new context.

## Check the installation

Ask the assistant to open a specific reference.

> Use ARC-CEB. Open `references/control-record.md` and report the heading directly after “Invariants.” If you cannot read the file, say so. Do not enumerate or score a case.

Compare the reply with [the reference](control-record.md). Inspect the installed files or the host’s file access log if available. A correct reply alone cannot prove automatic activation or protocol conformance. If the reference is missing, check that the folder contains `arc-ceb/references/` beside `arc-ceb/SKILL.md`.

### Check execution

In a separate working folder, save the example JSON in [control-record.md](control-record.md)
as `draft.json`. Follow [enumeration.md](enumeration.md) to freeze and enumerate.
This explicitly supplied observation has an empty candidate array. Verify
the packet files exist and the command exited successfully. You can then
supply `[]` as the scores and run [the tally](scoring.md).

## Pairing with QOFT

QOFT provides methodological background only. ARC-CEB has no QOFT runtime dependency. Keep QOFT operators outside the R1–R8 rules. Canonical weight remains none.
