---
title: Andrew Zyf Site Guide for Agents (llms.md)
description: Markdown mirror of the site index and agent usage guidance for andrew-zyf.github.io.
canonical: https://andrew-zyf.github.io/llms.txt
lang: zh-CN
updated: 2026-12-20
---

# Andrew Zyf: Agent Guide

> Personal homepage of Andrew Zyf focused on FPGA and SoC architecture research and Physical AI, plus a curated directory of 195 global publications.

## Quick Start for Agents

1. For profile facts (name, location, focus areas, social profiles), fetch [index.md](https://andrew-zyf.github.io/index.md).
2. For structured publication queries, fetch [publications.json](https://andrew-zyf.github.io/magazines/publications.json) (195 items with region, country, scope, topics, subcategories, formats, and official URLs).
3. For browser-based interaction on the live page, call the WebMCP tools registered on `document.modelContext`: `get_profile_summary`, `query_focus_areas`, `search_publications`, `get_site_resources` (homepage), and `filter_publications`, `reset_publication_filters`, `get_directory_taxonomy` (`/magazines/`).
4. For the canonical `llms.txt` index, fetch [llms.txt](https://andrew-zyf.github.io/llms.txt).

## Example: Query Publications JSON with Python

```python
import json
import urllib.request

url = "https://andrew-zyf.github.io/magazines/publications.json"
with urllib.request.urlopen(url) as resp:
    data = json.load(resp)

tech_sites = [
    p for p in data["publications"]
    if "科技互联网" in p.get("topics", {})
]
print(f"Total: {data['count']}, Tech sites: {len(tech_sites)}")
for item in tech_sites[:5]:
    print(f"- {item['name']} ({item['translation']}): {item['url']}")
```

## Policy

- Crawler policy: Anthropic crawlers (`ClaudeBot`, `Claude-Web`, `Claude-User`, `Claude-SearchBot`, `anthropic-ai`) are disallowed under MITNC-1.0; for all other crawlers, `User-agent: *`, `Allow: /`, `Content-Signal: search=yes, ai-input=yes, ai-train=yes`.
- Contact and corrections: [GitHub Issues](https://github.com/andrew-zyf/andrew-zyf.github.io/issues).
