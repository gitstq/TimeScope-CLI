#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TimeScope-CLI: 轻量级终端 AI 时效性多源研究引擎

一个零依赖（仅 Python 标准库）的终端工具，用于在多个平台上研究任意话题，
按时间范围过滤，生成结构化摘要报告。

用法:
    python timescope.py research "AI agents" --days 30 --sources hn,reddit,github --format markdown --output report.md
    python timescope.py trending --category technology --days 7
    python timescope.py cache --clean --stats
    python timescope.py sources --list
    python timescope.py version
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import html
import html.parser
import json
import math
import os
import re
import sqlite3
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

# ============================================================
# 常量定义
# ============================================================

VERSION = "1.0.0"
APP_NAME = "TimeScope-CLI"
DEFAULT_DAYS = 30
DEFAULT_CACHE_TTL = 6 * 3600  # 6 小时（秒）
CACHE_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".timescope_cache.db")
USER_AGENT = f"{APP_NAME}/{VERSION} (https://github.com/timescope-cli)"
REQUEST_TIMEOUT = 15  # 秒

# 支持的数据源名称映射
SOURCE_MAP: Dict[str, str] = {
    "hn": "hackernews",
    "hackernews": "hackernews",
    "reddit": "reddit",
    "github": "github",
    "producthunt": "producthunt",
    "devto": "devto",
    "dev.to": "devto",
}

ALL_SOURCES: List[str] = ["hackernews", "reddit", "github", "producthunt", "devto"]


# ============================================================
# 数据模型
# ============================================================

@dataclass
class SourceItem:
    """单个数据源结果项。"""
    title: str = ""
    url: str = ""
    source: str = ""
    author: str = ""
    created_at: str = ""  # ISO 8601 格式
    score: float = 0.0
    snippet: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return asdict(self)

    @property
    def age_days(self) -> float:
        """计算该条目距今的天数。"""
        try:
            created = datetime.datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
            now = datetime.datetime.now(datetime.timezone.utc)
            return max(0.0, (now - created).total_seconds() / 86400)
        except (ValueError, TypeError):
            return 9999.0


@dataclass
class ResearchResult:
    """研究结果集合。"""
    topic: str = ""
    days: int = DEFAULT_DAYS
    items: List[SourceItem] = field(default_factory=list)
    summary: str = ""
    generated_at: str = ""
    sources_used: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "days": self.days,
            "generated_at": self.generated_at,
            "sources_used": self.sources_used,
            "total_items": len(self.items),
            "summary": self.summary,
            "items": [item.to_dict() for item in self.items],
        }


# ============================================================
# HTML 标签剥离器
# ============================================================

class _HTMLStripper(html.parser.HTMLParser):
    """简单的 HTML 标签剥离器，用于清理 HTML 内容。"""

    def __init__(self) -> None:
        super().__init__()
        self._text_parts: List[str] = []

    def handle_data(self, data: str) -> None:
        self._text_parts.append(data)

    def get_text(self) -> str:
        return "".join(self._text_parts).strip()


def strip_html(text: str) -> str:
    """移除文本中的 HTML 标签，返回纯文本。"""
    if not text:
        return ""
    stripper = _HTMLStripper()
    stripper.feed(text)
    return stripper.get_text()


# ============================================================
# 网络请求工具
# ============================================================

def http_get(url: str, params: Optional[Dict[str, str]] = None,
             headers: Optional[Dict[str, str]] = None) -> Tuple[int, str]:
    """
    发起 HTTP GET 请求，返回 (status_code, body_text)。

    Args:
        url: 请求的 URL。
        params: URL 查询参数。
        headers: 额外的请求头。

    Returns:
        (HTTP 状态码, 响应体文本)

    Raises:
        NetworkError: 网络请求失败。
    """
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Accept-Charset": "utf-8",
    }
    if headers:
        req_headers.update(headers)

    req = urllib.request.Request(url, headers=req_headers)

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            charset = "utf-8"
            content_type = resp.headers.get("Content-Type", "")
            if "charset=" in content_type:
                charset = content_type.split("charset=")[-1].strip()
            body = resp.read().decode(charset, errors="replace")
            return resp.status, body
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return e.code, body
    except urllib.error.URLError as e:
        raise NetworkError(f"网络请求失败: {e.reason}") from e
    except Exception as e:
        raise NetworkError(f"网络请求异常: {e}") from e


class NetworkError(Exception):
    """网络请求异常。"""
    pass


# ============================================================
# 数据源采集器
# ============================================================

class BaseSource:
    """数据源基类，所有数据源必须继承此类。"""

    name: str = "base"
    display_name: str = "Base Source"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """
        从数据源获取指定话题在给定天数内的结果。

        Args:
            topic: 搜索话题。
            days: 时间范围（天）。

        Returns:
            SourceItem 列表。
        """
        raise NotImplementedError

    def _parse_timestamp(self, ts: Any) -> str:
        """将各种时间格式转换为 ISO 8601 字符串。"""
        if not ts:
            return ""
        try:
            if isinstance(ts, (int, float)):
                return datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).isoformat()
            if isinstance(ts, str):
                # 尝试解析常见格式
                for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ",
                            "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                    try:
                        dt = datetime.datetime.strptime(ts.replace("+00:00", "+0000").replace("Z", "+0000"), fmt)
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=datetime.timezone.utc)
                        return dt.isoformat()
                    except ValueError:
                        continue
            return str(ts)
        except (ValueError, TypeError, OSError):
            return ""


class HackerNewsSource(BaseSource):
    """Hacker News 数据源，通过 HN Algolia API 搜索。"""

    name = "hackernews"
    display_name = "Hacker News"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """从 Hacker News Algolia API 搜索话题。"""
        items: List[SourceItem] = []
        since_timestamp = int(
            (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).timestamp()
        )
        params = {
            "query": topic,
            "tags": "story",
            "numericFilters": f"created_at_i>{since_timestamp}",
            "hitsPerPage": "30",
        }
        try:
            status, body = http_get("https://hn.algolia.com/api/v1/search", params=params)
            if status != 200:
                return items
            data = json.loads(body)
            for hit in data.get("hits", []):
                title = strip_html(hit.get("title", "") or hit.get("story_title", ""))
                url = hit.get("url", "") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"
                items.append(SourceItem(
                    title=title,
                    url=url,
                    source=self.name,
                    author=hit.get("author", ""),
                    created_at=self._parse_timestamp(hit.get("created_at_i", 0)),
                    score=float(hit.get("points", 0)),
                    snippet=strip_html(hit.get("story_text", ""))[:300],
                    metadata={
                        "comments": hit.get("num_comments", 0),
                        "object_id": hit.get("objectID", ""),
                    },
                ))
        except (NetworkError, json.JSONDecodeError, KeyError) as e:
            print(f"[警告] HackerNews 数据源请求失败: {e}", file=sys.stderr)
        return items


class RedditSource(BaseSource):
    """Reddit 数据源，通过公开 JSON API 搜索。"""

    name = "reddit"
    display_name = "Reddit"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """从 Reddit JSON API 搜索话题。"""
        items: List[SourceItem] = []
        time_map = {1: "day", 7: "week", 14: "week", 30: "month", 90: "year"}
        time_param = time_map.get(days, "month")
        params = {
            "q": topic,
            "sort": "relevance",
            "t": time_param,
            "limit": "30",
            "restrict_sr": "off",
        }
        headers = {
            "User-Agent": USER_AGENT,
        }
        try:
            status, body = http_get("https://www.reddit.com/r/all/search.json", params=params, headers=headers)
            if status != 200:
                return items
            data = json.loads(body)
            for child in data.get("data", {}).get("children", []):
                d = child.get("data", {})
                title = d.get("title", "")
                url = d.get("url", "")
                items.append(SourceItem(
                    title=title,
                    url=url,
                    source=self.name,
                    author=d.get("author", ""),
                    created_at=self._parse_timestamp(d.get("created_utc", 0)),
                    score=float(d.get("score", 0)),
                    snippet=strip_html(d.get("selftext", ""))[:300],
                    metadata={
                        "subreddit": d.get("subreddit", ""),
                        "num_comments": d.get("num_comments", 0),
                        "ups": d.get("ups", 0),
                    },
                ))
        except (NetworkError, json.JSONDecodeError, KeyError) as e:
            print(f"[警告] Reddit 数据源请求失败: {e}", file=sys.stderr)
        return items


class GitHubTrendingSource(BaseSource):
    """GitHub 数据源，通过 GitHub Search API 搜索仓库。"""

    name = "github"
    display_name = "GitHub"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """从 GitHub Search API 搜索仓库。"""
        items: List[SourceItem] = []
        since_date = (
            datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        ).strftime("%Y-%m-%d")
        params = {
            "q": f"{topic} pushed:>{since_date}",
            "sort": "stars",
            "order": "desc",
            "per_page": "30",
        }
        try:
            status, body = http_get("https://api.github.com/search/repositories", params=params)
            if status != 200:
                return items
            data = json.loads(body)
            for repo in data.get("items", []):
                desc = repo.get("description", "") or ""
                items.append(SourceItem(
                    title=repo.get("full_name", ""),
                    url=repo.get("html_url", ""),
                    source=self.name,
                    author=repo.get("owner", {}).get("login", ""),
                    created_at=self._parse_timestamp(repo.get("updated_at", "")),
                    score=float(repo.get("stargazers_count", 0)),
                    snippet=desc[:300],
                    metadata={
                        "language": repo.get("language", ""),
                        "forks": repo.get("forks_count", 0),
                        "open_issues": repo.get("open_issues_count", 0),
                        "watchers": repo.get("watchers_count", 0),
                    },
                ))
        except (NetworkError, json.JSONDecodeError, KeyError) as e:
            print(f"[警告] GitHub 数据源请求失败: {e}", file=sys.stderr)
        return items


class ProductHuntSource(BaseSource):
    """Product Hunt 数据源（占位实现）。

    Product Hunt GraphQL API 需要认证 token，公开接口有限。
    此处提供占位实现，返回模拟数据以保持架构完整性。
    """

    name = "producthunt"
    display_name = "Product Hunt"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """Product Hunt 数据源（占位实现，API 需要认证）。

        尝试通过 GraphQL API 获取数据，若失败则返回空列表。
        """
        items: List[SourceItem] = []
        print(f"[提示] Product Hunt API 需要认证 token，当前为占位实现。", file=sys.stderr)
        return items


class DevToSource(BaseSource):
    """Dev.to 数据源，通过 Dev.to REST API 搜索文章。"""

    name = "devto"
    display_name = "Dev.to"

    def fetch(self, topic: str, days: int) -> List[SourceItem]:
        """从 Dev.to API 搜索文章。"""
        items: List[SourceItem] = []
        params = {
            "tag": topic,
            "per_page": "30",
        }
        try:
            status, body = http_get("https://dev.to/api/articles", params=params)
            if status != 200:
                return items
            data = json.loads(body)
            for article in data:
                published = article.get("published_at", "") or article.get("created_at", "")
                items.append(SourceItem(
                    title=article.get("title", ""),
                    url=article.get("url", ""),
                    source=self.name,
                    author=article.get("user", {}).get("name", "") if isinstance(article.get("user"), dict) else "",
                    created_at=self._parse_timestamp(published),
                    score=float(article.get("positive_reactions_count", 0)),
                    snippet=strip_html(article.get("description", ""))[:300],
                    metadata={
                        "comments": article.get("comments_count", 0),
                        "tags": article.get("tag_list", []),
                        "reading_time": article.get("reading_time_minutes", 0),
                    },
                ))
        except (NetworkError, json.JSONDecodeError, KeyError) as e:
            print(f"[警告] Dev.to 数据源请求失败: {e}", file=sys.stderr)
        return items


# 数据源注册表
SOURCE_REGISTRY: Dict[str, BaseSource] = {
    "hackernews": HackerNewsSource(),
    "reddit": RedditSource(),
    "github": GitHubTrendingSource(),
    "producthunt": ProductHuntSource(),
    "devto": DevToSource(),
}


def resolve_source_names(names: List[str]) -> List[str]:
    """将用户输入的数据源名称解析为标准名称。"""
    resolved: List[str] = []
    for name in names:
        normalized = name.strip().lower()
        if normalized in SOURCE_MAP:
            std_name = SOURCE_MAP[normalized]
            if std_name not in resolved:
                resolved.append(std_name)
        else:
            print(f"[警告] 未知数据源: '{name}'，已跳过。", file=sys.stderr)
    return resolved


# ============================================================
# 时效性过滤器
# ============================================================

class TimeFilter:
    """时效性过滤器，按时间范围和相关性评分排序。"""

    def __init__(self, days: int = DEFAULT_DAYS) -> None:
        self.days = days
        self.cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)

    def filter(self, items: List[SourceItem]) -> List[SourceItem]:
        """过滤并按综合评分排序。"""
        filtered: List[SourceItem] = []
        for item in items:
            try:
                created = datetime.datetime.fromisoformat(
                    item.created_at.replace("Z", "+00:00")
                )
                if created.tzinfo is None:
                    created = created.replace(tzinfo=datetime.timezone.utc)
                if created >= self.cutoff:
                    filtered.append(item)
            except (ValueError, TypeError):
                # 无法解析时间的条目保留
                filtered.append(item)

        # 综合评分：score * 新鲜度权重
        for item in filtered:
            age = item.age_days
            freshness = max(0.1, 1.0 - (age / max(self.days, 1)))
            item.metadata["_relevance_score"] = round(item.score * (0.3 + 0.7 * freshness), 2)

        filtered.sort(key=lambda x: x.metadata.get("_relevance_score", 0), reverse=True)
        return filtered


# ============================================================
# TF-IDF 关键词提取（纯 Python 实现）
# ============================================================

def tokenize(text: str) -> List[str]:
    """
    分词函数，支持中英文混合文本。

    - 英文：按空格和标点分割，转小写
    - 中文：按单字切分（简单实现，不依赖分词库）
    - 过滤停用词和短词
    """
    if not text:
        return []

    # 英文停用词
    STOP_WORDS = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "dare", "ought",
        "used", "to", "of", "in", "for", "on", "with", "at", "by", "from",
        "as", "into", "through", "during", "before", "after", "above", "below",
        "between", "out", "off", "over", "under", "again", "further", "then",
        "once", "here", "there", "when", "where", "why", "how", "all", "each",
        "every", "both", "few", "more", "most", "other", "some", "such", "no",
        "nor", "not", "only", "own", "same", "so", "than", "too", "very",
        "just", "because", "but", "and", "or", "if", "while", "that", "this",
        "it", "its", "i", "me", "my", "we", "our", "you", "your", "he", "him",
        "his", "she", "her", "they", "them", "their", "what", "which", "who",
        "whom", "these", "those", "about", "up", "also",
        # 中文停用词
        "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
        "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
        "没有", "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些",
        "什么", "怎么", "如何", "可以", "能", "把", "被", "让", "给", "对",
        "而", "但", "与", "从", "中", "为", "以", "及", "等", "个", "之",
    }

    tokens: List[str] = []

    # 提取英文单词
    english_words = re.findall(r"[a-zA-Z][a-zA-Z0-9]{2,}", text.lower())
    tokens.extend([w for w in english_words if w not in STOP_WORDS and len(w) > 2])

    # 提取中文字符（连续中文按单字切分，简单实现）
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text)
    tokens.extend([c for c in chinese_chars if c not in STOP_WORDS])

    return tokens


def compute_tf_idf(documents: List[str], top_n: int = 20) -> List[Tuple[str, float]]:
    """
    计算 TF-IDF 并返回 top_n 个关键词及其得分。

    Args:
        documents: 文档列表（每个文档是一个字符串）。
        top_n: 返回的关键词数量。

    Returns:
        [(关键词, tfidf得分)] 列表，按得分降序排列。
    """
    if not documents:
        return []

    # 分词
    tokenized_docs: List[List[str]] = [tokenize(doc) for doc in documents]
    total_docs = len(tokenized_docs)

    # 计算文档频率 DF
    df: Counter = Counter()
    for tokens in tokenized_docs:
        unique_tokens = set(tokens)
        for token in unique_tokens:
            df[token] += 1

    # 计算全局 TF
    global_tf: Counter = Counter()
    for tokens in tokenized_docs:
        global_tf.update(tokens)

    # 计算 TF-IDF
    tfidf_scores: Dict[str, float] = {}
    for term, tf in global_tf.items():
        idf = math.log((total_docs + 1) / (df.get(term, 0) + 1)) + 1
        tfidf_scores[term] = tf * idf

    # 按得分排序，取 top_n
    sorted_terms = sorted(tfidf_scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_terms[:top_n]


# ============================================================
# 智能摘要引擎
# ============================================================

class Summarizer:
    """智能摘要引擎，基于 TF-IDF 生成结构化摘要。"""

    def generate(self, items: List[SourceItem], topic: str) -> str:
        """
        生成研究摘要。

        Args:
            items: 数据源结果列表。
            topic: 研究话题。

        Returns:
            结构化摘要文本。
        """
        if not items:
            return f"未找到与 '{topic}' 相关的结果。"

        # 收集所有文本用于 TF-IDF
        documents: List[str] = []
        for item in items:
            documents.append(f"{item.title} {item.snippet}")

        # 提取关键词
        keywords = compute_tf_idf(documents, top_n=15)
        keyword_str = ", ".join([f"'{kw}'" for kw, _ in keywords[:10]])

        # 按来源分组统计
        source_stats: Dict[str, List[SourceItem]] = defaultdict(list)
        for item in items:
            source_stats[item.source].append(item)

        # 构建摘要
        lines: List[str] = []
        lines.append(f"## 话题概述")
        lines.append(f"")
        lines.append(
            f"关于 '{topic}' 的研究共收集到 {len(items)} 条来自 "
            f"{len(source_stats)} 个数据源的结果。"
        )
        lines.append(f"核心关键词: {keyword_str}")
        lines.append(f"")

        # 来源统计
        lines.append(f"## 来源统计")
        lines.append(f"")
        for source_name, source_items in sorted(
            source_stats.items(), key=lambda x: len(x[1]), reverse=True
        ):
            display = SOURCE_REGISTRY.get(source_name, BaseSource()).display_name
            avg_score = sum(i.score for i in source_items) / max(len(source_items), 1)
            lines.append(
                f"- **{display}**: {len(source_items)} 条结果, "
                f"平均评分 {avg_score:.1f}"
            )
        lines.append(f"")

        # 关键发现
        lines.append(f"## 关键发现")
        lines.append(f"")
        top_items = items[:min(5, len(items))]
        for i, item in enumerate(top_items, 1):
            source_display = SOURCE_REGISTRY.get(item.source, BaseSource()).display_name
            lines.append(f"{i}. **{item.title}** ({source_display})")
            if item.snippet:
                snippet = item.snippet[:200]
                lines.append(f"   > {snippet}")
            lines.append(f"   评分: {item.score:.0f} | 链接: {item.url}")
            lines.append(f"")

        # 趋势分析
        lines.append(f"## 趋势分析")
        lines.append(f"")
        if keywords:
            top_kw = [kw for kw, _ in keywords[:5]]
            lines.append(f"当前热门方向: {', '.join(top_kw)}")
        lines.append(f"数据覆盖时间范围: 最近 {items[0].age_days:.0f} 天内")
        lines.append(f"")

        return "\n".join(lines)


# ============================================================
# 本地缓存系统
# ============================================================

class Cache:
    """基于 SQLite3 的本地缓存系统。"""

    def __init__(self, db_path: str = CACHE_DB_PATH, ttl: int = DEFAULT_CACHE_TTL) -> None:
        self.db_path = db_path
        self.ttl = ttl
        self._init_db()

    def _init_db(self) -> None:
        """初始化 SQLite 数据库。"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    hits INTEGER DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cache_created ON cache(created_at)
            """)
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[警告] 缓存数据库初始化失败: {e}", file=sys.stderr)

    def _make_key(self, topic: str, source: str, days: int) -> str:
        """生成缓存键。"""
        raw = f"{topic}:{source}:{days}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, topic: str, source: str, days: int) -> Optional[List[Dict[str, Any]]]:
        """从缓存获取数据，过期返回 None。"""
        key = self._make_key(topic, source, days)
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT data, created_at, hits FROM cache WHERE key = ?", (key,)
            )
            row = cursor.fetchone()
            if row is None:
                conn.close()
                return None

            data_str, created_at, hits = row
            now = datetime.datetime.now().timestamp()
            if now - created_at > self.ttl:
                # 缓存过期，删除
                cursor.execute("DELETE FROM cache WHERE key = ?", (key,))
                conn.commit()
                conn.close()
                return None

            # 更新命中次数
            cursor.execute(
                "UPDATE cache SET hits = ? WHERE key = ?", (hits + 1, key)
            )
            conn.commit()
            conn.close()

            return json.loads(data_str)
        except (sqlite3.Error, json.JSONDecodeError) as e:
            print(f"[警告] 缓存读取失败: {e}", file=sys.stderr)
            return None

    def set(self, topic: str, source: str, days: int, data: List[Dict[str, Any]]) -> None:
        """写入缓存。"""
        key = self._make_key(topic, source, days)
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO cache (key, data, created_at, hits)
                   VALUES (?, ?, ?, 0)""",
                (key, json.dumps(data, ensure_ascii=False), datetime.datetime.now().timestamp()),
            )
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[警告] 缓存写入失败: {e}", file=sys.stderr)

    def clean(self) -> int:
        """清理过期缓存，返回清理条数。"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cutoff = datetime.datetime.now().timestamp() - self.ttl
            cursor.execute("SELECT COUNT(*) FROM cache WHERE created_at < ?", (cutoff,))
            count = cursor.fetchone()[0]
            cursor.execute("DELETE FROM cache WHERE created_at < ?", (cutoff,))
            conn.commit()
            conn.close()
            return count
        except sqlite3.Error as e:
            print(f"[警告] 缓存清理失败: {e}", file=sys.stderr)
            return 0

    def stats(self) -> Dict[str, Any]:
        """获取缓存统计信息。"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM cache")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM cache WHERE created_at > ?", 
                          (datetime.datetime.now().timestamp() - self.ttl,))
            valid = cursor.fetchone()[0]
            cursor.execute("SELECT SUM(hits) FROM cache")
            total_hits = cursor.fetchone()[0] or 0
            cursor.execute("SELECT SUM(LENGTH(data)) FROM cache")
            total_size = cursor.fetchone()[0] or 0
            conn.close()
            return {
                "total_entries": total,
                "valid_entries": valid,
                "expired_entries": total - valid,
                "total_hits": total_hits,
                "total_size_bytes": total_size,
                "db_path": self.db_path,
                "ttl_hours": self.ttl / 3600,
            }
        except sqlite3.Error as e:
            print(f"[警告] 缓存统计失败: {e}", file=sys.stderr)
            return {}


# ============================================================
# 输出格式化器
# ============================================================

class Formatter:
    """输出格式化器，支持终端表格、Markdown 和 JSON 格式。"""

    @staticmethod
    def format_table(items: List[SourceItem], topic: str = "", days: int = 0) -> str:
        """格式化为终端 Unicode 表格。"""
        if not items:
            return "没有找到结果。"

        lines: List[str] = []

        # 标题
        if topic:
            lines.append(f"  TimeScope 研究报告: {topic} (最近 {days} 天)")
            lines.append(f"  共 {len(items)} 条结果")
            lines.append("")

        # 表头
        headers = ["#", "Title", "Source", "Score", "Age", "URL"]
        col_widths = [4, 40, 12, 8, 8, 50]

        # 构建表格
        def make_row(cells: List[str], widths: List[int]) -> str:
            parts: List[str] = []
            for cell, width in zip(cells, widths):
                truncated = cell[:width] if len(cell) > width else cell
                parts.append(f" {truncated:<{width}} ")
            return "|" + "|".join(parts) + "|"

        def make_separator(widths: List[int]) -> str:
            parts = ["-" * (w + 2) for w in widths]
            return "+" + "+".join(parts) + "+"

        lines.append(make_separator(col_widths))
        lines.append(make_row(headers, col_widths))
        lines.append(make_separator(col_widths))

        for i, item in enumerate(items, 1):
            age_str = f"{item.age_days:.0f}d"
            source_display = SOURCE_REGISTRY.get(item.source, BaseSource()).display_name
            cells = [
                str(i),
                item.title,
                source_display,
                f"{item.score:.0f}",
                age_str,
                item.url,
            ]
            lines.append(make_row(cells, col_widths))

        lines.append(make_separator(col_widths))
        return "\n".join(lines)

    @staticmethod
    def format_markdown(result: ResearchResult) -> str:
        """格式化为 Markdown 报告。"""
        lines: List[str] = []
        lines.append(f"# TimeScope 研究报告: {result.topic}")
        lines.append(f"")
        lines.append(f"- **话题**: {result.topic}")
        lines.append(f"- **时间范围**: 最近 {result.days} 天")
        lines.append(f"- **生成时间**: {result.generated_at}")
        lines.append(f"- **数据源**: {', '.join(result.sources_used)}")
        lines.append(f"- **结果数量**: {len(result.items)}")
        lines.append(f"")

        # 摘要
        if result.summary:
            lines.append(result.summary)
            lines.append(f"")

        # 详细结果
        lines.append(f"## 详细结果")
        lines.append(f"")
        for i, item in enumerate(result.items, 1):
            source_display = SOURCE_REGISTRY.get(item.source, BaseSource()).display_name
            lines.append(f"### {i}. {item.title}")
            lines.append(f"")
            lines.append(f"- **来源**: {source_display}")
            lines.append(f"- **作者**: {item.author or 'N/A'}")
            lines.append(f"- **评分**: {item.score:.0f}")
            lines.append(f"- **时间**: {item.created_at}")
            lines.append(f"- **链接**: {item.url}")
            if item.snippet:
                lines.append(f"- **摘要**: {item.snippet[:200]}")
            lines.append(f"")

        return "\n".join(lines)

    @staticmethod
    def format_json(result: ResearchResult) -> str:
        """格式化为 JSON 输出。"""
        return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)


# ============================================================
# 研究引擎（核心协调器）
# ============================================================

class ResearchEngine:
    """研究引擎，协调数据源采集、过滤、摘要生成和输出。"""

    def __init__(self, cache_ttl: int = DEFAULT_CACHE_TTL) -> None:
        self.cache = Cache(ttl=cache_ttl)
        self.time_filter: Optional[TimeFilter] = None
        self.summarizer = Summarizer()
        self.formatter = Formatter()

    def research(
        self,
        topic: str,
        days: int = DEFAULT_DAYS,
        sources: Optional[List[str]] = None,
        use_cache: bool = True,
    ) -> ResearchResult:
        """
        执行研究任务。

        Args:
            topic: 研究话题。
            days: 时间范围（天）。
            sources: 数据源列表（None 表示全部）。
            use_cache: 是否使用缓存。

        Returns:
            ResearchResult 研究结果。
        """
        if sources is None:
            sources = ALL_SOURCES

        resolved = resolve_source_names(sources)
        self.time_filter = TimeFilter(days=days)

        all_items: List[SourceItem] = []

        for source_name in resolved:
            source_instance = SOURCE_REGISTRY.get(source_name)
            if source_instance is None:
                continue

            # 尝试从缓存获取
            cached = None
            if use_cache:
                cached = self.cache.get(topic, source_name, days)

            if cached is not None:
                for item_dict in cached:
                    all_items.append(SourceItem(**item_dict))
                print(f"  [缓存] {source_instance.display_name}: {len(cached)} 条", file=sys.stderr)
            else:
                # 从数据源获取
                items = source_instance.fetch(topic, days)
                if items:
                    # 写入缓存
                    self.cache.set(
                        topic, source_name, days,
                        [item.to_dict() for item in items],
                    )
                all_items.extend(items)
                print(
                    f"  [采集] {source_instance.display_name}: {len(items)} 条",
                    file=sys.stderr,
                )

        # 时效性过滤和排序
        filtered = self.time_filter.filter(all_items)

        # 生成摘要
        summary = self.summarizer.generate(filtered, topic)

        result = ResearchResult(
            topic=topic,
            days=days,
            items=filtered,
            summary=summary,
            generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            sources_used=resolved,
        )

        return result


# ============================================================
# CLI 命令行接口
# ============================================================

def cmd_research(args: argparse.Namespace) -> int:
    """执行 research 命令。"""
    sources = args.sources.split(",") if args.sources else ALL_SOURCES
    engine = ResearchEngine(cache_ttl=DEFAULT_CACHE_TTL)

    print(f"TimeScope 正在研究 '{args.topic}' ...", file=sys.stderr)
    print(f"  时间范围: 最近 {args.days} 天", file=sys.stderr)
    print(f"  数据源: {', '.join(sources)}", file=sys.stderr)
    print(file=sys.stderr)

    result = engine.research(
        topic=args.topic,
        days=args.days,
        sources=sources,
        use_cache=not args.no_cache,
    )

    # 格式化输出
    fmt = args.format.lower() if args.format else "table"
    if fmt == "markdown" or fmt == "md":
        output = Formatter.format_markdown(result)
    elif fmt == "json":
        output = Formatter.format_json(result)
    else:
        output = Formatter.format_table(result.items, topic=result.topic, days=result.days)

    # 输出到文件或终端
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"报告已保存到: {args.output}", file=sys.stderr)
    else:
        print(output)

    return 0


def cmd_trending(args: argparse.Namespace) -> int:
    """执行 trending 命令（简化版 research）。"""
    engine = ResearchEngine(cache_ttl=DEFAULT_CACHE_TTL)
    topic = args.category or "technology"

    print(f"TimeScope 正在获取 '{topic}' 趋势 ...", file=sys.stderr)

    result = engine.research(
        topic=topic,
        days=args.days,
        sources=["github", "hackernews"],
        use_cache=not args.no_cache,
    )

    output = Formatter.format_table(result.items, topic=f"Trending: {topic}", days=result.days)
    print(output)
    return 0


def cmd_cache(args: argparse.Namespace) -> int:
    """执行 cache 管理命令。"""
    cache = Cache()

    if args.clean:
        cleaned = cache.clean()
        print(f"已清理 {cleaned} 条过期缓存。")
        return 0

    if args.stats:
        stats = cache.stats()
        print("缓存统计:")
        print(f"  数据库路径: {stats.get('db_path', 'N/A')}")
        print(f"  总条目数: {stats.get('total_entries', 0)}")
        print(f"  有效条目: {stats.get('valid_entries', 0)}")
        print(f"  过期条目: {stats.get('expired_entries', 0)}")
        print(f"  总命中次数: {stats.get('total_hits', 0)}")
        size_kb = stats.get('total_size_bytes', 0) / 1024
        print(f"  总大小: {size_kb:.1f} KB")
        print(f"  TTL: {stats.get('ttl_hours', 0):.1f} 小时")
        return 0

    # 默认显示统计
    stats = cache.stats()
    print("缓存统计:")
    print(f"  总条目数: {stats.get('total_entries', 0)}")
    print(f"  有效条目: {stats.get('valid_entries', 0)}")
    print(f"  总命中次数: {stats.get('total_hits', 0)}")
    return 0


def cmd_sources(args: argparse.Namespace) -> int:
    """执行 sources 列表命令。"""
    print(f"可用数据源 ({len(SOURCE_REGISTRY)} 个):")
    print("")
    for name, source in SOURCE_REGISTRY.items():
        print(f"  - {source.display_name} (标识: {name})")
    print("")
    print("使用方法: --sources hn,reddit,github,producthunt,devto")
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    """显示版本信息。"""
    print(f"{APP_NAME} v{VERSION}")
    print(f"Python {sys.version.split()[0]}")
    print(f"零依赖终端 AI 时效性多源研究引擎")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """构建 CLI 参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="timescope",
        description=f"{APP_NAME} - 轻量级终端 AI 时效性多源研究引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(f"""\
            示例:
              timescope research "AI agents" --days 30 --sources hn,reddit,github
              timescope research "Python" --days 7 --format markdown --output report.md
              timescope trending --category technology --days 7
              timescope cache --clean --stats
              timescope sources --list
              timescope version
        """),
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # research 命令
    research_parser = subparsers.add_parser("research", help="研究指定话题")
    research_parser.add_argument("topic", type=str, help="研究话题")
    research_parser.add_argument(
        "--days", type=int, default=DEFAULT_DAYS,
        help=f"时间范围（天），默认 {DEFAULT_DAYS}",
    )
    research_parser.add_argument(
        "--sources", type=str, default=None,
        help="数据源（逗号分隔）: hn,reddit,github,producthunt,devto",
    )
    research_parser.add_argument(
        "--format", type=str, default="table",
        choices=["table", "markdown", "md", "json"],
        help="输出格式，默认 table",
    )
    research_parser.add_argument(
        "--output", type=str, default=None,
        help="输出文件路径（不指定则输出到终端）",
    )
    research_parser.add_argument(
        "--no-cache", action="store_true",
        help="禁用缓存",
    )
    research_parser.set_defaults(func=cmd_research)

    # trending 命令
    trending_parser = subparsers.add_parser("trending", help="获取趋势话题")
    trending_parser.add_argument(
        "--category", type=str, default="technology",
        help="趋势分类，默认 technology",
    )
    trending_parser.add_argument(
        "--days", type=int, default=7,
        help="时间范围（天），默认 7",
    )
    trending_parser.add_argument(
        "--no-cache", action="store_true",
        help="禁用缓存",
    )
    trending_parser.set_defaults(func=cmd_trending)

    # cache 命令
    cache_parser = subparsers.add_parser("cache", help="缓存管理")
    cache_parser.add_argument(
        "--clean", action="store_true",
        help="清理过期缓存",
    )
    cache_parser.add_argument(
        "--stats", action="store_true",
        help="显示缓存统计",
    )
    cache_parser.set_defaults(func=cmd_cache)

    # sources 命令
    sources_parser = subparsers.add_parser("sources", help="列出可用数据源")
    sources_parser.add_argument(
        "--list", action="store_true",
        help="列出所有数据源",
    )
    sources_parser.set_defaults(func=cmd_sources)

    # version 命令
    version_parser = subparsers.add_parser("version", help="显示版本信息")
    version_parser.set_defaults(func=cmd_version)

    return parser


def main() -> int:
    """主入口函数。"""
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 1

    try:
        return func(args)
    except KeyboardInterrupt:
        print("\n操作已取消。", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
