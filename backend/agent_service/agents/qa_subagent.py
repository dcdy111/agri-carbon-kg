"""
子 Agent 1：知识问答（本体知识图谱 RAG + 联网搜索，结构化 trace）
在 chat.py 的知识问答路径中调用，与计算路径的 sub_traces 格式对齐

本地知识库 = 基于官方权威数据集构建的本体知识图谱（CARBON_ONTOLOGY_KB）
- 实体类型：作物、土壤、肥料、地区等
- 关系类型：施用、种植、吸收、排放等
- 碳汇系数：IPCC标准 + 中国本地化数据
作用：作为基础常识库，防止模型犯低级错误
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

from langchain.schema import HumanMessage, SystemMessage

from agents.ontology_payload_builder import build_context_graph_from_rag, normalize_operator_parameters
from llm.qwen_adapter import parse_qwen_response

logger = logging.getLogger(__name__)


def _safe_text(value: Any) -> str:
    return str(value or "").strip()


def _should_force_web_search(user_message: str) -> bool:
    text = _safe_text(user_message)
    if not text:
        return False
    time_sensitive_keywords = (
        "最新",
        "今天",
        "近期",
        "今年",
        "2026",
        "2027",
        "政策",
        "标准",
        "价格",
        "新闻",
        "发布",
        "文件",
    )
    return any(keyword in text for keyword in time_sensitive_keywords)


def _is_simple_web_summary_query(user_message: str) -> bool:
    text = _safe_text(user_message)
    if not text:
        return False
    summary_keywords = ("最新", "近期", "今年", "政策", "新闻", "变化", "发布", "标准", "文件")
    complex_keywords = ("对比", "比较", "原因", "影响机制", "详细分析", "综述", "路线图")
    return any(keyword in text for keyword in summary_keywords) and not any(keyword in text for keyword in complex_keywords)


def _run_rag_lookup(query: str) -> Dict[str, Any]:
    from agents.tools.rag_tool import RagTool

    rag_tool = RagTool()
    rag_structured = rag_tool.search(query)
    raw = rag_tool.run(query)
    return {"structured": rag_structured, "raw": raw}


def _run_web_search(query: str) -> Dict[str, Any]:
    from agents.tools.search_tool import SearchTool

    search_tool = SearchTool()
    return search_tool.search(query)


def _is_direct_rag_answerable(rag_structured: Optional[Dict[str, Any]], force_web_search: bool) -> bool:
    if force_web_search or not isinstance(rag_structured, dict) or not rag_structured.get("hit"):
        return False

    query_type = rag_structured.get("query_type")
    factor_matches = rag_structured.get("factor_matches") or []
    triple_matches = rag_structured.get("triple_matches") or []
    message = _safe_text(rag_structured.get("message"))
    return bool(
        (query_type in {"definition", "factor_lookup", "source_explain"} and (factor_matches or message))
        or (query_type in {"relation_lookup", "general_qa"} and (triple_matches or message))
    )


def _build_direct_rag_answer(rag_structured: Dict[str, Any]) -> str:
    query_type = rag_structured.get("query_type")
    normalized_query = rag_structured.get("normalized_query") or {}
    factor_matches = rag_structured.get("factor_matches") or []
    triple_matches = rag_structured.get("triple_matches") or []
    evidence_cards = rag_structured.get("evidence_cards") or []
    message = _safe_text(rag_structured.get("message"))

    if query_type == "definition" and message:
        return message

    if query_type in {"relation_lookup", "general_qa"} and message:
        return message

    if factor_matches:
        top = factor_matches[0]
        factor_value = top.get("factor")
        factor_text = factor_value if factor_value is not None else top.get("factor_raw")
        entity = _safe_text(top.get("entity")) or _safe_text(normalized_query.get("entity")) or "目标对象"
        gas = _safe_text(top.get("gas")) or _safe_text(normalized_query.get("gas"))
        region = _safe_text(top.get("region")) or _safe_text(normalized_query.get("region"))
        source = _safe_text(top.get("source"))
        factor_name = _safe_text((top.get("conditions") or {}).get("factor_name"))

        parts = [f"本地知识库已命中{entity}"]
        if gas:
            parts.append(gas)
        if factor_name:
            parts.append(factor_name)
        summary = "".join(parts)
        result = f"{summary}，结果为 {factor_text} {_safe_text(top.get('unit'))}。".strip()
        extras = []
        if region:
            extras.append(f"适用地区：{region}")
        if _safe_text(top.get("scene")):
            extras.append(f"场景：{_safe_text(top.get('scene'))}")
        if source:
            extras.append(f"来源：{source}")
        if extras:
            result += "\n" + "；".join(extras) + "。"
        if message and message not in result:
            result += "\n" + message
        return result

    if triple_matches:
        top = triple_matches[0]
        result = f"{_safe_text(top.get('subject'))}与{_safe_text(top.get('object'))}之间的关系是“{_safe_text(top.get('predicate'))}”。"
        if _safe_text(top.get("source")):
            result += f"\n来源：{_safe_text(top.get('source'))}。"
        if message:
            result += "\n" + message
        return result

    if evidence_cards:
        top = evidence_cards[0]
        return f"{_safe_text(top.get('title'))}：{_safe_text(top.get('text'))}"

    return message or "本地知识库已命中相关结构化结果。"


def _build_direct_web_answer(search_result: Dict[str, Any]) -> str:
    if not isinstance(search_result, dict):
        return ""
    if search_result.get("offline"):
        return _safe_text(search_result.get("text"))

    lines: List[str] = []
    summary = _safe_text(search_result.get("summary"))
    provider = _safe_text(search_result.get("provider"))
    if summary:
        lines.append(summary)

    results = search_result.get("results") or []
    if results:
        lines.append("可参考以下来源：")
        for item in results[:3]:
            title = _safe_text(item.get("title")) or "无标题"
            snippet = _safe_text(item.get("snippet"))
            url = _safe_text(item.get("url"))
            line = f"- {title}"
            if snippet:
                line += f"：{snippet[:100]}"
            if url:
                line += f"（{url}）"
            lines.append(line)

    if provider:
        suffix = "（缓存命中）" if search_result.get("cache_hit") else ""
        lines.append(f"以上内容基于 {provider} 联网检索结果整理{suffix}。")
    return "\n".join(lines).strip()


def run_qa_subagent(
    llm,
    user_message: str,
    normalizer_result: Optional[Dict[str, Any]] = None,
    context_docs: Optional[str] = None,
    memory_context: Optional[Dict[str, Any]] = None,
    *,
    use_rag: bool = True,
    use_search: bool = True,
) -> Dict[str, Any]:
    """
    子 Agent 1：知识问答（RAG 检索 + 联网搜索 → LLM 整合 → 结构化 trace）

    Args:
        llm: LLM 实例
        user_message: 用户原始输入
        normalizer_result: 输入规范化结果（可选，用于 prompt 增强）
        context_docs: 会话关联的文档内容（如有上传文档，直接拼入上下文）
        use_rag: 是否启用本地知识库检索
        use_search: 是否启用联网搜索（本地知识库未命中时自动触发）

    Returns:
        结构化 trace（含 retrieval_rag / retrieval_web 记录）：
        {
            "role": "subagent_1_qa",
            "retrieval_rag": "本体知识图谱检索结果（实体/关系/系数）",
            "retrieval_web": "联网搜索结果",
            "context_docs": "用户上传的关联文档内容（有则为 string）",
            "answer": "最终答复文本",
            "llm_reasoning": "LLM 推理过程（如有）",
            "sources": ["来源列表"]
        }
    """
    traces: Dict[str, Any] = {
        "role": "subagent_1_qa",
        "retrieval_rag": None,
        "retrieval_rag_structured": None,
        "retrieval_web": None,
        "context_docs": context_docs or None,
        "answer": "",
        "llm_reasoning": "",
        "sources": [],
        "graph": None,
        "evidence": [],
        "answer_blocks": [],
        "calculation": {"result": None},
    }

    # ── Step 1: 本地知识库检索（RAG） ──────────────────────────────
    rag_content: Optional[str] = None
    rag_structured: Optional[Dict[str, Any]] = None
    web_structured: Optional[Dict[str, Any]] = None
    effective_message = user_message
    memory_text = _safe_text((memory_context or {}).get("context_text"))
    if memory_text:
        effective_message = f"{user_message}\n当前会话记忆：{memory_text}"
    force_web_search = _should_force_web_search(user_message)
    if use_rag and use_search and force_web_search:
        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                rag_future = executor.submit(_run_rag_lookup, effective_message)
                web_future = executor.submit(_run_web_search, effective_message)
                rag_result = rag_future.result()
                web_structured = web_future.result()

            rag_structured = rag_result.get("structured")
            raw = rag_result.get("raw")
            if rag_structured and rag_structured.get("hit"):
                traces["retrieval_rag_structured"] = rag_structured
                traces["graph"] = build_context_graph_from_rag(rag_structured)
                traces["evidence"] = _build_evidence_cards(rag_structured)
                traces["calculation"] = _build_calculation_payload(rag_structured)
                traces["answer_blocks"] = _build_answer_blocks(rag_structured)
            if raw and "未找到" not in raw and "知识库中未找到" not in raw:
                rag_content = raw
                traces["retrieval_rag"] = raw
                traces["sources"].append("本地知识库（rag_kb）")
                logger.info("RAG 检索命中，长度: %d", len(raw))
            web_raw = _build_direct_web_answer(web_structured or {})
            if web_raw and "离线模式" not in web_raw:
                web_content = web_raw
                traces["retrieval_web"] = web_raw
                traces["retrieval_web_structured"] = web_structured
                traces["sources"].append("联网搜索")
                logger.info("联网搜索命中，长度: %d", len(web_raw))
        except Exception as e:
            logger.warning("并行检索失败，回退串行执行: %s", e)

    if use_rag and rag_structured is None:
        try:
            rag_result = _run_rag_lookup(effective_message)
            rag_structured = rag_result.get("structured")
            raw = rag_result.get("raw")
            if rag_structured and rag_structured.get("hit"):
                traces["retrieval_rag_structured"] = rag_structured
                traces["graph"] = build_context_graph_from_rag(rag_structured)
                traces["evidence"] = _build_evidence_cards(rag_structured)
                traces["calculation"] = _build_calculation_payload(rag_structured)
                traces["answer_blocks"] = _build_answer_blocks(rag_structured)
            if raw and "未找到" not in raw and "知识库中未找到" not in raw:
                rag_content = raw
                traces["retrieval_rag"] = raw
                traces["sources"].append("本地知识库（rag_kb）")
                logger.info("RAG 检索命中，长度: %d", len(raw))
        except Exception as e:
            logger.warning("RAG 检索失败: %s", e)

    # ── Step 2: 联网搜索（RAG 未命中或强制） ────────────────────────
    if _is_direct_rag_answerable(rag_structured, force_web_search):
        traces["answer"] = _build_direct_rag_answer(rag_structured or {})
        traces["answer_blocks"] = _merge_answer_blocks(traces["answer"], traces.get("answer_blocks") or [])
        return traces

    web_content: Optional[str] = traces.get("retrieval_web")
    if use_search and not web_content and (not rag_content or force_web_search):
        try:
            web_structured = _run_web_search(effective_message)
            raw = _build_direct_web_answer(web_structured or {})
            if raw and "离线模式" not in raw:
                web_content = raw
                traces["retrieval_web"] = raw
                traces["retrieval_web_structured"] = web_structured
                traces["sources"].append("联网搜索")
                logger.info("联网搜索命中，长度: %d", len(raw))
        except Exception as e:
            logger.warning("联网搜索失败: %s", e)

    if web_structured and _is_simple_web_summary_query(user_message) and (not rag_content or force_web_search):
        direct_web_answer = _build_direct_web_answer(web_structured)
        if direct_web_answer:
            traces["answer"] = direct_web_answer
            traces["answer_blocks"] = _merge_answer_blocks(traces["answer"], traces.get("answer_blocks") or [])
            return traces

    # ── Step 3: LLM 整合回答 ──────────────────────────────────────
    system_prompt = _build_qa_system_prompt(normalizer_result)
    user_prompt = _build_qa_user_prompt(
        user_message,
        normalizer_result,
        rag_content,
        web_content,
        context_docs,
        memory_context,
    )

    try:
        response = llm.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
        parsed = parse_qwen_response(response)
        content = parsed.get("content", "")
        reasoning = parsed.get("reasoning_content", "")

        traces["answer"] = content or ""
        traces["llm_reasoning"] = reasoning or ""

        if reasoning:
            logger.info("QA 推理过程: %s...", reasoning[:200])

        if not content:
            traces["answer"] = _fallback_answer(user_message, rag_content, web_content)

    except Exception as e:
        logger.error("知识问答 LLM 调用失败: %s", e, exc_info=True)
        traces["answer"] = _fallback_answer(user_message, rag_content, web_content)

    traces["answer_blocks"] = _merge_answer_blocks(traces["answer"], traces.get("answer_blocks") or [])
    return traces


def _build_qa_system_prompt(normalizer_result: Optional[Dict[str, Any]]) -> str:
    norm = normalizer_result or {}
    constitution = norm.get("constitution", "UNKNOWN")
    semantic_field = norm.get("semantic_field", "GENERAL")

    field_desc = {
        "CARBON_SINK": "碳汇（碳吸收、固碳、生物量）",
        "CARBON_SOURCE": "碳源（碳排放、化肥、燃油、畜禽）",
        "CARBON_EFFICIENCY": "碳效（碳效率、减排效益对比）",
        "GENERAL": "通用碳源碳汇领域",
    }.get(semantic_field, "通用碳源碳汇领域")

    return f"""你是一个碳源、碳汇与碳效领域的知识专家（{field_desc}）。

你的职责：
1. 准确回答用户关于碳汇、农业碳排放、碳效相关的知识问题
2. 整合本地知识库检索结果（若有）和联网搜索结果（若有）
3. 回答要科学、准确、易懂；如不确定，诚实说明

体质/对象参考（来自输入规范化）：{constitution}

请用简洁、专业但易懂的语言回答。如涉及数据，尽量给出参考来源。"""


def _build_qa_user_prompt(
    message: str,
    normalizer_result: Optional[Dict[str, Any]],
    rag_content: Optional[str],
    web_content: Optional[str],
    context_docs: Optional[str],
    memory_context: Optional[Dict[str, Any]],
) -> str:
    parts = [f"用户问题：{message}"]

    if normalizer_result and normalizer_result.get("keywords_extracted"):
        parts.append(f"提取的关键词：{', '.join(normalizer_result['keywords_extracted'])}")

    if _safe_text((memory_context or {}).get("context_text")):
        parts.append(f"\n【当前会话记忆】\n{_safe_text((memory_context or {}).get('context_text'))}")

    if context_docs:
        parts.append(f"\n【会话关联文档内容】\n{context_docs[:4000]}")

    if rag_content:
        parts.append(f"\n【本地知识库检索结果】\n{rag_content[:3000]}")

    if web_content:
        parts.append(f"\n【联网搜索结果】\n{web_content[:3000]}")

    parts.append("\n请基于上述信息（优先使用知识库/搜索结果）回答用户问题。")
    return "\n".join(parts)


def _fallback_answer(message: str, rag_content: Optional[str], web_content: Optional[str]) -> str:
    body = "【知识问答】\n\n"
    if rag_content:
        body += f"本地知识库：\n{rag_content[:500]}\n\n"
    if web_content:
        body += f"联网结果：\n{web_content[:500]}\n\n"

    body += """碳汇知识小贴士：

1. **碳汇**：吸收并储存 CO₂ 的过程与机制（森林碳汇、土壤碳汇、农业碳汇）。
2. **碳源**：向大气释放 CO₂ 的过程（化肥生产与使用、畜禽养殖、稻田甲烷）。
3. **碳效**：单位产出对应的碳排放或碳吸收效率。

如需精确计算碳汇量或碳排放量，请说明作物/牲畜类型、产量、面积等信息，我将为您计算。
"""
    return body


def _build_evidence_cards(rag_structured: Dict[str, Any]) -> List[Dict[str, Any]]:
    cards = []
    factor_matches = rag_structured.get("factor_matches") or []
    evidence_cards = rag_structured.get("evidence_cards") or []
    triple_matches = rag_structured.get("triple_matches") or []

    for factor in factor_matches[:3]:
        factor_value = factor.get("factor")
        factor_text = factor_value if factor_value is not None else factor.get("factor_raw")
        cards.append(
            {
                "title": _safe_text(factor.get("conditions", {}).get("factor_name")) or "因子记录",
                "text": f"{_safe_text(factor.get('entity'))} / {_safe_text(factor.get('gas'))}: {factor_text} {_safe_text(factor.get('unit'))}".strip(),
                "source": _safe_text(factor.get("source")),
                "tag": _safe_text(factor.get("scene")) or "factor",
            }
        )

    for card in evidence_cards[:4]:
        cards.append(
            {
                "title": _safe_text(card.get("title")) or "证据卡片",
                "text": _safe_text(card.get("text"))[:160],
                "source": _safe_text(card.get("source")),
                "tag": "evidence",
            }
        )

    if not cards:
        for triple in triple_matches[:3]:
            cards.append(
                {
                    "title": _safe_text(triple.get("predicate")) or "关系知识",
                    "text": f"{_safe_text(triple.get('subject'))} - {_safe_text(triple.get('predicate'))} -> {_safe_text(triple.get('object'))}",
                    "source": _safe_text(triple.get("source")),
                    "tag": "relation",
                }
            )
    return cards


def _build_calculation_payload(rag_structured: Dict[str, Any]) -> Dict[str, Any]:
    factor_matches = rag_structured.get("factor_matches") or []
    if not factor_matches:
        return {"kind": None, "result": None, "operator": None, "error": None}

    top = factor_matches[0]
    factor_value = top.get("factor")
    if factor_value is None:
        return {"kind": None, "result": None, "operator": None, "error": None}

    return {
        "kind": "factor_result",
        "result": {
            "value": factor_value,
            "unit": top.get("unit"),
            "formula": None,
            "description": _safe_text(top.get("conditions", {}).get("factor_name")) or _safe_text(top.get("scene")),
            "reasoning": f"命中 {_safe_text(top.get('source'))} 的结构化因子记录",
            "inputs": normalize_operator_parameters({
                "entity": _safe_text(top.get("entity")),
                "gas": _safe_text(top.get("gas")),
                "region": _safe_text(top.get("region")),
            }),
        },
        "operator": None,
        "error": None,
    }


def _build_answer_blocks(rag_structured: Dict[str, Any]) -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = []
    normalized_query = rag_structured.get("normalized_query") or {}
    if normalized_query:
        items = [f"{key}: {value}" for key, value in normalized_query.items()]
        blocks.append({"type": "query", "title": "归一化查询", "content": "；".join(items)})

    factor_matches = rag_structured.get("factor_matches") or []
    if factor_matches:
        top = factor_matches[0]
        factor_text = top.get("factor") if top.get("factor") is not None else top.get("factor_raw")
        blocks.append(
            {
                "type": "factor",
                "title": "核心结果",
                "content": f"{_safe_text(top.get('entity'))} / {_safe_text(top.get('gas'))}: {factor_text} {_safe_text(top.get('unit'))}".strip(),
            }
        )

    triple_matches = rag_structured.get("triple_matches") or []
    if triple_matches:
        triple = triple_matches[0]
        blocks.append(
            {
                "type": "relation",
                "title": "关系知识",
                "content": f"{_safe_text(triple.get('subject'))} - {_safe_text(triple.get('predicate'))} -> {_safe_text(triple.get('object'))}",
            }
        )
    return blocks


def _merge_answer_blocks(answer: str, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged = [{"type": "summary", "title": "回答文本", "content": answer}]
    merged.extend(blocks)
    return merged


def format_qa_trace_for_response(qa_trace: Dict[str, Any]) -> str:
    """将 QA trace 转为对用户可见的文本（附加信息来源说明）"""
    answer = qa_trace.get("answer", "")
    sources = qa_trace.get("sources") or []

    if sources:
        source_line = "📚 信息来源：" + " / ".join(sources)
        return f"{answer}\n\n{source_line}"
    return answer
