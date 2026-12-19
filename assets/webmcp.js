(() => {
    "use strict";

    function getModelContext() {
        if (typeof document !== "undefined" && document.modelContext && typeof document.modelContext.registerTool === "function") {
            return document.modelContext;
        }
        if (typeof navigator !== "undefined" && navigator.modelContext && typeof navigator.modelContext.registerTool === "function") {
            return navigator.modelContext;
        }
        return null;
    }

    function readJsonLd() {
        const script = document.querySelector('script[type="application/ld+json"]');
        if (!script || !script.textContent) return null;
        try {
            return JSON.parse(script.textContent);
        } catch {
            return null;
        }
    }

    function readFocusAreas() {
        const groups = Array.from(document.querySelectorAll("[data-focus-group]"));
        return groups.map((group) => ({
            id: group.getAttribute("data-focus-group") || "",
            title: (group.querySelector("h3")?.textContent || "").trim(),
            description: (group.querySelector("p")?.textContent || "").trim(),
            items: Array.from(group.querySelectorAll(".skill-tag")).map((tag) => tag.textContent.trim())
        }));
    }

    function formatResult(payload) {
        return {
            content: [
                {
                    type: "text",
                    text: JSON.stringify(payload, null, 2)
                }
            ],
            structuredContent: payload
        };
    }

    const tools = [
        {
            name: "get_profile_summary",
            title: "Get Profile Summary",
            description: "Return Andrew Zyf's public profile summary from this homepage, including name, location, positioning, focus areas, social links, and canonical site routes.",
            inputSchema: {
                type: "object",
                properties: {},
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async () => {
                const jsonLd = readJsonLd();
                const graph = Array.isArray(jsonLd?.["@graph"]) ? jsonLd["@graph"] : [];
                const person = graph.find((node) => node && node["@type"] === "Person") || {};
                const focusAreas = readFocusAreas();
                return formatResult({
                    name: person.name || "Andrew Zyf",
                    url: person.url || "https://andrew-zyf.github.io/",
                    location: person.address ? [person.address.addressLocality, person.address.addressRegion, person.address.addressCountry].filter(Boolean).join(", ") : "Shenzhen, Guangdong, CN",
                    description: person.description || (document.querySelector('meta[name="description"]')?.content || ""),
                    sameAs: Array.isArray(person.sameAs) ? person.sameAs : [],
                    wechatOfficialAccount: "AI & FPGA",
                    focusAreas,
                    routes: {
                        home: "https://andrew-zyf.github.io/",
                        about: "https://andrew-zyf.github.io/about/",
                        contact: "https://andrew-zyf.github.io/contact/",
                        privacy: "https://andrew-zyf.github.io/privacy/",
                        magazines: "https://andrew-zyf.github.io/magazines/"
                    }
                });
            }
        },
        {
            name: "query_focus_areas",
            title: "Query Focus Areas",
            description: "Filter Andrew Zyf's research focus areas (Physical AI compute platforms, development tools and AI software stacks, and application domains) by category or keyword.",
            inputSchema: {
                type: "object",
                properties: {
                    category: {
                        type: "string",
                        enum: ["all", "platforms", "toolchain", "applications"],
                        description: "Category ID to filter: all, platforms, toolchain, or applications."
                    },
                    keyword: {
                        type: "string",
                        description: "Optional case-insensitive keyword to match against group title, description, or tags."
                    }
                },
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async (input = {}) => {
                const category = typeof input.category === "string" ? input.category : "all";
                const keyword = typeof input.keyword === "string" ? input.keyword.trim().toLowerCase() : "";
                const groups = readFocusAreas().filter((group) => {
                    if (category !== "all" && group.id !== category) return false;
                    if (!keyword) return true;
                    const haystack = [group.title, group.description, ...group.items].join(" ").toLowerCase();
                    return haystack.includes(keyword);
                });
                return formatResult({
                    category,
                    keyword,
                    count: groups.length,
                    groups
                });
            }
        },
        {
            name: "search_publications",
            title: "Search Global Publications Directory",
            description: "Search the curated global publications directory (195 newspapers, magazines, journals, think tanks, and columns) served at /magazines/publications.json.",
            inputSchema: {
                type: "object",
                properties: {
                    query: {
                        type: "string",
                        description: "Optional keyword matching publication name, Chinese translation, URL, country, or topic."
                    },
                    region: {
                        type: "string",
                        description: "Optional region filter (for example: 北美洲, 欧洲, 亚洲)."
                    },
                    country: {
                        type: "string",
                        description: "Optional country filter (for example: 美国, 英国, 中国)."
                    },
                    topic: {
                        type: "string",
                        description: "Optional topic filter (for example: 科技互联网, 新闻资讯, 智库政策)."
                    },
                    format: {
                        type: "string",
                        description: "Optional format filter (for example: 新闻媒体, 杂志期刊, 博客专栏)."
                    },
                    limit: {
                        type: "integer",
                        minimum: 1,
                        maximum: 50,
                        description: "Maximum number of publications to return (default 10, max 50)."
                    }
                },
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async (input = {}) => {
                const response = await fetch("/magazines/publications.json", {
                    headers: { Accept: "application/json" }
                });
                if (!response.ok) {
                    throw new Error(`Failed to fetch publications.json: HTTP ${response.status}`);
                }
                const data = await response.json();
                const items = Array.isArray(data.publications) ? data.publications : [];
                const query = typeof input.query === "string" ? input.query.trim().toLowerCase() : "";
                const words = query.split(/\s+/).filter(Boolean);
                const region = typeof input.region === "string" ? input.region.trim() : "";
                const country = typeof input.country === "string" ? input.country.trim() : "";
                const topic = typeof input.topic === "string" ? input.topic.trim() : "";
                const fmt = typeof input.format === "string" ? input.format.trim() : "";
                const rawLimit = Number.isInteger(input.limit) ? input.limit : 10;
                const limit = Math.max(1, Math.min(50, rawLimit));

                const matches = items.filter((item) => {
                    if (region && item.region !== region) return false;
                    if (country && item.country !== country) return false;
                    if (topic && !(item.topics && Object.prototype.hasOwnProperty.call(item.topics, topic))) return false;
                    if (fmt && !(Array.isArray(item.formats) && item.formats.includes(fmt))) return false;
                    if (words.length > 0) {
                        const haystack = [
                            item.name,
                            item.translation,
                            item.url,
                            item.region,
                            item.country,
                            item.scope,
                            ...(item.formats || []),
                            ...Object.keys(item.topics || {}),
                            ...Object.values(item.topics || {}).flat()
                        ].join(" ").toLowerCase();
                        return words.every((word) => haystack.includes(word));
                    }
                    return true;
                });

                return formatResult({
                    totalDirectoryCount: items.length,
                    matchedCount: matches.length,
                    returnedCount: Math.min(matches.length, limit),
                    directoryUrl: "https://andrew-zyf.github.io/magazines/",
                    publications: matches.slice(0, limit)
                });
            }
        },
        {
            name: "list_site_pages",
            title: "List Site Pages & Navigation Tree",
            description: "Return the complete navigation tree of HTML pages on andrew-zyf.github.io with their titles, summaries, and corresponding Markdown or JSON alternatives.",
            inputSchema: {
                type: "object",
                properties: {
                    section: {
                        type: "string",
                        enum: ["all", "profile", "magazines"],
                        description: "Optional section filter: all, profile, or magazines."
                    }
                },
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async (input = {}) => {
                const section = typeof input.section === "string" ? input.section : "all";
                const pages = [
                    {
                        section: "profile",
                        title: "Home",
                        url: "https://andrew-zyf.github.io/",
                        markdownUrl: "https://andrew-zyf.github.io/index.md",
                        summary: "Personal profile and 3 Physical AI / FPGA / SoC focus area cards."
                    },
                    {
                        section: "profile",
                        title: "About",
                        url: "https://andrew-zyf.github.io/about/",
                        markdownUrl: "https://andrew-zyf.github.io/about.md",
                        summary: "Research focus across heterogeneous compute platforms, toolchains, and edge applications."
                    },
                    {
                        section: "profile",
                        title: "Contact",
                        url: "https://andrew-zyf.github.io/contact/",
                        markdownUrl: "https://andrew-zyf.github.io/contact.md",
                        summary: "Public contact channels: GitHub, X (@andrew_zyf), WeChat AI & FPGA."
                    },
                    {
                        section: "profile",
                        title: "Privacy and Crawler Policy",
                        url: "https://andrew-zyf.github.io/privacy/",
                        markdownUrl: "https://andrew-zyf.github.io/privacy.md",
                        summary: "Zero-tracking static hosting note and open Content-Signal crawler policy."
                    },
                    {
                        section: "magazines",
                        title: "Global Publications Directory",
                        url: "https://andrew-zyf.github.io/magazines/",
                        markdownUrl: "https://andrew-zyf.github.io/magazines/index.md",
                        jsonUrl: "https://andrew-zyf.github.io/magazines/publications.json",
                        summary: "Interactive directory of 195 curated global newspapers, magazines, journals, think tanks, and columns."
                    },
                    {
                        section: "magazines",
                        title: "Directory Classification and Sorting Rules",
                        url: "https://andrew-zyf.github.io/magazines/rules.html",
                        markdownUrl: "https://andrew-zyf.github.io/magazines/rules.md",
                        summary: "6-dimensional taxonomy, filtering rules, and editorial recommendation order."
                    },
                    {
                        section: "magazines",
                        title: "Unclassified Backup List",
                        url: "https://andrew-zyf.github.io/magazines/unclassified.html",
                        markdownUrl: "https://andrew-zyf.github.io/magazines/unclassified.md",
                        summary: "7 unclassified websites kept as backup."
                    }
                ].filter((page) => section === "all" || page.section === section);
                return formatResult({
                    section,
                    count: pages.length,
                    pages
                });
            }
        },
        {
            name: "get_site_resources",
            title: "Get Machine-Readable Site Resources",
            description: "List all AgentReady machine-readable discovery, markdown, sitemap, schema feed, JSON data, and skill resources published by andrew-zyf.github.io.",
            inputSchema: {
                type: "object",
                properties: {},
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async () => formatResult({
                origin: "https://andrew-zyf.github.io",
                standard: "AgentReady v2.0.1",
                resources: {
                    llmsTxt: "https://andrew-zyf.github.io/llms.txt",
                    llmsFullTxt: "https://andrew-zyf.github.io/llms-full.txt",
                    llmsMd: "https://andrew-zyf.github.io/llms.md",
                    magazinesLlmsTxt: "https://andrew-zyf.github.io/magazines/llms.txt",
                    indexMarkdown: "https://andrew-zyf.github.io/index.md",
                    aboutMarkdown: "https://andrew-zyf.github.io/about.md",
                    contactMarkdown: "https://andrew-zyf.github.io/contact.md",
                    privacyMarkdown: "https://andrew-zyf.github.io/privacy.md",
                    magazinesMarkdown: "https://andrew-zyf.github.io/magazines/index.md",
                    publicationsJson: "https://andrew-zyf.github.io/magazines/publications.json",
                    sitemapXml: "https://andrew-zyf.github.io/sitemap.xml",
                    schemamapXml: "https://andrew-zyf.github.io/schemamap.xml",
                    robotsTxt: "https://andrew-zyf.github.io/robots.txt",
                    ardCatalog: "https://andrew-zyf.github.io/.well-known/ard.json",
                    aiCatalog: "https://andrew-zyf.github.io/.well-known/ai-catalog.json",
                    agentSkillsIndex: "https://andrew-zyf.github.io/.well-known/agent-skills/index.json",
                    siteSchemaFeed: "https://andrew-zyf.github.io/feeds/site.jsonl",
                    publicationsSchemaFeed: "https://andrew-zyf.github.io/feeds/publications.jsonl"
                }
            })
        }
    ];

    function registerAll() {
        const mc = getModelContext();
        if (!mc) return;
        for (const tool of tools) {
            try {
                const res = mc.registerTool(tool);
                if (res && typeof res.catch === "function") {
                    res.catch(() => {});
                }
            } catch {
                // Ignore unsupported host errors so standard browsers stay clean.
            }
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", registerAll, { once: true });
    } else {
        registerAll();
    }
})();
