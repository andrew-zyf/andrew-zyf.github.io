# Andrew Zyf - Personal Homepage

Personal homepage for [andrew-zyf.github.io](https://andrew-zyf.github.io/), deployed as a pure static site on GitHub Pages and structured for the **AgentReady v2.0.1** open standard.

## Live Site

- Homepage: [https://andrew-zyf.github.io/](https://andrew-zyf.github.io/)
- Global Publications Directory (195 sites): [https://andrew-zyf.github.io/magazines/](https://andrew-zyf.github.io/magazines/)
- Privacy & Crawler Policy: [https://andrew-zyf.github.io/privacy/](https://andrew-zyf.github.io/privacy/)

## AgentReady Resources

- `robots.txt`: Disallows Anthropic crawlers (MITNC-1.0); wildcard allow with `Content-Signal: search=yes, ai-input=yes, ai-train=yes`, `Sitemap`, `schemamap`, and `Agentmap` for all other crawlers.
- `sitemap.xml` & `schemamap.xml`: Canonical page map and NLWeb Schema Feeds v0.1 (`feeds/site.jsonl`, `feeds/publications.jsonl`).
- `llms.txt`, `llms-full.txt`, `llms.md`, `magazines/llms.txt`: LLM indexes and usage guidance.
- `*.md`: Markdown mirrors for core pages and the publications directory.
- `magazines/publications.json`: Complete JSON dataset of all 195 curated publications with 6-dimensional taxonomy.
- `/.well-known/ard.json` & `/.well-known/ai-catalog.json`: ARD v0.91 and AI Catalog v0.9 discovery manifests.
- `/.well-known/agent-skills/index.json`: Agent Skills v0.2.0 discovery index with SHA-256 verified `SKILL.md` guides.
- `assets/webmcp.js` & `assets/magazines-webmcp.js`: In-page WebMCP tools registered on `document.modelContext`.
- `.nojekyll`: Ensures GitHub Pages serves `/.well-known/` without Jekyll filtering.
- `AGENTS.md`: Guidelines for AI coding agents working on this repository.

## Tech Stack

- Pure static HTML5 / CSS3 / vanilla JavaScript (no build framework required).
- Dark minimal design system (`assets/site.css`) with native `<dialog>` and semantic landmarks.
- Python 3 standard library generator and validator (`scripts/build_agent_assets.py`).

## Local Preview & Validation

Regenerate derived assets (`publications.json`, Markdown mirrors, JSONL feeds, `llms-full.txt`, and Skill SHA-256 digests) and run full validation:

```bash
python3 scripts/build_agent_assets.py --check
```

Serve locally for browser testing:

```bash
python3 -m http.server 8765
```

Then open `http://localhost:8765/`.

## License

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

Licensed under [MITNC-1.0](LICENSE) (`LicenseRef-MITNC-1.0`).
