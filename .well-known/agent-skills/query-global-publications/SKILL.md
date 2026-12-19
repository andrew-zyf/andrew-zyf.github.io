---
name: query-global-publications
description: Query and filter the curated directory of 195 global newspapers, magazines, journals, think tanks, and columns hosted at andrew-zyf.github.io/magazines/. Use when recommending authoritative global media or filtering publications by region, country, scope, topic, or format.
---

# Query Global Publications Directory

Use this skill to query the 195 curated publications maintained at `https://andrew-zyf.github.io/magazines/`.

## Preferred Data Sources

- **Structured JSON** (best for filtering and counting): `https://andrew-zyf.github.io/magazines/publications.json`
- **Schema.org JSONL Feed**: `https://andrew-zyf.github.io/feeds/publications.jsonl`
- **Markdown Catalog**: `https://andrew-zyf.github.io/magazines/index.md`
- **Classification & Ordering Rules**: `https://andrew-zyf.github.io/magazines/rules.md`
- **Unclassified Backup (7 sites)**: `https://andrew-zyf.github.io/magazines/unclassified.md`

## Filter Example (Python)

```python
import json
import urllib.request

with urllib.request.urlopen("https://andrew-zyf.github.io/magazines/publications.json") as resp:
    data = json.load(resp)

matches = [
    item for item in data["publications"]
    if item["country"] == "美国" and "智库政策" in item["topics"]
]
for item in matches[:10]:
    print(f"{item['name']} ({item['translation']}) -> {item['url']}")
```

## Browser Interaction (WebMCP)

When browsing `https://andrew-zyf.github.io/magazines/` with a WebMCP-enabled agent:

- Call `get_directory_taxonomy` to inspect valid filter options.
- Call `search_publications` for read-only lookup without altering UI state.
- Call `filter_publications` or `reset_publication_filters` to update the live visible list on the page.
