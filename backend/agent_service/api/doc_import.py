"""
文档导入 API 路由
POST /api/doc/import     — 上传并转换文档（返回 Markdown）
POST /api/doc/ingest    — 上传并写入 ChromaDB（会话关联）
"""

from flask import Blueprint, request, jsonify
import logging
import uuid

from services.document_processor import DocumentProcessor

doc_bp = Blueprint("doc", __name__)
logger = logging.getLogger(__name__)

_processor = DocumentProcessor()


@doc_bp.route("/import", methods=["POST"])
def import_document():
    """
    上传文档 → 返回 Markdown 文本

    请求：multipart/form-data
      - file: 文件字段
      - session_id: 可选会话ID（关联上下文）

    返回：
      {
        "success": true,
        "data": {
          "doc_id": "uuid",
          "markdown": "# ...",
          "file_type": "pdf",
          "session_id": "...",
          "char_count": 1234
        }
      }
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "缺少 file 字段"}), 400

    file_storage = request.files["file"]
    filename = file_storage.filename or "unknown"
    session_id = request.form.get("session_id", "").strip() or str(uuid.uuid4())

    result = _processor.process(file_storage, filename)

    if not result["success"]:
        return jsonify({"success": False, "error": result.get("error", "处理失败")}), 400

    markdown = result["markdown"]
    char_count = len(markdown)

    logger.info(
        "文档导入成功 - Session: %s, File: %s, Type: %s, 字符数: %d",
        session_id,
        filename,
        result["file_type"],
        char_count,
    )

    return jsonify(
        {
            "success": True,
            "data": {
                "doc_id": str(uuid.uuid4()),
                "markdown": markdown,
                "file_type": result["file_type"],
                "session_id": session_id,
                "char_count": char_count,
                "note": "可直接将 markdown 内容拼接至对话消息，发给 /api/chat 进行问答",
            },
        }
    )


@doc_bp.route("/ingest", methods=["POST"])
def ingest_document():
    """
    上传文档 → 写入 ChromaDB（追加到知识库）

    请求：multipart/form-data
      - file: 文件字段
      - session_id: 可选会话ID
      - collection: 可选 collection 名称，默认 "carbon_knowledge"

    返回：
      {
        "success": true,
        "data": {
          "doc_id": "uuid",
          "chunks": 5,
          "collection": "carbon_knowledge"
        }
      }
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "缺少 file 字段"}), 400

    file_storage = request.files["file"]
    filename = file_storage.filename or "unknown"
    session_id = request.form.get("session_id", "").strip() or str(uuid.uuid4())
    collection_name = request.form.get("collection", "carbon_knowledge").strip()

    result = _processor.process(file_storage, filename)
    if not result["success"]:
        return jsonify({"success": False, "error": result.get("error", "处理失败")}), 400

    markdown = result["markdown"]

    # 分块写入 ChromaDB
    chunks = _split_into_chunks(markdown, max_chars=800)
    ingested = 0

    try:
        from agents.tools.rag_tool import _chroma_client, _collection, _get_openai_embedding, _keyword_fallback

        if _chroma_client is None or _collection is None:
            return jsonify(
                {
                    "success": False,
                    "error": "ChromaDB 未初始化，请先确认 OPENAI_API_KEY 或 sentence-transformers 已配置",
                }
            ), 500

        doc_id_prefix = str(uuid.uuid4())[:8]
        ids = [f"doc_{doc_id_prefix}_{i}" for i in range(len(chunks))]
        metas = [{"source": filename, "session": session_id, "chunk": i + 1} for i in range(len(chunks))]

        api_key = None
        try:
            import os

            api_key = os.getenv("OPENAI_API_KEY")
        except Exception:
            pass

        if api_key:
            try:
                from agents.tools.rag_tool import _get_openai_embedding

                embeddings = _get_openai_embedding(chunks, api_key)
                _collection.add(ids=ids, documents=chunks, metadatas=metas, embeddings=embeddings)
            except Exception:
                _collection.add(ids=ids, documents=chunks, metadatas=metas)
        else:
            _collection.add(ids=ids, documents=chunks, metadatas=metas)

        ingested = len(chunks)
        logger.info("文档写入 ChromaDB - chunks: %d, collection: %s", ingested, collection_name)

    except Exception as e:
        logger.error("ChromaDB 写入失败: %s", e, exc_info=True)
        return jsonify({"success": False, "error": f"ChromaDB 写入失败: {e}"}), 500

    return jsonify(
        {
            "success": True,
            "data": {
                "doc_id": doc_id_prefix,
                "chunks": ingested,
                "collection": collection_name,
                "session_id": session_id,
                "note": f"已将 {ingested} 个文本块写入 ChromaDB，后续对话将自动检索该内容",
            },
        }
    )


def _split_into_chunks(text: str, max_chars: int = 800, overlap: int = 100) -> list:
    """将长文本切分为重叠小块（用于 ChromaDB 索引）"""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chars
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
    return chunks


@doc_bp.route("/collections", methods=["GET"])
def list_collections():
    """列出 ChromaDB 中的集合"""
    try:
        from agents.tools.rag_tool import _chroma_client

        if _chroma_client is None:
            return jsonify({"success": True, "data": {"collections": [], "note": "ChromaDB 未初始化"}})

        collections = [col.name for col in _chroma_client.list_collections()]
        return jsonify({"success": True, "data": {"collections": collections}})

    except Exception as e:
        logger.error("列出集合失败: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500
