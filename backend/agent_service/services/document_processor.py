"""
文档导入服务：PDF/Word → Markdown 转换
供 API 路由调用，将上传文档转为可喂给主 Agent 的 Markdown 文本
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


def extract_pdf_text(file_path: str) -> str:
    """
    从 PDF 提取文本（优先 pdfminer，降级 pypdf）
    """
    try:
        from pdfminer.high_level import extract_text

        return extract_text(file_path)
    except ImportError:
        pass

    try:
        import pypdf

        reader = pypdf.PdfReader(file_path)
        parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                parts.append(text)
        return "\n\n".join(parts)
    except ImportError:
        logger.warning("PDF 库均未安装，请 pip install pdfminer.six 或 pypdf")
        return ""


def extract_word_text(file_path: str) -> str:
    """
    从 .docx（Word）提取文本（python-docx）
    .doc 暂不支持（需 antiword 或 abiword）
    """
    try:
        from docx import Document

        doc = Document(file_path)
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        return "\n\n".join(parts)
    except ImportError:
        logger.warning("python-docx 未安装，请 pip install python-docx")
        return ""


def extract_txt_text(file_path: str) -> str:
    """纯文本文件直接读取"""
    encodings = ["utf-8", "gbk", "gb2312", "latin-1"]
    for enc in encodings:
        try:
            with open(file_path, encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(file_path, errors="replace") as f:
        return f.read()


def _md_heading(text: str) -> str:
    """简单的 Markdown 标题检测（用下划线包围的转为标题）"""
    text = text.strip()
    if re.fullmatch(r"_+[^_]+_+", text):
        return f"## {text.strip('_')}"
    return text


def _md_list_item(text: str) -> str:
    """普通文本行中检测列表项并转换"""
    stripped = text.strip()
    if re.match(r"^[-*+]\s", stripped) or re.match(r"^\d+[.、]\s", stripped):
        return stripped
    return text


def _clean_text(raw: str) -> str:
    """清理 PDF/Word 提取后的常见噪音字符"""
    cleaned = raw.replace("\r\n", "\n").replace("\r", "\n")

    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", cleaned)

    cleaned = re.sub(r"\n{4,}", "\n\n\n", cleaned)

    lines = cleaned.split("\n")
    result = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            result.append("")
        else:
            heading = _md_heading(stripped)
            list_item = _md_list_item(heading)
            result.append(list_item)

    return "\n".join(result).strip()


def convert_to_markdown(raw_text: str, source_filename: str = "") -> str:
    """
    将提取的纯文本转为更规范的 Markdown
    - 添加文件头（标题 + 提取时间）
    - 分段处理
    - 检测章节标题
    """
    lines = _clean_text(raw_text).split("\n")

    heading_candidates = []
    body_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            body_lines.append("")
            continue
        if len(stripped) <= 60 and re.match(r"^[「『【《第][一二三四五六七八九十\d]+", stripped[:6]):
            heading_candidates.append(f"## {stripped}")
        else:
            body_lines.append(line)

    body_clean = []
    prev_empty = False
    for line in body_lines:
        if line.strip() == "":
            if not prev_empty:
                body_clean.append("")
                prev_empty = True
        else:
            body_clean.append(line)
            prev_empty = False

    markdown_body = "\n\n".join(body_clean)

    import datetime

    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    header = f"<!-- 文档导入 | 来源: {source_filename} | 提取时间: {timestamp} -->\n"

    return f"{header}{markdown_body}"


def process_document(file_path: str, original_filename: str = "") -> Tuple[str, str]:
    """
    主入口：识别文件类型 → 提取文本 → 转为 Markdown

    Returns:
        (markdown_text, file_type)
    """
    if not original_filename:
        original_filename = os.path.basename(file_path)

    ext = Path(original_filename).suffix.lower()

    if ext in (".pdf",):
        raw_text = extract_pdf_text(file_path)
        ftype = "pdf"
    elif ext in (".docx",):
        raw_text = extract_word_text(file_path)
        ftype = "docx"
    elif ext in (".txt", ".md"):
        raw_text = extract_txt_text(file_path)
        ftype = "txt"
    elif ext in (".doc",):
        raw_text = "[.doc 格式暂不支持，请另存为 .docx 后重试]"
        ftype = "doc"
        logger.warning(".doc 文件暂不支持，建议用户另存为 .docx")
    else:
        raw_text = f"[未知文件类型 {ext}，支持格式：pdf, docx, txt]"
        ftype = ext

    if not raw_text.strip():
        return "[文档内容为空或无法提取]", ftype

    return convert_to_markdown(raw_text, original_filename), ftype


class DocumentProcessor:
    """文档导入处理器（API 层封装）"""

    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_EXTENSIONS: set = {".pdf", ".docx", ".txt", ".md"}

    def __init__(self):
        self._temp_dir = tempfile.gettempdir()

    def validate_file(self, filename: str, file_size: int) -> Tuple[bool, str]:
        """验证文件是否允许处理"""
        ext = Path(filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            return False, f"不支持的文件类型 {ext}，允许：{', '.join(sorted(self.ALLOWED_EXTENSIONS))}"

        max_bytes = self.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            return False, f"文件超过 {self.MAX_FILE_SIZE_MB} MB 限制"

        return True, "ok"

    def process(self, file_storage, filename: str) -> dict:
        """
        处理 Flask/Werkzeug 文件上传对象

        Returns:
            {
                "success": True/False,
                "markdown": "...",
                "file_type": "pdf/docx/txt",
                "error": "..."
            }
        """
        import werkzeug.datastructures

        file_size = 0
        if hasattr(file_storage, "content_length") and file_storage.content_length:
            file_size = file_storage.content_length

        ok, msg = self.validate_file(filename, file_size)
        if not ok:
            return {"success": False, "error": msg, "markdown": "", "file_type": ""}

        suffix = Path(filename).suffix.lower()
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)

        try:
            file_storage.save(tmp_path)

            markdown_text, ftype = process_document(tmp_path, filename)

            if ftype == "doc":
                return {
                    "success": False,
                    "error": msg,
                    "markdown": "",
                    "file_type": "doc",
                }

            return {
                "success": True,
                "markdown": markdown_text,
                "file_type": ftype,
                "error": "",
            }
        except Exception as e:
            logger.error("文档处理失败: %s", e, exc_info=True)
            return {"success": False, "error": str(e), "markdown": "", "file_type": ""}
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass