# Build plan

Small steps, one commit each. A step is ticked in the same commit that finishes it.

- [x] 0. Plan (this file)
- [x] 1. Scaffold: `pyproject.toml`, MIT license, `Makefile`, package skeleton, `.gitignore`
- [x] 2. Cost tracking: `pricing.toml` and the `cost` module (per-step, per-agent, per-post, total)
- [x] 3. Providers: one interface, Anthropic / OpenAI / Ollama over plain HTTP
- [x] 4. Placeholders: typed `[[KEYWORD]]`, `[[LINK]]`, `[[IMAGE]]` parse and resolve
- [x] 5. Agents: planner, writer (two passes), reviewer
- [x] 6. Export: `export/<site>/` posts with front matter, `plan.json`, `run-report.md`
- [x] 7. Pipeline: plan, then write, review, rewrite per post, with live cost lines
- [x] 8. Demo mode: canned data in `demo/`, a provider that replays it, `make demo`
- [x] 9. CLI: flags plus interactive prompts, hidden API key input, rich UI
- [x] 10. Tests: demo end to end, export layout, cost math, placeholder resolution
- [x] 11. CI: GitHub Actions runs the tests and the demo
- [x] 12. README: pitch, quick start, Mermaid flow, provider setup, cost table, scope
