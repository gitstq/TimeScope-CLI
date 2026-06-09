#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TimeScope-CLI 单元测试

运行方式:
    python -m pytest tests/test_timescope.py -v
    或
    python tests/test_timescope.py
"""

import datetime
import json
import os
import sys
import tempfile
import unittest

# 确保可以导入主模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from timescope import (
    SourceItem,
    ResearchResult,
    strip_html,
    tokenize,
    compute_tf_idf,
    TimeFilter,
    Summarizer,
    Formatter,
    Cache,
    ResearchEngine,
    resolve_source_names,
    SOURCE_REGISTRY,
    ALL_SOURCES,
    VERSION,
    APP_NAME,
    NetworkError,
    BaseSource,
    build_parser,
)


class TestSourceItem(unittest.TestCase):
    """测试 SourceItem 数据模型。"""

    def test_default_values(self):
        item = SourceItem()
        self.assertEqual(item.title, "")
        self.assertEqual(item.url, "")
        self.assertEqual(item.score, 0.0)
        self.assertEqual(item.metadata, {})

    def test_to_dict(self):
        item = SourceItem(title="Test", url="http://example.com", source="hn")
        d = item.to_dict()
        self.assertEqual(d["title"], "Test")
        self.assertEqual(d["url"], "http://example.com")
        self.assertEqual(d["source"], "hn")

    def test_age_days_valid(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        created = (now - datetime.timedelta(days=5)).isoformat()
        item = SourceItem(created_at=created)
        self.assertAlmostEqual(item.age_days, 5.0, delta=0.1)

    def test_age_days_invalid(self):
        item = SourceItem(created_at="invalid")
        self.assertEqual(item.age_days, 9999.0)


class TestStripHtml(unittest.TestCase):
    """测试 HTML 标签剥离。"""

    def test_plain_text(self):
        self.assertEqual(strip_html("hello world"), "hello world")

    def test_html_tags(self):
        self.assertEqual(strip_html("<p>hello</p>"), "hello")

    def test_nested_tags(self):
        self.assertEqual(strip_html("<div><b>bold</b> text</div>"), "bold text")

    def test_empty_string(self):
        self.assertEqual(strip_html(""), "")

    def test_html_entities(self):
        result = strip_html("&lt;tag&gt;")
        self.assertIn("tag", result)


class TestTokenize(unittest.TestCase):
    """测试分词函数。"""

    def test_english(self):
        tokens = tokenize("Hello world python programming")
        self.assertIn("hello", tokens)
        self.assertIn("world", tokens)
        self.assertIn("python", tokens)
        self.assertIn("programming", tokens)

    def test_chinese(self):
        tokens = tokenize("人工智能技术")
        # "人" 是停用词会被过滤，验证其他中文字符被保留
        self.assertTrue(len(tokens) > 0)
        self.assertIn("工", tokens)
        self.assertIn("智", tokens)

    def test_mixed(self):
        tokens = tokenize("Python编程语言")
        self.assertIn("python", tokens)

    def test_stop_words_removed(self):
        tokens = tokenize("the quick brown fox")
        self.assertNotIn("the", tokens)

    def test_empty_string(self):
        self.assertEqual(tokenize(""), [])


class TestTfIdf(unittest.TestCase):
    """测试 TF-IDF 计算。"""

    def test_basic(self):
        docs = ["python programming language", "python data science", "machine learning python"]
        result = compute_tf_idf(docs, top_n=5)
        self.assertIsInstance(result, list)
        self.assertTrue(len(result) <= 5)
        # "python" 应该有较高得分（出现在所有文档中但 TF 高）
        terms = [t for t, _ in result]
        self.assertIn("python", terms)

    def test_empty_documents(self):
        result = compute_tf_idf([])
        self.assertEqual(result, [])

    def test_single_document(self):
        docs = ["python python programming"]
        result = compute_tf_idf(docs, top_n=10)
        self.assertTrue(len(result) > 0)

    def test_chinese_documents(self):
        docs = ["人工智能技术", "机器学习人工智能", "深度学习技术"]
        result = compute_tf_idf(docs, top_n=5)
        self.assertTrue(len(result) > 0)


class TestTimeFilter(unittest.TestCase):
    """测试时效性过滤器。"""

    def test_filter_by_days(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        items = [
            SourceItem(title=f"Item {i}", created_at=(now - datetime.timedelta(days=i)).isoformat(), score=float(100 - i))
            for i in range(0, 60, 10)
        ]
        tf = TimeFilter(days=30)
        filtered = tf.filter(items)
        # 应该只保留 30 天内的
        for item in filtered:
            self.assertLessEqual(item.age_days, 30)

    def test_sort_by_relevance(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        items = [
            SourceItem(title="Old", created_at=(now - datetime.timedelta(days=20)).isoformat(), score=100),
            SourceItem(title="New", created_at=(now - datetime.timedelta(days=1)).isoformat(), score=50),
        ]
        tf = TimeFilter(days=30)
        filtered = tf.filter(items)
        # 新鲜度高且分数合理的应该排前面
        self.assertTrue(filtered[0].metadata.get("_relevance_score", 0) > 0)


class TestSummarizer(unittest.TestCase):
    """测试摘要引擎。"""

    def test_empty_items(self):
        s = Summarizer()
        result = s.generate([], "test")
        self.assertIn("未找到", result)

    def test_with_items(self):
        items = [
            SourceItem(title="AI Agent Framework", source="hackernews", score=100, snippet="A new framework for AI agents"),
            SourceItem(title="Machine Learning Tools", source="github", score=200, snippet="Collection of ML tools"),
        ]
        s = Summarizer()
        result = s.generate(items, "AI")
        self.assertIn("AI", result)
        self.assertIn("话题概述", result)
        self.assertIn("来源统计", result)
        self.assertIn("关键发现", result)


class TestFormatter(unittest.TestCase):
    """测试输出格式化器。"""

    def test_table_empty(self):
        result = Formatter.format_table([])
        self.assertEqual(result, "没有找到结果。")

    def test_table_with_items(self):
        items = [
            SourceItem(title="Test Title", source="hackernews", score=100, url="http://example.com"),
        ]
        result = Formatter.format_table(items, topic="test", days=7)
        self.assertIn("Test Title", result)
        self.assertIn("Hacker News", result)

    def test_markdown(self):
        result = ResearchResult(
            topic="AI",
            days=30,
            items=[SourceItem(title="Test", source="hackernews", score=100)],
            summary="Test summary",
            sources_used=["hackernews"],
        )
        output = Formatter.format_markdown(result)
        self.assertIn("# TimeScope", output)
        self.assertIn("Test", output)

    def test_json(self):
        result = ResearchResult(
            topic="AI",
            days=30,
            items=[SourceItem(title="Test", source="hackernews", score=100)],
            sources_used=["hackernews"],
        )
        output = Formatter.format_json(result)
        parsed = json.loads(output)
        self.assertEqual(parsed["topic"], "AI")
        self.assertEqual(len(parsed["items"]), 1)


class TestCache(unittest.TestCase):
    """测试缓存系统。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test_cache.db")
        self.cache = Cache(db_path=self.db_path, ttl=3600)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmpdir)

    def test_set_and_get(self):
        data = [{"title": "test"}]
        self.cache.set("python", "hackernews", 7, data)
        result = self.cache.get("python", "hackernews", 7)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "test")

    def test_cache_miss(self):
        result = self.cache.get("nonexistent", "hn", 7)
        self.assertIsNone(result)

    def test_different_keys(self):
        self.cache.set("python", "hackernews", 7, [{"title": "a"}])
        result = self.cache.get("python", "reddit", 7)
        self.assertIsNone(result)

    def test_stats(self):
        self.cache.set("test", "hn", 7, [{"title": "test"}])
        stats = self.cache.stats()
        self.assertEqual(stats["total_entries"], 1)
        self.assertEqual(stats["valid_entries"], 1)


class TestResolveSourceNames(unittest.TestCase):
    """测试数据源名称解析。"""

    def test_standard_names(self):
        result = resolve_source_names(["hn", "reddit", "github"])
        self.assertIn("hackernews", result)
        self.assertIn("reddit", result)
        self.assertIn("github", result)

    def test_unknown_source(self):
        result = resolve_source_names(["unknown"])
        self.assertEqual(result, [])

    def test_dedup(self):
        result = resolve_source_names(["hn", "hackernews"])
        self.assertEqual(len(result), 1)


class TestBuildParser(unittest.TestCase):
    """测试 CLI 参数解析器。"""

    def test_parser_creation(self):
        parser = build_parser()
        self.assertIsNotNone(parser)

    def test_research_command(self):
        parser = build_parser()
        args = parser.parse_args(["research", "AI", "--days", "7"])
        self.assertEqual(args.command, "research")
        self.assertEqual(args.topic, "AI")
        self.assertEqual(args.days, 7)

    def test_version_command(self):
        parser = build_parser()
        args = parser.parse_args(["version"])
        self.assertEqual(args.command, "version")

    def test_sources_command(self):
        parser = build_parser()
        args = parser.parse_args(["sources", "--list"])
        self.assertEqual(args.command, "sources")

    def test_cache_command(self):
        parser = build_parser()
        args = parser.parse_args(["cache", "--stats"])
        self.assertEqual(args.command, "cache")
        self.assertTrue(args.stats)


class TestConstants(unittest.TestCase):
    """测试常量定义。"""

    def test_version(self):
        self.assertEqual(VERSION, "1.0.0")

    def test_app_name(self):
        self.assertEqual(APP_NAME, "TimeScope-CLI")

    def test_all_sources(self):
        self.assertIn("hackernews", ALL_SOURCES)
        self.assertIn("reddit", ALL_SOURCES)
        self.assertIn("github", ALL_SOURCES)

    def test_source_registry(self):
        for name in ALL_SOURCES:
            self.assertIn(name, SOURCE_REGISTRY)
            self.assertIsInstance(SOURCE_REGISTRY[name], BaseSource)


if __name__ == "__main__":
    unittest.main(verbosity=2)
