#!/usr/bin/env python3
"""从 topics.yaml 生成 README.md 中的专题全表（序号 + 文档 ID + 标题）。"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re

import yaml

ROOT = Path(__file__).resolve().parents[1]
YAML_PATH = ROOT / "docs/topics/_meta/topics.yaml"
README_PATH = ROOT / "README.md"

TIER_KEYS = {"p0", "p1", "p2"}
MARKER_START = "<!-- QUESTION_TABLE_START -->"
MARKER_END = "<!-- QUESTION_TABLE_END -->"

DOMAINS = yaml.safe_load((ROOT / "docs/topics/_meta/navigation.yaml").read_text(encoding="utf-8"))["domains"]


def domain_items(domain: dict, by_dir: dict[str, list[dict]]):
    for directory in domain["modules"]:
        for path, items in by_dir.items():
            if path == directory or path.startswith(directory + "/"):
                yield from items


def iter_questions(node, chain: list[str] | None = None):
    chain = chain or []
    if isinstance(node, list):
        for item in node:
            if isinstance(item, dict) and "id" in item:
                yield item, chain
    elif isinstance(node, dict):
        for key, value in node.items():
            if key in TIER_KEYS:
                yield from iter_questions(value, chain)
            else:
                yield from iter_questions(value, chain + [key])


def escape_table_cell(text: str) -> str:
    return text.replace("|", "\\|")


def build_table(by_key: dict[str, list[dict]]) -> str:
    lines: list[str] = []
    total = sum(len(items) for items in by_key.values())

    lines.append(MARKER_START)
    lines.append(f"## 专题全表（{total} 篇）")
    lines.append("")
    lines.append(
        "> 按 **后端与系统工程 → 智能合约与协议开发 → Web3 基础设施 → 交易与资金系统 → AI 应用与 Agent 工程** 排列；"
        "文档 ID（如 `S-CONC-01`）。点击标题可跳转至 Markdown 正文。"
    )
    lines.append("")

    seq = 0
    for domain in DOMAINS:
        group_name = domain["title"]
        lines.append(f"### {group_name}")
        lines.append("")
        lines.append("| 序号 | 文档 ID | 标题 |")
        lines.append("|------|------|------|")
        for item in domain_items(domain, by_key):
            seq += 1
            qid = item["id"]
            title = escape_table_cell(item["title"])
            link = f"./docs/topics/{item['file']}"
            lines.append(f"| {seq} | `{qid}` | [{title}]({link}) |")
        lines.append("")

    lines.append(MARKER_END)
    return "\n".join(lines) + "\n"


def patch_readme(table_block: str, by_key: dict[str, list[dict]]) -> None:
    readme = README_PATH.read_text(encoding="utf-8")
    if MARKER_START in readme and MARKER_END in readme:
        before = readme.split(MARKER_START)[0]
        after = readme.split(MARKER_END)[1]
        new_readme = before + table_block + after.lstrip("\n")
    else:
        anchor = "## 可运行代码"
        if anchor not in readme:
            raise SystemExit(f"README anchor not found: {anchor}")
        new_readme = readme.replace(anchor, table_block + "\n" + anchor)
    # Summary counts use the same metadata as the table, so adding a topic cannot
    # leave the module/group overview silently stale.
    total = sum(len(items) for items in by_key.values())
    new_readme = re.sub(r"\*\*\d+ 篇正文\*\*", f"**{total} 篇正文**", new_readme)
    new_readme = re.sub(r"校验 \d+ 篇正文", f"校验 {total} 篇正文", new_readme)
    for domain in DOMAINS:
        group = domain["title"]
        count = sum(1 for _ in domain_items(domain, by_key))
        pattern = rf"^(\| \*\*{re.escape(group)}\*\* \| [^\n]*? \| )\d+( \|)$"
        new_readme = re.sub(pattern, lambda m: f"{m[1]}{count}{m[2]}", new_readme, flags=re.MULTILINE)
    counts_by_dir: dict[str, int] = defaultdict(int)
    for items in by_key.values():
        for item in items:
            directory = str(Path(item["file"]).parent)
            counts_by_dir[directory] += 1
            if directory.startswith("middleware/"):
                counts_by_dir["middleware"] += 1
    for directory, count in counts_by_dir.items():
        pattern = rf"^(\| \[[^\n]+?\]\(\./docs/topics/{re.escape(directory)}/index\.md\) \| )\d+( \|[^\n]*)$"
        new_readme = re.sub(pattern, lambda m: f"{m[1]}{count}{m[2]}", new_readme, flags=re.MULTILINE)
    for label, key in [("MySQL", "mysql"), ("PostgreSQL", "postgresql"), ("Redis", "redis"),
                       ("Kafka", "kafka"), ("RocketMQ", "rocketmq"), ("RabbitMQ", "rabbitmq"),
                       ("ES", "elasticsearch"), ("分布式事务", "distributed")]:
        new_readme = re.sub(rf"{label}\(\d+\)", f"{label}({len(by_key.get('middleware/' + key, []))})", new_readme)
    README_PATH.write_text(new_readme, encoding="utf-8")


def main() -> None:
    data = yaml.safe_load(YAML_PATH.read_text(encoding="utf-8"))
    by_key: dict[str, list[dict]] = defaultdict(list)
    for item, _chain in iter_questions(data):
        if item.get("status") == "published":
            by_key[str(Path(item["file"]).parent)].append(item)

    table_block = build_table(by_key)
    patch_readme(table_block, by_key)
    total = table_block.count("| `S-")
    print(f"Updated {README_PATH.relative_to(ROOT)} ({total} topics)")


if __name__ == "__main__":
    main()
