# Agent Workflow Notes

- Persistent notes live in `memory/`.
- Keep note files in Markdown only.
- Favor concise decision logs over raw dumps.
- When a repo rule changes, update `CLAUDE.md` and leave a short note here if it affects future work.

## Current repo-specific rules

- Project skills live in `.claude/skills/`, shared via the relative `.agents/skills` symlink. `AGENTS.md` points to `CLAUDE.md`, which owns repository rules and the skill table.
- Follow `commit-style` for Git history and pushes. Work on `develop` and reserve `main` for stable releases.
- Temporary specs and implementation plans belong to `docs/specs/` and `docs/plans/`. Remove only the task's own files after verification, independent review and a short report. Retain unresolved plans.
- For broken connectors compare the GitHub smoke report with a local replay, then prove the regression offline before fixing. Keep live requests separate from pytest.

- Use `selectolax` instead of Beautiful Soup for HTML parsing.
- Prefer an Audiolibrix internal API if a stable one is discovered later; otherwise keep the current HTML parsing path.
- Keep result filtering strict when an exact normalized title match exists, but do not let a wrong-author exact-title beat a strong author-matched prefixed title such as `Jack Reacher: Volný pád`.
- Treat punctuation-only title splits as equivalent for matching, for example `Tchajpan` vs `Tchaj-pan`, and ignore Audiolibrix collapse-toggle links like `další interpreti (1)` when extracting narrator names.
