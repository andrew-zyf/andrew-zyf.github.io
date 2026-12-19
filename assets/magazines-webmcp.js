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

    function parseEntriesFromDom() {
        return Array.from(document.querySelectorAll(".publication")).map((el) => {
            let topics = {};
            try {
                topics = JSON.parse(el.dataset.topics || "{}");
            } catch {
                topics = {};
            }
            return {
                name: (el.querySelector("h2")?.textContent || "").trim(),
                translation: (el.querySelector(".translation")?.textContent || "").trim(),
                url: el.href,
                region: el.dataset.region || "",
                country: el.dataset.country || "",
                scope: el.dataset.scope || "",
                formats: (el.dataset.formats || "").split("|").filter(Boolean),
                topics,
                searchText: (el.dataset.search || "").toLowerCase(),
                hidden: el.hidden
            };
        });
    }

    function setSelectValue(selector, value) {
        const select = document.querySelector(selector);
        if (!select) return false;
        const target = typeof value === "string" && value.trim() ? value.trim() : "全部";
        const exists = Array.from(select.options).some((opt) => opt.value === target);
        if (!exists) return false;
        select.value = target;
        select.dispatchEvent(new Event("change", { bubbles: true }));
        return true;
    }

    const tools = [
        {
            name: "search_publications",
            title: "Search Publications (Read-Only)",
            description: "Search the 195 curated publications currently loaded on this page without modifying the visible UI filter state.",
            inputSchema: {
                type: "object",
                properties: {
                    query: {
                        type: "string",
                        description: "Optional keyword matching title, Chinese translation, URL, country, or topic."
                    },
                    region: {
                        type: "string",
                        description: "Optional region value (for example: 北美洲, 欧洲, 亚洲)."
                    },
                    country: {
                        type: "string",
                        description: "Optional country value (for example: 美国, 英国, 中国)."
                    },
                    topic: {
                        type: "string",
                        description: "Optional primary or secondary topic (for example: 科技互联网, 新闻资讯, 智库政策)."
                    },
                    format: {
                        type: "string",
                        description: "Optional format value (for example: 新闻媒体, 杂志期刊, 博客专栏)."
                    },
                    limit: {
                        type: "integer",
                        minimum: 1,
                        maximum: 50,
                        description: "Maximum number of matched entries to return (default 15)."
                    }
                },
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async (input = {}) => {
                const entries = parseEntriesFromDom();
                const query = typeof input.query === "string" ? input.query.trim().toLowerCase() : "";
                const words = query.split(/\s+/).filter(Boolean);
                const region = typeof input.region === "string" ? input.region.trim() : "";
                const country = typeof input.country === "string" ? input.country.trim() : "";
                const topic = typeof input.topic === "string" ? input.topic.trim() : "";
                const fmt = typeof input.format === "string" ? input.format.trim() : "";
                const rawLimit = Number.isInteger(input.limit) ? input.limit : 15;
                const limit = Math.max(1, Math.min(50, rawLimit));

                const matched = entries.filter((entry) => {
                    if (region && entry.region !== region) return false;
                    if (country && entry.country !== country) return false;
                    if (topic && !Object.prototype.hasOwnProperty.call(entry.topics, topic)) return false;
                    if (fmt && !entry.formats.includes(fmt)) return false;
                    if (words.length > 0 && !words.every((w) => entry.searchText.includes(w))) return false;
                    return true;
                });

                return formatResult({
                    totalCount: entries.length,
                    matchedCount: matched.length,
                    returnedCount: Math.min(matched.length, limit),
                    publications: matched.slice(0, limit).map(({ searchText, hidden, ...rest }) => rest)
                });
            }
        },
        {
            name: "filter_publications",
            title: "Filter Publications on Page",
            description: "Update the interactive search box and dropdown filters on /magazines/ so the visible list reflects the requested criteria, then return the resulting count and top matches.",
            inputSchema: {
                type: "object",
                properties: {
                    query: {
                        type: "string",
                        description: "Search input text; empty string clears the search box."
                    },
                    region: {
                        type: "string",
                        description: "Region dropdown option (use 全部 for all)."
                    },
                    country: {
                        type: "string",
                        description: "Country dropdown option (applied after region update)."
                    },
                    coverage: {
                        type: "string",
                        description: "Coverage scope dropdown option (国际性, 全国性, 地方性, 专题/社区, or 全部)."
                    },
                    topic: {
                        type: "string",
                        description: "Topic dropdown option (use 全部 for all)."
                    },
                    subcategory: {
                        type: "string",
                        description: "Subcategory dropdown option (applied after topic update)."
                    },
                    format: {
                        type: "string",
                        description: "Content format dropdown option (use 全部 for all)."
                    },
                    limit: {
                        type: "integer",
                        minimum: 1,
                        maximum: 50,
                        description: "Maximum number of visible matches to include in the returned summary (default 15)."
                    }
                },
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: false
            },
            execute: async (input = {}) => {
                const warnings = [];
                if (typeof input.region === "string" && !setSelectValue("#region-filter", input.region)) {
                    warnings.push(`Unknown region option: ${input.region}`);
                }
                if (typeof input.country === "string" && !setSelectValue("#country-filter", input.country)) {
                    warnings.push(`Unknown country option: ${input.country}`);
                }
                if (typeof input.coverage === "string" && !setSelectValue("#coverage-filter", input.coverage)) {
                    warnings.push(`Unknown coverage option: ${input.coverage}`);
                }
                if (typeof input.topic === "string" && !setSelectValue("#topic-filter", input.topic)) {
                    warnings.push(`Unknown topic option: ${input.topic}`);
                }
                if (typeof input.subcategory === "string" && !setSelectValue("#subcategory-filter", input.subcategory)) {
                    warnings.push(`Unknown subcategory option: ${input.subcategory}`);
                }
                if (typeof input.format === "string" && !setSelectValue("#format-filter", input.format)) {
                    warnings.push(`Unknown format option: ${input.format}`);
                }
                const searchInput = document.querySelector("#search");
                if (searchInput && typeof input.query === "string") {
                    searchInput.value = input.query;
                    searchInput.dispatchEvent(new Event("input", { bubbles: true }));
                }

                const visible = parseEntriesFromDom().filter((entry) => !entry.hidden);
                const rawLimit = Number.isInteger(input.limit) ? input.limit : 15;
                const limit = Math.max(1, Math.min(50, rawLimit));
                const statusText = (document.querySelector("#count")?.textContent || "").trim();

                return formatResult({
                    statusText,
                    visibleCount: visible.length,
                    warnings,
                    publications: visible.slice(0, limit).map(({ searchText, hidden, ...rest }) => rest)
                });
            }
        },
        {
            name: "reset_publication_filters",
            title: "Reset Publication Filters",
            description: "Click the reset button to clear search text and restore all dropdown filters on /magazines/ to their default values.",
            inputSchema: {
                type: "object",
                properties: {},
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: false
            },
            execute: async () => {
                const resetBtn = document.querySelector("#reset-filters");
                if (resetBtn) resetBtn.click();
                const visibleCount = parseEntriesFromDom().filter((entry) => !entry.hidden).length;
                const statusText = (document.querySelector("#count")?.textContent || "").trim();
                return formatResult({
                    statusText,
                    visibleCount
                });
            }
        },
        {
            name: "get_directory_taxonomy",
            title: "Get Directory Taxonomy",
            description: "Return all unique filter values (regions, countries, coverage scopes, topics, subcategories, and formats) available in this publications directory.",
            inputSchema: {
                type: "object",
                properties: {},
                additionalProperties: false
            },
            annotations: {
                readOnlyHint: true
            },
            execute: async () => {
                const entries = parseEntriesFromDom();
                const regions = [...new Set(entries.map((e) => e.region).filter(Boolean))];
                const countries = [...new Set(entries.map((e) => e.country).filter(Boolean))];
                const scopes = [...new Set(entries.map((e) => e.scope).filter(Boolean))];
                const formats = [...new Set(entries.flatMap((e) => e.formats).filter(Boolean))];
                const topicsMap = {};
                for (const entry of entries) {
                    for (const [topic, subs] of Object.entries(entry.topics)) {
                        if (!topicsMap[topic]) topicsMap[topic] = new Set();
                        for (const sub of subs) topicsMap[topic].add(sub);
                    }
                }
                const topics = Object.fromEntries(
                    Object.entries(topicsMap).map(([k, v]) => [k, [...v]])
                );
                return formatResult({
                    totalCount: entries.length,
                    regions,
                    countries,
                    scopes,
                    formats,
                    topics
                });
            }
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
