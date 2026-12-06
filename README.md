# seo-pillar-agents

A small CLI where three cooperating LLM agents plan and write one SEO pillar post plus its cluster posts, with live token and cost tracking. Python 3.11+, two dependencies, runs offline in demo mode.

A smaller version of a production pipeline, described in the [case study](https://kbtanvir.dev/work/seo-content-pipeline/).

![make demo in the terminal](docs/demo.gif)

## Quick start

```bash
git clone https://github.com/kbtanvir/seo-pillar-agents
cd seo-pillar-agents
make demo
```

`make demo` asks the same questions as a real run (site, provider, model, competitors, keywords; press Enter to accept the defaults), then runs the **whole flow** on canned data for a fictional coffee blog. No API key, no network. The provider and model you pick set the prices in the cost table; the post content is always the canned coffee-brewing set (5 guide posts). The output is labelled `DEMO (no API calls)`, uses the same steps and progress lines as a real run, and writes the same export folder:

```
export/brewlab-example/
├── pillar-home-coffee-brewing-guide.md
├── cluster-pour-over-coffee-ratio.md
├── cluster-french-press-grind-size.md
├── cluster-cold-brew-at-home.md
├── cluster-best-water-for-coffee.md
├── plan.json
└── run-report.md        # inputs (no key), agent steps, review notes, cost table
```

Run it for real:

```bash
pip install -e .
seo-pillar-agents                       # asks for each input
seo-pillar-agents --site mysite.example --provider ollama --posts 5 --type guide \
  --keywords "pour over, cold brew" --competitors "https://rival.example"
```

Every prompt is also a flag (`--site`, `--provider`, `--model`, `--posts`, `--type`, `--competitors`, `--keywords`, `--out`), so scripted runs never block. `seo-pillar-agents --help` lists them.

## How it works

```mermaid
flowchart LR
    I[Inputs: site, provider, posts,<br/>type, competitors, keywords] --> P[Planner]
    P -->|1 pillar + N-1 clusters<br/>target keyword + internal links| W1
    subgraph each post
        W1[Writer<br/>first draft] --> R[Reviewer<br/>inserts placeholders]
        R --> W2[Writer, pass 2<br/>resolves keywords + links]
    end
    W2 --> F[finalize<br/>no raw placeholder survives]
    F --> E[export/site-dir/]
    P -.-> C[(Cost tracker)]
    W1 -.-> C
    R -.-> C
    W2 -.-> C
    C --> T[Cost table by agent + post]
```

- **Planner** turns the inputs into one pillar and N-1 cluster topics, each with a target keyword. Internal links are wired in code: every cluster links to the pillar, the pillar links to every cluster.
- **Writer** drafts each post.
- **Reviewer** leaves the prose alone and inserts typed placeholders: `[[KEYWORD: …]]`, `[[LINK: internal → slug]]`, `[[LINK: external → source type]]`, `[[IMAGE: alt / brief]]`, plus a short review note.
- **Writer, pass 2** resolves keyword and internal-link placeholders into prose and Markdown links. Image and external-link placeholders stay as visible `TODO` blocks for a human.
- A deterministic `finalize` step runs last, so the export never contains a raw `[[…]]` whatever the model did.

The writer is one agent that runs twice, so the three agents are planner, writer and reviewer.

## Providers

One small interface (`Provider.complete`), four implementations over plain HTTP (DeepSeek reuses the OpenAI-compatible one):

| Provider | Default model | Key |
|---|---|---|
| `deepseek` | `deepseek-chat` | `DEEPSEEK_API_KEY` |
| `openai` | `gpt-4o-mini` | `OPENAI_API_KEY` |
| `anthropic` | `claude-sonnet-5-5` | `ANTHROPIC_API_KEY` |
| `ollama` | `llama3.1` | none (local, `ollama serve` on port 11434) |

The key comes from the environment variable if set, otherwise a hidden prompt. It is never printed, logged or written to disk (a test checks this). Override the model with `--model`.

## Cost

Each agent step prints a live line with tokens and dollars, then a final table by agent and by post. Prices live in one file, [`pricing.toml`](pricing.toml), with a "prices as of" date: edit it to match your plan. Ollama is always `$0.00`. A model with no price entry shows `$0` and says so.

Example from the demo (demo token counts are simulated to look like full-length posts):

| Agent | Tokens in | Tokens out | Cost |
|---|---:|---:|---:|
| planner | 126 | 353 | $0.0057 |
| writer | 34,380 | 22,248 | $0.4369 |
| reviewer | 17,784 | 16,188 | $0.2962 |
| **Total** | **52,290** | **38,789** | **$0.7387** |

## What this is, and isn't

**Is:** a compact, readable example of multi-agent orchestration: a provider interface, three agents with distinct jobs, a pipeline, cost accounting and a clean export. Under a thousand lines, with tests and CI.

**Isn't:** a production SEO tool.
- No SERP scraping or SERP APIs. Competitor URLs and keywords are plain context in the prompts and are never fetched.
- No keyword research, no ranking checks, no publishing.
- Output is a first draft for a human editor: images and external sources are left as `TODO` markers on purpose.

The full production system this was simplified from is described in the case study: <https://kbtanvir.dev/work/seo-content-pipeline/>.

## Development

```bash
make test        # pytest: demo end to end, export layout, cost math, placeholder resolution
```

```
src/seo_pillar_agents/
├── cli.py            flags + interactive prompts
├── pipeline.py       plan -> (write -> review -> rewrite) per post
├── agents.py         planner, writer, reviewer
├── placeholders.py   typed placeholders: parse and resolve
├── cost.py           pricing table and tracker
├── export.py         posts, plan.json, run-report.md
├── ui.py             rich terminal output
└── providers/        deepseek, openai, anthropic, ollama, demo
demo/                 canned data for the fictional site
pricing.toml          editable prices
```

## License

MIT
