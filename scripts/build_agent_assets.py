#!/usr/bin/env python3
"""Build and validate AgentReady v2.0.1 static assets for andrew-zyf.github.io.

Uses only the Python 3 standard library. Run without arguments to regenerate
derived assets; pass --check to verify consistency and link integrity.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

ORIGIN = "https://andrew-zyf.github.io"
UPDATED_DATE = "2026-12-19"
ROOT = Path(__file__).resolve().parent.parent

PUB_LINK_RE = re.compile(r'<a\s+class="publication"[^>]*>.*?</a>', re.DOTALL)
ATTR_RE = re.compile(r'([a-zA-Z0-9_-]+)="([^"]*)"')
URN_RE = re.compile(r"^urn:air:andrew-zyf\.github\.io:[^:]+(?::[^:]+)?$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

HTML_PAGES = [
    "index.html",
    "about/index.html",
    "contact/index.html",
    "privacy/index.html",
    "404.html",
    "magazines/index.html",
    "magazines/rules.html",
    "magazines/unclassified.html",
]

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


def parse_publications(html_path: Path) -> list[dict[str, Any]]:
    raw = html_path.read_text(encoding="utf-8")
    items: list[dict[str, Any]] = []
    for match in PUB_LINK_RE.finditer(raw):
        block = match.group(0)
        open_tag_end = block.find(">")
        open_tag = block[: open_tag_end + 1]
        attrs = {k: html.unescape(v) for k, v in ATTR_RE.findall(open_tag)}
        name_m = re.search(r"<h2>(.*?)</h2>", block, re.DOTALL)
        trans_m = re.search(r'<span class="translation">(.*?)</span>', block, re.DOTALL)
        name = html.unescape(re.sub(r"<[^>]+>", "", name_m.group(1)).strip()) if name_m else ""
        translation = html.unescape(re.sub(r"<[^>]+>", "", trans_m.group(1)).strip()) if trans_m else ""
        topics = json.loads(attrs.get("data-topics", "{}"))
        formats = [f for f in attrs.get("data-formats", "").split("|") if f]
        items.append({
            "name": name,
            "translation": translation,
            "url": attrs.get("href", ""),
            "region": attrs.get("data-region", ""),
            "country": attrs.get("data-country", ""),
            "scope": attrs.get("data-scope", ""),
            "formats": formats,
            "topics": topics,
            "primaryTopic": next(iter(topics.keys()), ""),
        })
    return items


def build_taxonomy(items: list[dict[str, Any]]) -> dict[str, Any]:
    regions = sorted({p["region"] for p in items if p["region"]})
    countries = sorted({p["country"] for p in items if p["country"]})
    scopes = sorted({p["scope"] for p in items if p["scope"]})
    formats = sorted({f for p in items for f in p["formats"]})
    topics_map: dict[str, set[str]] = defaultdict(set)
    for item in items:
        for topic, subs in item["topics"].items():
            for sub in subs:
                topics_map[topic].add(sub)
    topics = {k: sorted(v) for k, v in sorted(topics_map.items())}
    return {
        "regions": regions,
        "countries": countries,
        "scopes": scopes,
        "formats": formats,
        "topics": topics,
    }


def extract_rules_markdown(rules_html_path: Path) -> str:
    raw = rules_html_path.read_text(encoding="utf-8")
    main_m = re.search(r"<main[^>]*>(.*?)</main>", raw, re.DOTALL)
    body = main_m.group(1) if main_m else raw
    # Drop back link and footer
    body = re.sub(r'<a class="back"[^>]*>.*?</a>', "", body, flags=re.DOTALL)
    body = re.sub(r"<footer[^>]*>.*?</footer>", "", body, flags=re.DOTALL)
    body = re.sub(r"<nav[^>]*>.*?</nav>", "", body, flags=re.DOTALL)

    lines: list[str] = [
        "---",
        "title: 分类与排序规则 - 报刊导航 - Andrew Zyf",
        "description: 全球报刊导航的6维分类体系、筛选搜索与排序规则说明。",
        f"canonical: {ORIGIN}/magazines/rules.html",
        "lang: zh-CN",
        f"updated: {UPDATED_DATE}",
        "---",
        "",
    ]

    # Walk top-level semantic elements cleanly
    def clean(text: str) -> str:
        t = re.sub(r"<[^>]+>", "", text)
        t = html.unescape(t)
        return re.sub(r"\s+", " ", t).strip()

    h1 = re.search(r"<h1>(.*?)</h1>", body, re.DOTALL)
    if h1:
        lines.append(f"# {clean(h1.group(1))}")
        lines.append("")
    intro = re.search(r'<p class="intro">(.*?)</p>', body, re.DOTALL)
    if intro:
        lines.append(clean(intro.group(1)))
        lines.append("")

    for sec_m in re.finditer(r"<section[^>]*>(.*?)</section>", body, re.DOTALL):
        sec = sec_m.group(1)
        h2 = re.search(r"<h2>(.*?)</h2>", sec, re.DOTALL)
        if h2:
            lines.append(f"## {clean(h2.group(1))}")
            lines.append("")
        # Extract dl pairs, paragraphs, and list items in document order
        for elem in re.finditer(r"<(p|dt|dd|li)(?:\s[^>]*)?>(.*?)</\1>", sec, re.DOTALL):
            tag = elem.group(1)
            inner = elem.group(2)
            if tag == "dt":
                lines.append(f"- **{clean(inner)}**")
            elif tag == "dd":
                lines[-1] = f"{lines[-1]}：{clean(inner)}"
            elif tag == "li":
                a_m = re.search(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', inner, re.DOTALL)
                strong_p = re.match(r"\s*<strong>(.*?)</strong>\s*<p>(.*?)</p>\s*$", inner, re.DOTALL)
                if strong_p:
                    lines.append(f"- **{clean(strong_p.group(1))}**：{clean(strong_p.group(2))}")
                elif a_m:
                    href = html.unescape(a_m.group(1))
                    label = clean(re.sub(r"<span>(.*?)</span>", r" (\1)", a_m.group(2)))
                    lines.append(f"- [{label}]({href})")
                else:
                    lines.append(f"- {clean(inner)}")
            else:
                text = clean(inner)
                if text:
                    lines.append(text)
                    lines.append("")
        if lines and lines[-1] != "":
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_publications_markdown(
    title: str,
    description: str,
    canonical: str,
    items: list[dict[str, Any]],
    intro: str,
) -> str:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        grouped[item["primaryTopic"] or "其他"].append(item)

    lines: list[str] = [
        "---",
        f"title: {title}",
        f"description: {description}",
        f"canonical: {canonical}",
        "lang: zh-CN",
        f"updated: {UPDATED_DATE}",
        "---",
        "",
        f"# {title.split(' - ')[0]}",
        "",
        intro,
        "",
        f"共收录 **{len(items)}** 个站点。结构化数据见 [publications.json]({ORIGIN}/magazines/publications.json) 与 [feeds/publications.jsonl]({ORIGIN}/feeds/publications.jsonl)。",
        "",
    ]

    for topic, group_items in grouped.items():
        lines.append(f"## {topic}（{len(group_items)}）")
        lines.append("")
        for item in group_items:
            trans = f" ({item['translation']})" if item["translation"] else ""
            meta_parts = [p for p in [item["country"], item["scope"], "/".join(item["formats"])] if p]
            meta = " · ".join(meta_parts)
            lines.append(f"- [{item['name']}{trans}]({item['url']}): {meta}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def extract_frontmatter_body(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8").strip()
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return text


def build_llms_full(pubs: list[dict[str, Any]]) -> str:
    sections = [
        "# Andrew Zyf: Full Site Content (llms-full.txt)",
        "",
        f"> Consolidated plain-text reference for {ORIGIN}/ generated on {UPDATED_DATE}.",
        "",
        "---",
        "",
        extract_frontmatter_body(ROOT / "index.md"),
        "",
        "---",
        "",
        extract_frontmatter_body(ROOT / "about.md"),
        "",
        "---",
        "",
        extract_frontmatter_body(ROOT / "contact.md"),
        "",
        "---",
        "",
        extract_frontmatter_body(ROOT / "privacy.md"),
        "",
        "---",
        "",
        extract_frontmatter_body(ROOT / "magazines/rules.md"),
        "",
        "---",
        "",
        f"## Global Publications Summary ({len(pubs)} Sites)",
        "",
        f"For the complete machine-readable catalog, fetch {ORIGIN}/magazines/publications.json or {ORIGIN}/magazines/index.md.",
        "",
    ]
    for item in pubs[:30]:
        trans = f" ({item['translation']})" if item["translation"] else ""
        sections.append(f"- [{item['name']}{trans}]({item['url']}): {item['country']} · {item['primaryTopic']}")
    sections.append("")
    return "\n".join(sections)


def extract_page_jsonld(html_path: Path) -> list[dict[str, Any]]:
    raw = html_path.read_text(encoding="utf-8")
    objs: list[dict[str, Any]] = []
    for m in re.finditer(r'<script\s+type="application/ld\+json">(.*?)</script>', raw, re.DOTALL):
        data = json.loads(m.group(1))
        if isinstance(data, dict) and "@graph" in data and isinstance(data["@graph"], list):
            for node in data["@graph"]:
                if isinstance(node, dict):
                    objs.append({"@context": "https://schema.org", **node})
        elif isinstance(data, dict):
            objs.append(data)
    return objs


def generate_skills_index() -> dict[str, Any]:
    skill_specs = [
        (
            "explore-andrew-zyf-site",
            "Retrieve verified public profile facts, focus areas (FPGA, SoC, Physical AI), contact channels, and machine-readable entry points from andrew-zyf.github.io. Use when answering questions about Andrew Zyf or discovering resources on this site.",
        ),
        (
            "query-global-publications",
            "Query and filter the curated directory of 195 global newspapers, magazines, journals, think tanks, and columns hosted at andrew-zyf.github.io/magazines/. Use when recommending authoritative global media or filtering publications by region, country, scope, topic, or format.",
        ),
    ]
    entries = []
    for name, description in skill_specs:
        skill_path = ROOT / ".well-known" / "agent-skills" / name / "SKILL.md"
        digest = hashlib.sha256(skill_path.read_bytes()).hexdigest()
        entries.append({
            "name": name,
            "type": "skill-md",
            "description": description,
            "url": f"/.well-known/agent-skills/{name}/SKILL.md",
            "digest": f"sha256:{digest}",
        })
    return {
        "$schema": "https://schemas.agentskills.io/discovery/0.2.0/schema.json",
        "skills": entries,
    }


def write_all() -> None:
    pubs = parse_publications(ROOT / "magazines/index.html")
    unclassified = parse_publications(ROOT / "magazines/unclassified.html")
    taxonomy = build_taxonomy(pubs)

    # 1. magazines/publications.json
    pub_json = {
        "name": "全球报刊导航 - Andrew Zyf",
        "source": f"{ORIGIN}/magazines/",
        "updated": UPDATED_DATE,
        "count": len(pubs),
        "taxonomy": taxonomy,
        "publications": pubs,
    }
    (ROOT / "magazines/publications.json").write_text(
        json.dumps(pub_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # 2. magazines Markdown mirrors
    (ROOT / "magazines/index.md").write_text(
        render_publications_markdown(
            title="报刊导航 - Andrew Zyf",
            description="全球195个报纸、杂志、期刊、新闻媒体、智库政策与博客专栏导航。",
            canonical=f"{ORIGIN}/magazines/",
            items=pubs,
            intro="按洲/地区、国家、覆盖范围、内容领域、细分类和内容形式整理的全球精选报刊与媒体目录，直达官方网站。",
        ),
        encoding="utf-8",
    )
    (ROOT / "magazines/unclassified.md").write_text(
        render_publications_markdown(
            title="待归类 - 报刊导航 - Andrew Zyf",
            description="待归类的7个网站备份列表，保留原有名称、链接与分类。",
            canonical=f"{ORIGIN}/magazines/unclassified.html",
            items=unclassified,
            intro="尚未迁入主报刊导航目录的备份站点列表，保留原有名称、链接与分类信息。",
        ),
        encoding="utf-8",
    )
    (ROOT / "magazines/rules.md").write_text(
        extract_rules_markdown(ROOT / "magazines/rules.html"), encoding="utf-8"
    )

    # 3. llms-full.txt
    (ROOT / "llms-full.txt").write_text(build_llms_full(pubs), encoding="utf-8")

    # 4. Schema.org JSONL feeds
    feeds_dir = ROOT / "feeds"
    feeds_dir.mkdir(exist_ok=True)

    site_records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for rel in [
        "index.html",
        "about/index.html",
        "contact/index.html",
        "privacy/index.html",
        "magazines/index.html",
        "magazines/rules.html",
        "magazines/unclassified.html",
    ]:
        for obj in extract_page_jsonld(ROOT / rel):
            obj_id = obj.get("@id")
            if obj_id and obj_id in seen_ids:
                continue
            if obj_id:
                seen_ids.add(obj_id)
            site_records.append(obj)
    (feeds_dir / "site.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in site_records) + "\n",
        encoding="utf-8",
    )

    pub_records = []
    for item in pubs:
        schema_type = "Periodical" if any(f in item["formats"] for f in ("杂志期刊", "新闻媒体")) else "WebSite"
        rec: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": schema_type,
            "name": item["name"],
            "url": item["url"],
            "genre": list(item["topics"].keys()),
            "keywords": [s for subs in item["topics"].values() for s in subs],
        }
        if item["translation"]:
            rec["alternateName"] = item["translation"]
        if item["country"]:
            rec["spatialCoverage"] = {
                "@type": "Place",
                "name": item["country"],
            }
        pub_records.append(rec)
    (feeds_dir / "publications.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in pub_records) + "\n",
        encoding="utf-8",
    )

    # 5. Agent Skills v0.2.0 index.json with exact SHA-256 digests
    skills_index = generate_skills_index()
    (ROOT / ".well-known/agent-skills/index.json").write_text(
        json.dumps(skills_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"Generated assets: publications={len(pubs)}, unclassified={len(unclassified)}, "
        f"site_jsonl={len(site_records)}, publications_jsonl={len(pub_records)}, "
        f"skills={len(skills_index['skills'])}"
    )


class PageStructureChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.counts: dict[str, int] = defaultdict(int)
        self.errors: list[str] = []
        self.local_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        self.counts[tag] += 1
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag in ("a", "link", "script", "img"):
            key = "href" if tag in ("a", "link") else "src"
            val = attr_map.get(key, "")
            if val:
                self.local_links.append(val)
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(f"extra closing </{tag}> with empty stack")
            return
        if self.stack[-1] == tag:
            self.stack.pop()
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                unclosed = self.stack.pop()
                self.errors.append(f"unclosed <{unclosed}> before </{tag}>")
            self.stack.pop()
        else:
            self.errors.append(f"stray closing </{tag}>")


def resolve_local_path(url: str, base_file: Path) -> Path | None:
    url = url.strip()
    if not url or url.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    if url.startswith(ORIGIN):
        rel = url[len(ORIGIN):]
        if not rel:
            rel = "/"
    elif url.startswith(("http://", "https://", "//")):
        return None
    else:
        rel = url

    parsed = urlparse(rel)
    path_part = unquote(parsed.path)
    if not path_part:
        return None
    if path_part.startswith("/"):
        target = ROOT / path_part.lstrip("/")
    else:
        target = (base_file.parent / path_part).resolve()

    if target.is_dir():
        return target / "index.html"
    if path_part.endswith("/"):
        return target / "index.html"
    return target


def check_all() -> int:
    errors: list[str] = []

    def fail(msg: str) -> None:
        errors.append(msg)

    # 1. Counts
    pubs = parse_publications(ROOT / "magazines/index.html")
    uncl = parse_publications(ROOT / "magazines/unclassified.html")
    if len(pubs) != 195:
        fail(f"magazines/index.html expected 195 publications, got {len(pubs)}")
    if len(uncl) != 7:
        fail(f"magazines/unclassified.html expected 7 items, got {len(uncl)}")

    pub_json_path = ROOT / "magazines/publications.json"
    try:
        pub_json = json.loads(pub_json_path.read_text(encoding="utf-8"))
        if pub_json.get("count") != len(pubs) or len(pub_json.get("publications", [])) != 195:
            fail("magazines/publications.json count mismatch")
    except Exception as exc:
        fail(f"Invalid magazines/publications.json: {exc}")

    # 2. No leftover my-x-friends or Unicode brand
    skip_dirs = {".git"}
    self_path = Path(__file__).resolve()
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.resolve() == self_path:
            continue
        if path.suffix.lower() in {".html", ".md", ".txt", ".json", ".jsonl", ".xml", ".js", ".css"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            rel = path.relative_to(ROOT)
            if "my-x-friends" in text:
                fail(f"Leftover 'my-x-friends' reference in {rel}")
            if "𝘼𝙣𝙙𝙧𝙚𝙬" in text or "𝙕𝙮𝙛" in text:
                fail(f"Leftover Unicode stylized brand in {rel}")

    # 3. Validate JSON & JSONL
    json_files = [
        "magazines/publications.json",
        ".well-known/ard.json",
        ".well-known/ai-catalog.json",
        ".well-known/agent-skills/index.json",
        ".claude/launch.json",
    ]
    for rel in json_files:
        p = ROOT / rel
        if not p.exists():
            fail(f"Missing required JSON file: {rel}")
            continue
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            fail(f"Invalid JSON in {rel}: {exc}")

    for rel, min_lines in [("feeds/site.jsonl", 5), ("feeds/publications.jsonl", 195)]:
        p = ROOT / rel
        if not p.exists():
            fail(f"Missing JSONL feed: {rel}")
            continue
        lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) < min_lines:
            fail(f"{rel} expected >= {min_lines} lines, got {len(lines)}")
        for idx, ln in enumerate(lines, 1):
            try:
                obj = json.loads(ln)
                if not isinstance(obj, dict) or "@context" not in obj or "@type" not in obj:
                    fail(f"{rel}:{idx} missing @context or @type")
            except Exception as exc:
                fail(f"{rel}:{idx} invalid JSON: {exc}")

    # 4. Validate ARD & AI Catalog
    for rel in [".well-known/ard.json", ".well-known/ai-catalog.json"]:
        p = ROOT / rel
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("specVersion") != "0.9":
            fail(f"{rel} specVersion must be '0.9'")
        entries = data.get("entries", [])
        if not isinstance(entries, list) or not entries:
            fail(f"{rel} entries must be a non-empty list")
        for idx, entry in enumerate(entries):
            eid = entry.get("identifier", "")
            if not URN_RE.match(eid):
                fail(f"{rel} entry[{idx}] invalid URN identifier: {eid}")
            if not entry.get("displayName") or not entry.get("type"):
                fail(f"{rel} entry[{idx}] missing displayName or type")
            has_url = "url" in entry and bool(entry["url"])
            has_data = "data" in entry
            if has_url == has_data:
                fail(f"{rel} entry[{idx}] must have exactly one of url or data")
            if rel.endswith("ai-catalog.json") and "trustManifest" in entry:
                fail(f"{rel} entry[{idx}] should not contain singular trustManifest")
            if has_url:
                target = resolve_local_path(entry["url"], p)
                if target is not None and not target.exists():
                    fail(f"{rel} entry[{idx}] broken local URL: {entry['url']}")

    # 5. Validate Agent Skills SHA-256 digests
    skills_path = ROOT / ".well-known/agent-skills/index.json"
    skills_data = json.loads(skills_path.read_text(encoding="utf-8"))
    if skills_data.get("$schema") != "https://schemas.agentskills.io/discovery/0.2.0/schema.json":
        fail("agent-skills/index.json invalid $schema")
    for skill in skills_data.get("skills", []):
        digest = skill.get("digest", "")
        if not SHA256_RE.match(digest):
            fail(f"Skill {skill.get('name')} invalid digest format: {digest}")
        target = resolve_local_path(skill.get("url", ""), skills_path)
        if target is None or not target.exists():
            fail(f"Skill {skill.get('name')} missing file: {skill.get('url')}")
            continue
        actual = f"sha256:{hashlib.sha256(target.read_bytes()).hexdigest()}"
        if actual != digest:
            fail(f"Skill {skill.get('name')} digest mismatch: expected {digest}, actual {actual}")

    # 6. Validate XML files
    for rel in ["sitemap.xml", "schemamap.xml"]:
        p = ROOT / rel
        if not p.exists():
            fail(f"Missing XML file: {rel}")
            continue
        try:
            tree = ET.parse(p)
            for loc in tree.getroot().iter():
                if loc.tag.endswith("loc") and loc.text:
                    target = resolve_local_path(loc.text.strip(), p)
                    if target is not None and not target.exists():
                        fail(f"{rel} broken loc: {loc.text.strip()}")
        except Exception as exc:
            fail(f"Invalid XML in {rel}: {exc}")

    # 7. Validate HTML structure, JSON-LD, and internal links
    for rel in HTML_PAGES:
        p = ROOT / rel
        if not p.exists():
            fail(f"Missing HTML page: {rel}")
            continue
        raw = p.read_text(encoding="utf-8")
        parser = PageStructureChecker()
        parser.feed(raw)
        for e in parser.errors:
            fail(f"{rel}: {e}")
        for landmark in ("header", "nav", "main", "footer"):
            if parser.counts[landmark] < 1:
                fail(f"{rel}: missing <{landmark}> landmark")
        if parser.counts["h1"] != 1:
            fail(f"{rel}: expected 1 <h1>, got {parser.counts['h1']}")
        for link in parser.local_links:
            target = resolve_local_path(link, p)
            if target is not None and not target.exists():
                fail(f"{rel}: broken local reference '{link}' -> {target}")
        if rel != "404.html":
            blocks = re.findall(r'<script\s+type="application/ld\+json">(.*?)</script>', raw, re.DOTALL)
            if not blocks:
                fail(f"{rel}: missing JSON-LD block")
            for idx, blk in enumerate(blocks):
                try:
                    json.loads(blk)
                except Exception as exc:
                    fail(f"{rel}: invalid JSON-LD block[{idx}]: {exc}")

    # 8. Check Markdown & llms.txt internal links
    for rel in [
        "llms.txt",
        "llms-full.txt",
        "llms.md",
        "about/llms.txt",
        "magazines/llms.txt",
        "index.md",
        "about.md",
        "contact.md",
        "privacy.md",
        "magazines/index.md",
        "magazines/rules.md",
        "magazines/unclassified.md",
    ]:
        p = ROOT / rel
        if not p.exists():
            fail(f"Missing Markdown/text file: {rel}")
            continue
        text = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\]\(([^)\s]+)\)", text):
            link = m.group(1)
            target = resolve_local_path(link, p)
            if target is not None and not target.exists():
                fail(f"{rel}: broken link '{link}' -> {target}")

    # 9. Check .nojekyll & robots.txt
    if not (ROOT / ".nojekyll").exists():
        fail("Missing .nojekyll (required for GitHub Pages to serve .well-known/)")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    for token in (
        "Content-Signal: search=yes, ai-input=yes, ai-train=yes",
        f"Sitemap: {ORIGIN}/sitemap.xml",
        f"schemamap: {ORIGIN}/schemamap.xml",
        f"Agentmap: {ORIGIN}/.well-known/ard.json",
    ):
        if token not in robots:
            fail(f"robots.txt missing directive: {token}")

    if errors:
        print(f"FAIL ({len(errors)} issues):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"PASS: 195 publications, 7 unclassified, {len(HTML_PAGES)} HTML pages, "
        f"0 broken links, 0 stray tags, 0 my-x-friends/Unicode remnants, all SHA-256 digests match."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and check AgentReady static assets.")
    parser.add_argument("--check", action="store_true", help="Run full validation after generating assets.")
    parser.add_argument("--check-only", action="store_true", help="Run validation without rewriting files.")
    args = parser.parse_args()

    if not args.check_only:
        write_all()
    if args.check or args.check_only:
        return check_all()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
