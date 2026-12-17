# Czech Audiobook Metadata Provider

This FastAPI service searches Czech storefronts in parallel, ranks audiobooks and returns
normalized metadata to Audiobookshelf. Each source also exposes its own search endpoint.
See [README](./README.md) for setup and [Development](./DEVELOPMENT.md#implementation-rules)
for architecture, coding rules and local commands.

## Working conventions

- Use Python 3.12+ and `uv`. Run `uv run pytest` offline. Keep live storefront checks separate.
- Build workspace code with `docker-compose.dev.yml`. Keep `docker-compose.yml` on the published image.
- Keep secrets out of Git, logs and fixtures. Update `uv.lock` with dependencies and verify both Trivy scans after security updates.
- Keep concise Markdown notes on site findings, decisions and follow-up work in `memory/`.
- Work on `develop`. Reserve `main` for stable releases. A skill alone never authorizes a push, release, deployment or other external change.

## Project skills

Read the relevant skills before starting. Start changes with `workflow`.
Standalone questions, reviews and delegated checks do not restart the workflow.
Edit skills in `.claude/skills/`. `.agents/skills` is a relative symlink.

| Task | Skills |
| --- | --- |
| Implement a change | [workflow](./.claude/skills/workflow/SKILL.md) |
| Fix a regression, starting with connector diagnostics for broken storefronts | [fix-connector](./.claude/skills/fix-connector/SKILL.md), [fix-bug](./.claude/skills/fix-bug/SKILL.md) |
| Add a metadata source | [add-scraper](./.claude/skills/add-scraper/SKILL.md) |
| Write parser, provider or HTTP tests | [test-parser](./.claude/skills/test-parser/SKILL.md), [test-provider](./.claude/skills/test-provider/SKILL.md), [test-api](./.claude/skills/test-api/SKILL.md) |
| Select and run offline tests | [run-tests](./.claude/skills/run-tests/SKILL.md) |
| Investigate the GitHub monitor or run live checks | [live-smoke](./.claude/skills/live-smoke/SKILL.md) |
| Change API docs, Swagger or request examples | [update-openapi](./.claude/skills/update-openapi/SKILL.md) |
| Design or change UI | [ui](./.claude/skills/ui/SKILL.md) |
| Review independently or scan dependencies and images | [review](./.claude/skills/review/SKILL.md), [security-scan](./.claude/skills/security-scan/SKILL.md) |
| Commit, rebase, push or release | [commit-style](./.claude/skills/commit-style/SKILL.md), [release](./.claude/skills/release/SKILL.md) |
| Create, improve or test a skill | [write-skill](./.claude/skills/write-skill/SKILL.md) |
