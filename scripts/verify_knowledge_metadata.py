#!/usr/bin/env python3
"""校验专题元数据、领域优先级、证据标签、正文与 tip 禁止词的一致性。"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOPICS_META_PATH = ROOT / "docs/topics/_meta/topics.yaml"
ROLE_EVIDENCE_PATH = ROOT / "docs/topics/_meta/role-evidence.yaml"
TOPICS_DIR = ROOT / "docs/topics"
TIER_KEYS = {"p0", "p1", "p2"}

# tip/note/warning/abstract 导航文案禁止求职口吻（正文论述区不套用）
ADMONITION_BAN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("岗位 P0", re.compile(r"岗位\s*P0")),
    ("目标岗位", re.compile(r"目标岗位")),
    ("JD 含", re.compile(r"JD\s*含")),
    ("必问", re.compile(r"必问")),
    ("简历", re.compile(r"简历")),
    ("面试", re.compile(r"面试")),
)
ADMONITION_RE = re.compile(
    r"^!!!\s+(tip|note|warning|abstract)\b[^\n]*\n((?:[ \t]+.*\n|^\n)*)",
    re.MULTILINE,
)


def iter_questions(
    node: Any,
    tier: str | None = None,
    chain: tuple[str, ...] = (),
) -> Iterable[tuple[str | None, tuple[str, ...], dict[str, Any]]]:
    if isinstance(node, list):
        for item in node:
            if isinstance(item, dict) and "id" in item:
                yield tier, chain, item
        return
    if not isinstance(node, dict):
        return
    for key, value in node.items():
        if key in TIER_KEYS:
            yield from iter_questions(value, key, chain)
        else:
            yield from iter_questions(value, tier, chain + (key,))


def frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.relative_to(ROOT)} 缺少 YAML frontmatter")
    parts = text.split("---\n", 2)
    if len(parts) != 3:
        raise ValueError(f"{path.relative_to(ROOT)} frontmatter 未闭合")
    data = yaml.safe_load(parts[1]) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path.relative_to(ROOT)} frontmatter 不是对象")
    return data


def check_unique(name: str, values: list[str], errors: list[str]) -> None:
    duplicates = sorted(value for value, count in Counter(values).items() if count > 1)
    if duplicates:
        errors.append(f"{name} 存在重复 ID: {', '.join(duplicates)}")


def check_ids(
    name: str,
    values: list[str],
    known_ids: set[str],
    errors: list[str],
) -> None:
    check_unique(name, values, errors)
    unknown = sorted(set(values) - known_ids)
    if unknown:
        errors.append(f"{name} 引用了未知 ID: {', '.join(unknown)}")


def check_admonition_ban_words(qid: str, text: str, errors: list[str]) -> None:
    for match in ADMONITION_RE.finditer(text):
        block = match.group(0)
        for label, pattern in ADMONITION_BAN_PATTERNS:
            if pattern.search(block):
                errors.append(
                    f"{qid} 的 {match.group(1)} 块含禁止词「{label}」"
                    f"（见 docs/topics/_meta/article-structure-checklist.md）"
                )


def main() -> None:
    questions = yaml.safe_load(TOPICS_META_PATH.read_text(encoding="utf-8"))
    metadata = yaml.safe_load(ROLE_EVIDENCE_PATH.read_text(encoding="utf-8"))
    rows = list(iter_questions(questions))
    errors: list[str] = []

    ids = [item["id"] for _, _, item in rows]
    check_unique("topics.yaml", ids, errors)
    known_ids = set(ids)
    published_ids = {
        item["id"] for _, _, item in rows if item.get("status") == "published"
    }

    docs: dict[str, dict[str, Any]] = {}
    # The metadata count and human-facing module headers must agree.
    module_counts = Counter(
        str(Path(item["file"]).parent)
        for _, _, item in rows
        if item.get("status") == "published" and item.get("file")
    )
    # Navigation is presentation-only: every article has one owner and every
    # generated domain remains consistent with the shared classification.
    domains = yaml.safe_load((TOPICS_DIR / "_meta/navigation.yaml").read_text(encoding="utf-8"))["domains"]
    check_unique("navigation domain keys", [domain["key"] for domain in domains], errors)
    check_unique("navigation domain titles", [domain["title"] for domain in domains], errors)
    check_unique("navigation modules", [module for domain in domains for module in domain["modules"]], errors)
    for directory in module_counts:
        owners = [domain["title"] for domain in domains for module in domain["modules"]
                  if directory == module or directory.startswith(module + "/")]
        if len(owners) != 1:
            errors.append(f"{directory} 必须且只能归属一个工程领域，实际为 {owners}")
    catalog_text = (ROOT / "docs/topic-catalog.md").read_text(encoding="utf-8")
    for domain in domains:
        expected = sum(count for directory, count in module_counts.items() if any(
            directory == module or directory.startswith(module + "/") for module in domain["modules"]))
        if f'## {domain["title"]}（{expected} 篇）' not in catalog_text:
            errors.append(f'专题索引的 {domain["title"]} 缺失或篇数不一致')
        for module in domain["modules"]:
            if not any(directory == module or directory.startswith(module + "/") for directory in module_counts):
                errors.append(f'导航模块 {module} 没有已发布正文')
        for link in domain["links"]:
            if not (ROOT / "docs" / link["file"]).is_file():
                errors.append(f'首页领域链接不存在: {link["file"]}')
    pages = yaml.safe_load((TOPICS_DIR / ".pages").read_text(encoding="utf-8"))
    if pages["nav"] != [{domain["title"]: domain["modules"]} for domain in domains]:
        errors.append("侧栏导航与 navigation.yaml 不一致，请运行 generate_nav_pages.py")
    for directory, expected in module_counts.items():
        index = TOPICS_DIR / directory / "index.md"
        if index.exists():
            match = re.search(r"(?m)^(\d+) 篇 \|", index.read_text(encoding="utf-8"))
            if match and int(match.group(1)) != expected:
                errors.append(f"{directory}/index.md 篇数应为 {expected}，实际为 {match.group(1)}")
    for name in ("README.md", "docs/README.md", "docs/index.md"):
        match = re.search(r"(\d+) 篇正文", (ROOT / name).read_text(encoding="utf-8"))
        if not match or int(match.group(1)) != len(published_ids):
            errors.append(f"{name} 正文总数应为 {len(published_ids)}")
    for tier, chain, item in rows:
        qid = item["id"]
        if tier not in TIER_KEYS:
            errors.append(f"{qid} 缺少历史 tier")
        if not chain:
            errors.append(f"{qid} 缺少 module chain")
        file_value = item.get("file")
        if not file_value:
            errors.append(f"{qid} 缺少 file")
            continue
        path = TOPICS_DIR / file_value
        if not path.is_file():
            errors.append(f"{qid} 正文不存在: {path.relative_to(ROOT)}")
            continue
        try:
            fm = frontmatter(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        docs[qid] = fm
        if fm.get("id") != qid:
            errors.append(f"{qid} 与正文 frontmatter id={fm.get('id')} 不一致")
        if fm.get("status") != item.get("status"):
            errors.append(f"{qid} 的 topics.yaml/status 与正文不一致")
        if not fm.get("sources"):
            errors.append(f"{qid} 缺少 sources，不能标记 source_anchored")
        text = path.read_text(encoding="utf-8")
        has_legacy_opening = "## 30 秒版" in text
        has_oral_card_opening = (
            (
                "## 要点卡" in text
                or "## 口述卡（高频必背）" in text
            )
            and '!!! abstract "30 秒回答"' in text
        )
        if not (has_legacy_opening or has_oral_card_opening):
            errors.append(f"{qid} 缺少 30 秒版")
        if "## 深挖问答" not in text and "## 追问链" not in text:
            errors.append(f"{qid} 缺少深挖问答")
        check_admonition_ban_words(qid, text, errors)

    shared_p0 = list(metadata["shared"].get("p0", []))
    shared_p1 = list(metadata["shared"].get("p1", []))
    check_ids("shared.p0", shared_p0, known_ids, errors)
    check_ids("shared.p1", shared_p1, known_ids, errors)
    overlap = sorted(set(shared_p0) & set(shared_p1))
    if overlap:
        errors.append(f"shared.p0/p1 重叠: {', '.join(overlap)}")

    role_counts: dict[str, tuple[int, int, int]] = {}
    role_labels: dict[str, str] = {}
    for role_key, role in metadata.get("roles", {}).items():
        role_p0 = list(role.get("p0", []))
        role_p1 = list(role.get("p1", []))
        check_ids(f"roles.{role_key}.p0", role_p0, known_ids, errors)
        check_ids(f"roles.{role_key}.p1", role_p1, known_ids, errors)
        overlap = sorted(set(role_p0) & set(role_p1))
        if overlap:
            errors.append(
                f"roles.{role_key}.p0/p1 重叠: {', '.join(overlap)}"
            )
        effective_p0 = (set(shared_p0) | set(role_p0)) & published_ids
        effective_p1 = (
            (set(shared_p1) | set(role_p1)) - effective_p0
        ) & published_ids
        effective_p2 = published_ids - effective_p0 - effective_p1
        role_counts[role_key] = (
            len(effective_p0),
            len(effective_p1),
            len(effective_p2),
        )
        role_labels[role_key] = role.get("label", role_key)

    evidence = metadata.get("evidence", {})
    reproducibility = evidence.get("reproducibility", {})
    evidence_levels = [
        "deterministic_test",
        "integration_harness",
        "external_acceptance",
    ]
    evidence_sets: dict[str, set[str]] = {}
    for level in evidence_levels:
        values = list(reproducibility.get(level, []))
        check_ids(f"evidence.reproducibility.{level}", values, known_ids, errors)
        evidence_sets[level] = set(values)
    for index, left in enumerate(evidence_levels):
        for right in evidence_levels[index + 1 :]:
            overlap = sorted(evidence_sets[left] & evidence_sets[right])
            if overlap:
                errors.append(
                    f"evidence {left}/{right} 重叠: {', '.join(overlap)}"
                )

    volatility = evidence.get("volatility", {})
    for key in ("version_sensitive", "vendor_or_regulatory_sensitive"):
        values = list(volatility.get(key, []))
        check_ids(f"evidence.volatility.{key}", values, known_ids, errors)

    experience_ids = list(metadata.get("experience_pattern", []))
    check_ids("experience_pattern", experience_ids, known_ids, errors)

    evidence_counts: Counter[str] = Counter()
    volatility_counts: Counter[str] = Counter()
    version_ids = set(volatility.get("version_sensitive", []))
    vendor_ids = set(volatility.get("vendor_or_regulatory_sensitive", []))
    version_prefixes = tuple(volatility.get("version_sensitive_prefixes", []))
    external_ids = evidence_sets["external_acceptance"]
    integration_ids = evidence_sets["integration_harness"]
    deterministic_ids = evidence_sets["deterministic_test"]

    for qid in published_ids:
        fm = docs.get(qid, {})
        if qid in external_ids:
            evidence_counts["external_acceptance"] += 1
        elif qid in integration_ids:
            evidence_counts["integration_harness"] += 1
        elif qid in deterministic_ids:
            evidence_counts["deterministic_test"] += 1
        elif fm.get("code_refs"):
            evidence_counts["illustrative_artifact"] += 1
        else:
            evidence_counts["explanation_only"] += 1

        if qid in vendor_ids:
            volatility_counts["vendor_or_regulatory_sensitive"] += 1
        elif qid in version_ids or qid.startswith(version_prefixes):
            volatility_counts["version_sensitive"] += 1
        else:
            volatility_counts["stable"] += 1

    if errors:
        print("Knowledge metadata validation failed:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print(
        f"OK: {len(ids)} questions, {len(published_ids)} published, "
        f"{len(docs)} article files"
    )
    print("Role priorities:")
    for role_key, counts in role_counts.items():
        print(
            f"- {role_labels[role_key]} ({role_key}): "
            f"P0={counts[0]} P1={counts[1]} P2={counts[2]}"
        )
    print("Reproducibility evidence:")
    for level in reproducibility.get("precedence", []):
        print(f"- {level}: {evidence_counts[level]}")
    print("Volatility:")
    for level in (
        "stable",
        "version_sensitive",
        "vendor_or_regulatory_sensitive",
    ):
        print(f"- {level}: {volatility_counts[level]}")
    print(f"Experience-pattern articles: {len(experience_ids)}")


if __name__ == "__main__":
    main()
