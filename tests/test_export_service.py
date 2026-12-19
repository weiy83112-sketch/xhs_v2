"""文章导出纯函数测试（不依赖 FastAPI / 数据库）。"""
import pytest

from app.services.export_service import (
    DEFAULT_EXPORT_FILENAME,
    build_export_filename,
    build_markdown_export,
)


class TestBuildExportFilename:
    def test_prefers_selected_topic(self):
        filename = build_export_filename(
            {"selected_topic": "AI 写作入门", "topic_direction": "AI技术"}
        )
        assert filename == "AI 写作入门.md"

    def test_falls_back_to_topic_direction_without_selected_topic(self):
        assert build_export_filename({"topic_direction": "职场技能"}) == "职场技能.md"
        assert build_export_filename({"selected_topic": "   "}) == DEFAULT_EXPORT_FILENAME

    def test_sanitizes_illegal_characters_and_whitespace(self):
        filename = build_export_filename(
            {"selected_topic": '  AI/技术: 入门?\n\n*"爆款"*  '}
        )
        assert filename == "AI技术 入门 爆款.md"

    def test_keeps_emoji_and_chinese_punctuation(self):
        filename = build_export_filename({"selected_topic": "🔥AI写作｜新手必看！"})
        assert filename == "🔥AI写作｜新手必看！.md"

    @pytest.mark.parametrize("raw", ["...", "  /:*?\"<>| .. ", "", None])
    def test_skips_unusable_title_and_uses_topic_direction(self, raw):
        filename = build_export_filename(
            {"selected_topic": raw, "topic_direction": "Python开发"}
        )
        assert filename == "Python开发.md"

    @pytest.mark.parametrize(
        "values", [{}, {"selected_topic": None, "topic_direction": None}, {"selected_topic": "..."}]
    )
    def test_falls_back_to_default_filename(self, values):
        assert build_export_filename(values) == DEFAULT_EXPORT_FILENAME

    def test_truncates_long_title(self):
        filename = build_export_filename({"selected_topic": "长" * 200})
        assert filename == "长" * 80 + ".md"

    def test_prefixes_windows_reserved_device_names(self):
        assert build_export_filename({"selected_topic": "CON"}) == "_CON.md"
        assert build_export_filename({"selected_topic": "con.笔记"}) == "_con.笔记.md"
        assert build_export_filename({"selected_topic": "console"}) == "console.md"


class TestBuildMarkdownExport:
    def test_returns_filename_and_content_unchanged(self):
        content = "\n# 标题 🚀\n\n第一段\n\n- 要点一\n\n"
        values = {"selected_topic": "选题一", "article_content": content}

        assert build_markdown_export(values) == ("选题一.md", content)

    @pytest.mark.parametrize("content", [None, "", "   ", "\n\t\n", 123])
    def test_returns_none_when_article_is_missing_or_blank(self, content):
        assert build_markdown_export({"selected_topic": "选题一", "article_content": content}) is None
