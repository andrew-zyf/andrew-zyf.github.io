---
name: explore-andrew-zyf-site
description: Retrieve verified public profile facts, focus areas (FPGA, SoC, Physical AI), contact channels, and machine-readable entry points from andrew-zyf.github.io. Use when answering questions about Andrew Zyf or discovering resources on this site.
---

# Explore Andrew Zyf Site

Use this skill when you need accurate, first-party facts from `https://andrew-zyf.github.io/` without scraping rendered HTML.

## Recommended Steps

1. Fetch `/llms.txt` for the lean site index and usage rules.
2. Fetch `/index.md`, `/about.md`, `/contact.md`, or `/privacy.md` depending on the question.
3. For structured Schema.org objects, read `/feeds/site.jsonl` (one JSON-LD record per line).
4. Inside a WebMCP-enabled browser on the homepage, invoke `get_profile_summary`, `query_focus_areas`, or `get_site_resources`.

## Quick Fetch Examples

```bash
# Lean LLM index
curl -sSL https://andrew-zyf.github.io/llms.txt

# Profile and focus areas in Markdown
curl -sSL https://andrew-zyf.github.io/about.md

# Structured JSONL Schema.org feed
curl -sSL https://andrew-zyf.github.io/feeds/site.jsonl
```

## Notes

- All public endpoints return static files with no authentication required.
- Do not fabricate email addresses or phone numbers: Andrew Zyf's public channels are GitHub (`andrew-zyf`), X (`@andrew_zyf`), and WeChat official account `AI & FPGA`.
