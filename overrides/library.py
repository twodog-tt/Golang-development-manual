"""Presentation data for the library theme; Markdown remains the content source."""
from __future__ import annotations

from pathlib import Path
import re

import yaml
from mkdocs.structure.toc import AnchorLink


def _topics(node):
    if isinstance(node, list):
        yield from (item for item in node if isinstance(item, dict) and "id" in item)
    elif isinstance(node, dict):
        for value in node.values():
            yield from _topics(value)


def on_config(config):
    root = Path(config.config_file_path).parent
    source = root / "docs/topics/_meta/topics.yaml"
    topics = {item["id"]: item for item in _topics(yaml.safe_load(source.read_text()))
              if item.get("status") == "published"}
    evidence = yaml.safe_load((source.parent / "role-evidence.yaml").read_text())
    domains = yaml.safe_load((source.parent / "navigation.yaml").read_text())["domains"]
    for topic in topics.values():
        directory = str(Path(topic["file"]).parent)
        owners = [domain for domain in domains for module in domain["modules"]
                  if directory == module or directory.startswith(module + "/")]
        if len(owners) != 1:
            raise ValueError(f'{topic["id"]} must belong to exactly one engineering domain')
    config.extra["library"] = {
        "count": len(topics),
        "reviewed_at": evidence.get("reviewed_at", evidence["updated_at"]),
        "topics": topics,
        "domains": domains,
        "featured": [
            {"id": qid, "label": label, "description": description}
            for qid, label, description in [
                ("S-SOLID-14", "合约", "资金托管、签名结算、超时退款与攻击测试。"),
                ("S-SOLID-09", "合约", "从编译配置到部署脚本与可复现制品。"),
                ("S-SOLID-10", "合约", "EIP-712 域隔离、授权撤销与防重放。"),
                ("S-SOLID-12", "合约", "资产负债、份额舍入与协议不变量。"),
            ] if qid in topics
        ],
    }
    return config


def on_env(env, config, files):
    def nav_title(value):
        return re.sub(r"^\d{2}\s+(?!分钟)", "", str(value)).split("：", 1)[0]
    env.filters["library_nav_title"] = nav_title
    return env


def on_page_content(html, page, config, files):
    if not page.meta.get("id"):
        return html
    # Keep the Markdown heading, anchor and TOC intact. Only attach presentation
    # classes and split its editable text; no article is rewritten on disk.
    heading = re.search(r"<h1(?P<attrs>[^>]*)>(?P<text>.*?)</h1>", html, re.S)
    if heading:
        text = heading["text"]
        text, separator, subtitle = text.partition("：")
        if separator:
            replacement = (f'<h1{heading["attrs"]} class="library-article-title">'
                           f'<span class="library-title-main">{text}</span>'
                           f'<span class="library-title-subtitle"><span class="library-title-separator">：</span>{subtitle}</span></h1>')
        else:
            replacement = f'<h1{heading["attrs"]} class="library-article-title">{text}</h1>'
        html = html[:heading.start()] + replacement + html[heading.end():]
    # The initial summary reads as a quiet editorial callout, regardless of
    # whether the existing source uses a blockquote or an admonition.
    html = re.sub(r'(<h2[^>]*>30 秒版.*?</h2>)\s*<blockquote>',
                  r'<blockquote class="library-summary">\1', html, count=1, flags=re.S)
    return html


def on_page_context(context, page, config, nav):
    library = config.extra["library"]
    if page.is_homepage:
        page.toc.items[:] = [AnchorLink("工程知识库", "go-agent-web3", 1)]
    module_index = next((p for p in nav.pages if p.url == str(Path(page.url).parent) + "/"), None)
    qid = page.meta.get("id")
    context["library_article"] = bool(qid)
    context["library_module"] = module_index
    context["library_reviewed_at"] = str(page.meta.get("reviewed_at", library["reviewed_at"]))
    context["library_tag_labels"] = {
        "ledger": "资金账本", "postgresql": "PostgreSQL", "double-entry": "双分录",
        "idempotency": "幂等", "reconciliation": "对账", "agent": "Agent",
        "evaluation": "评测", "regression": "回归", "safety": "安全",
    }

    # Render the same domain sections generated from navigation.yaml.
    tree = next((item for item in nav.items if item.title == "工程专题"), None)
    if tree:
        context["library_shelves"] = [
            {"title": group.title, "children": group.children, "active": group.active}
            for group in tree.children
        ]
    else:
        context["library_shelves"] = []

    pages_by_source = {p.file.src_uri: p for p in nav.pages}
    context["library_domains"] = [
        {**domain, "links": [{**link, "url": pages_by_source[link["file"]].url} for link in domain["links"]]}
        for domain in library["domains"]
    ]

    featured = []
    for item in library["featured"]:
        topic = library["topics"][item["id"]]
        target = next((p for p in nav.pages if p.file.src_uri == "topics/" + topic["file"]), None)
        if target:
            featured.append({**item, "url": target.url + ("#payment-e2e" if item["id"] == "S-PAY-08" else ""), "title": ({"S-AI-15": "Agent 评测与发布门禁", "S-PAY-08": "支付到 DeFi 端到端实战"}.get(item["id"], topic["title"].split("：", 1)[0])),
                             "date": str(target.meta.get("reviewed_at", library["reviewed_at"]))})
    context["library_featured"] = featured
    return context
