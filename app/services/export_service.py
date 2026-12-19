"""
文章导出辅助函数

提供与 Web 框架无关的纯函数，方便单元测试：
- build_export_filename: 根据工作流状态生成安全的下载文件名
- build_markdown_export: 生成 (文件名, Markdown 原文)；文章为空时返回 None
"""
import re
from typing import Any, Mapping, Optional, Tuple


# Windows / POSIX 文件名中不允许出现的字符，以及 ASCII 控制字符
_INVALID_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_WHITESPACE = re.compile(r"\s+")
_MAX_FILENAME_STEM_LENGTH = 80

DEFAULT_EXPORT_FILENAME = "article.md"

# Windows 保留设备名（不区分大小写，带扩展名同样不可用）
_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def _sanitize_filename_stem(raw: Any) -> str:
    """清理文件名主体：合并空白、去掉非法字符、去首尾的点和空格、限制长度。"""
    if not isinstance(raw, str):
        return ""
    stem = _WHITESPACE.sub(" ", raw)
    stem = _INVALID_FILENAME_CHARS.sub("", stem)
    stem = stem.strip(" .")
    stem = stem[:_MAX_FILENAME_STEM_LENGTH].strip(" .")
    if stem and stem.split(".")[0].upper() in _WINDOWS_RESERVED_NAMES:
        stem = f"_{stem}"
    return stem


def build_export_filename(values: Mapping[str, Any]) -> str:
    """根据选题标题生成下载文件名，依次回退到主题方向和 article.md。"""
    for key in ("selected_topic", "topic_direction"):
        stem = _sanitize_filename_stem(values.get(key))
        if stem:
            return f"{stem}.md"
    return DEFAULT_EXPORT_FILENAME


def build_markdown_export(values: Mapping[str, Any]) -> Optional[Tuple[str, str]]:
    """
    根据工作流状态生成 Markdown 导出内容。

    Returns:
        (filename, content)；文章不存在或只有空白字符时返回 None。
        正文原样返回，不做任何格式改写。
    """
    content = values.get("article_content")
    if not isinstance(content, str) or not content.strip():
        return None
    return build_export_filename(values), content
