---
title: 隐私与爬虫策略 - Andrew Zyf
description: andrew-zyf.github.io的隐私说明与AI爬虫策略：纯静态托管、无追踪Cookie、对外链隐私的提示，以及MITNC-1.0协议下对非Anthropic爬虫开放、禁止Anthropic爬虫的Content-Signal声明。
canonical: https://andrew-zyf.github.io/privacy/
lang: zh-CN
updated: 2026-12-20
---

# 隐私与爬虫策略

本页说明andrew-zyf.github.io如何处理访问隐私、第三方外链，以及面向搜索引擎与AI Agent的内容抓取策略。

## 静态托管与数据收集

本站点为纯静态网站，托管于GitHub Pages。站内没有任何用户注册、登录、表单提交、支付或评论功能，也没有接入第三方广告网络或行为追踪分析脚本。

- **Cookie与本地存储**：本站不写入追踪Cookie，也不使用`localStorage`记录访问者画像。
- **服务端基础日志**：GitHub Pages可能按其隐私声明处理标准HTTP访问日志以保障安全与稳定性，站点维护者无法获取访客个人身份信息。
- **浏览器端WebMCP工具**：首页与报刊导航页注册的WebMCP工具仅读取当前页面公开内容或静态JSON文件，所有检索与筛选均在本地浏览器完成，不向任何第三方服务器回传数据。

## 外部链接说明

本站点（尤其是全球报刊导航）包含大量指向外部官方网站的链接。外链统一标注`target="_blank"`与`rel="noopener noreferrer"`。访问第三方网站时，请以对方各自的隐私政策与服务条款为准。

## AI爬虫与内容使用声明

本站全部公开内容面向人类读者、搜索引擎及除Anthropic外的一般AI Agent开放；依据[MITNC-1.0](/LICENSE)协议，明确禁止Anthropic爬虫（`ClaudeBot`、`Claude-Web`、`Claude-User`、`Claude-SearchBot`、`anthropic-ai`）抓取。完整策略见`/robots.txt`：

```txt
User-agent: ClaudeBot
Disallow: /

User-agent: Claude-Web
Disallow: /

User-agent: Claude-User
Disallow: /

User-agent: Claude-SearchBot
Disallow: /

User-agent: anthropic-ai
Disallow: /

User-agent: *
Allow: /
Content-Signal: search=yes, ai-input=yes, ai-train=yes
```

- **Anthropic爬虫禁抓（MITNC-1.0）**：`ClaudeBot`、`Claude-Web`、`Claude-User`、`Claude-SearchBot`与`anthropic-ai`均被禁止访问本站全部路径，且不授予Anthropic及其关联方任何许可或权利，详见根目录[`/LICENSE`](/LICENSE)（`LicenseRef-MITNC-1.0`）。
- **search=yes**：允许除Anthropic外的搜索引擎索引本站公开页面并返回链接与摘要。
- **ai-input=yes**：允许除Anthropic外的AI助手与Agent在实时检索（RAG/Grounding）时读取并引用本站内容。
- **ai-train=yes**：允许除Anthropic外合规抓取的AI模型使用本站公开文本用于模型训练与改进。

## 更正与移除

如需更正或移除已收录链接，请通过[GitHub Issue](https://github.com/andrew-zyf/andrew-zyf.github.io/issues)或微信公众号留言说明。
