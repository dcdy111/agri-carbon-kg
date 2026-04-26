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

import copy
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

from langchain.schema import HumanMessage, SystemMessage

from agents.ontology_payload_builder import build_context_graph_from_rag, normalize_operator_parameters
from llm.qwen_adapter import parse_qwen_response
from operators.carbon_operators import CropPhotosynthesisCarbonSinkOperator

logger = logging.getLogger(__name__)
_REGION_HINTS = ("西南", "四川", "重庆", "贵州", "云南", "西南地区", "重庆市", "四川省", "贵州省", "云南省")
_GAS_HINTS = ("CH4", "N2O", "CO2", "甲烷", "氧化亚氮", "二氧化碳")
_ENTITY_HINTS = ("水稻", "小麦", "玉米", "大豆", "油菜", "氮肥", "尿素", "秸秆还田", "免耕", "生物炭")
_OFFICIAL_SOURCE_LINKS = {
    "国家温室气体排放因子数据库": "https://data.ncsc.org.cn/factories/index",
    "IPCC EFDB": "https://www.ipcc-nggip.iges.or.jp/EFDB/find_ef_main.php",
    "中国农业科学院农业环境与可持续发展研究所": "https://ieda.caas.cn/",
    "杨皓然2015研究 / ecoagri.ac.cn": "https://www.ecoagri.ac.cn/",
}


def _safe_text(value: Any) -> str:
    return str(value or "").strip()


def _looks_like_url(value: Any) -> bool:
    text = _safe_text(value)
    return text.startswith("http://") or text.startswith("https://")


def _resolve_evidence_link(source: Any = None, reference: Any = None, explicit_url: Any = None) -> str:
    if _looks_like_url(explicit_url):
        return _safe_text(explicit_url)
    if _looks_like_url(source):
        return _safe_text(source)
    if isinstance(reference, list):
        for item in reference:
            if _looks_like_url(item):
                return _safe_text(item)
            if _safe_text(item) in _OFFICIAL_SOURCE_LINKS:
                return _OFFICIAL_SOURCE_LINKS[_safe_text(item)]
    elif _looks_like_url(reference):
        return _safe_text(reference)
    elif _safe_text(reference) in _OFFICIAL_SOURCE_LINKS:
        return _OFFICIAL_SOURCE_LINKS[_safe_text(reference)]

    source_text = _safe_text(source)
    return _OFFICIAL_SOURCE_LINKS.get(source_text, "")


def _make_evidence_item(
    *,
    title: str,
    text: str,
    evidence_type: str,
    level: str,
    source: str = "",
    source_id: str = "",
    condition: str = "",
    link: str = "",
    priority: int = 99,
    tag: str = "",
) -> Dict[str, Any]:
    return {
        "title": _safe_text(title) or "证据说明",
        "text": _safe_text(text),
        "type": evidence_type,
        "level": level,
        "source": _safe_text(source),
        "source_id": _safe_text(source_id),
        "condition": _safe_text(condition),
        "link": _safe_text(link),
        "priority": priority,
        "tag": _safe_text(tag) or evidence_type,
    }


def _merge_evidence_items(*groups: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    merged: List[Dict[str, Any]] = []
    seen = set()
    for group in groups:
        for item in group or []:
            key = (
                _safe_text(item.get("title")),
                _safe_text(item.get("source")),
                _safe_text(item.get("text")),
            )
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
    merged.sort(key=lambda item: (int(item.get("priority", 99)), _safe_text(item.get("title"))))
    return merged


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


def _is_explanation_query(user_message: str) -> bool:
    text = _safe_text(user_message)
    if not text:
        return False
    explanation_keywords = ("为什么", "为何", "原因", "机制", "怎么会", "如何产生", "产生甲烷", "原理")
    return any(keyword in text for keyword in explanation_keywords)


def _format_condition_text(value: Any) -> str:
    if isinstance(value, dict):
        parts = [f"{_safe_text(key)}={_safe_text(val)}" for key, val in value.items() if _safe_text(val)]
        return "；".join(parts)
    if isinstance(value, list):
        parts = [_safe_text(item) for item in value if _safe_text(item)]
        return "；".join(parts)
    return _safe_text(value)


def _filter_rag_structured_for_query(user_message: str, rag_structured: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not isinstance(rag_structured, dict):
        return rag_structured

    filtered = copy.deepcopy(rag_structured)
    normalized_query = filtered.get("normalized_query") or {}
    factor_matches = filtered.get("factor_matches") or []

    if _is_simple_web_summary_query(user_message) and not normalized_query:
        filtered["factor_matches"] = []
        filtered["evidence_cards"] = []
        filtered["triple_matches"] = []
        filtered["entity_matches"] = []
        filtered["hit"] = False
        filtered["message"] = ""
        return filtered

    if _is_explanation_query(user_message) and factor_matches:
        filtered["factor_matches"] = factor_matches[:1]
        filtered["evidence_cards"] = (filtered.get("evidence_cards") or [])[:2]

    return filtered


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


def _build_web_evidence_cards(search_result: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not isinstance(search_result, dict):
        return []

    cards: List[Dict[str, Any]] = []
    provider = _safe_text(search_result.get("provider")) or "联网检索"
    summary = _safe_text(search_result.get("summary"))
    if summary:
        cards.append(
            _make_evidence_item(
                title="联网检索摘要",
                text=summary[:180],
                evidence_type="web_source",
                level="strong",
                source=provider,
                source_id="web_summary",
                link=_resolve_evidence_link(source=provider),
                priority=4,
                tag="web",
            )
        )

    for idx, item in enumerate((search_result.get("results") or [])[:3], start=1):
        title = _safe_text(item.get("title")) or f"联网来源 {idx}"
        snippet = _safe_text(item.get("snippet"))[:180]
        url = _safe_text(item.get("url"))
        cards.append(
            _make_evidence_item(
                title=title,
                text=snippet or url,
                evidence_type="web_source",
                level="strong",
                source=url or provider,
                source_id=url or f"web_{idx}",
                link=_resolve_evidence_link(source=url or provider, explicit_url=url),
                priority=5 + idx,
                tag="web",
            )
        )
    return cards


def _contains_any(text: str, candidates: tuple[str, ...]) -> bool:
    return any(candidate in text for candidate in candidates)


def _build_crop_sink_comparison_trace(user_message: str) -> Optional[Dict[str, Any]]:
    text = _safe_text(user_message)
    if not text:
        return None

    compare_keywords = ("对比", "比较", "差异", "哪个更", "谁更", "高于", "低于")
    sink_keywords = ("碳汇能力", "固碳能力", "碳吸收率", "固碳系数", "碳汇系数", "碳效")
    negative_keywords = ("甲烷", "CH4", "氧化亚氮", "N2O", "排放")
    if not any(keyword in text for keyword in compare_keywords):
        return None
    if not any(keyword in text for keyword in sink_keywords):
        return None
    if any(keyword in text for keyword in negative_keywords):
        return None

    crop_rates = CropPhotosynthesisCarbonSinkOperator.CARBON_RATES
    crops = [crop for crop in crop_rates if crop in text]
    if len(crops) < 2:
        return None

    crop1, crop2 = crops[:2]
    rate1 = crop_rates[crop1]
    rate2 = crop_rates[crop2]
    higher_crop, higher_rate, lower_crop, lower_rate = (
        (crop1, rate1, crop2, rate2) if rate1 >= rate2 else (crop2, rate2, crop1, rate1)
    )

    answer = (
        f"若只比较单位产量对应的固碳能力，{higher_crop}更高。"
        f"{higher_crop}的碳吸收率约为 {higher_rate} kg C/kg，"
        f"{lower_crop}约为 {lower_rate} kg C/kg。"
        "这表示在相同产量下，前者对应的固碳量更大。"
    )
    if "同面积" in text or "同样面积" in text:
        answer += " 但如果要比较同面积总碳汇，还需要结合两种作物的单位面积产量。"
    answer += " 该比较基于杨皓然2015研究中作物碳吸收率参数。"

    pseudo_rag = {
        "hit": True,
        "query_type": "relation_lookup",
        "normalized_query": {
            "entity": crop1,
            "comparison_entity": crop2,
            "indicator": "碳汇能力",
        },
        "entity_matches": [
            {"canonical_name": crop1, "entity_type": "作物", "labels": ["碳汇"]},
            {"canonical_name": crop2, "entity_type": "作物", "labels": ["碳汇"]},
        ],
        "factor_matches": [
            {
                "id": f"crop_sink_rate_{crop1}",
                "entity": crop1,
                "entity_type": "作物",
                "scene": "农作物光合作用固碳计算",
                "region": None,
                "gas": "CO2",
                "factor": rate1,
                "unit": "kg C/kg",
                "conditions": {"factor_name": "碳吸收率"},
                "source": "杨皓然2015研究 / ecoagri.ac.cn",
                "source_id": f"crop_sink_rate_{crop1}",
                "source_priority": 1,
            },
            {
                "id": f"crop_sink_rate_{crop2}",
                "entity": crop2,
                "entity_type": "作物",
                "scene": "农作物光合作用固碳计算",
                "region": None,
                "gas": "CO2",
                "factor": rate2,
                "unit": "kg C/kg",
                "conditions": {"factor_name": "碳吸收率"},
                "source": "杨皓然2015研究 / ecoagri.ac.cn",
                "source_id": f"crop_sink_rate_{crop2}",
                "source_priority": 1,
            },
        ],
        "triple_matches": [
            {
                "id": f"{higher_crop}_higher_than_{lower_crop}",
                "subject": higher_crop,
                "predicate": "碳吸收率高于",
                "object": lower_crop,
                "subject_type": "作物",
                "object_type": "作物",
                "source": "杨皓然2015研究 / ecoagri.ac.cn",
            }
        ],
        "evidence_cards": [],
        "message": answer,
    }

    evidence = [
        _make_evidence_item(
            title=f"{crop1}碳吸收率",
            text=f"{crop1}碳吸收率约为 {rate1} kg C/kg。",
            evidence_type="factor",
            level="strong",
            source="杨皓然2015研究 / ecoagri.ac.cn",
            source_id=f"crop_sink_rate_{crop1}",
            link=_resolve_evidence_link(source="杨皓然2015研究 / ecoagri.ac.cn"),
            priority=1,
            tag="factor",
        ),
        _make_evidence_item(
            title=f"{crop2}碳吸收率",
            text=f"{crop2}碳吸收率约为 {rate2} kg C/kg。",
            evidence_type="factor",
            level="strong",
            source="杨皓然2015研究 / ecoagri.ac.cn",
            source_id=f"crop_sink_rate_{crop2}",
            link=_resolve_evidence_link(source="杨皓然2015研究 / ecoagri.ac.cn"),
            priority=1,
            tag="factor",
        ),
        _make_evidence_item(
            title="比较依据",
            text=f"当前比较基于作物单位产量碳吸收率：{higher_crop}高于{lower_crop}。",
            evidence_type="operator_rule",
            level="medium",
            source="system",
            source_id="crop_sink_compare_rule",
            priority=10,
            tag="rule",
        ),
    ]

    answer_blocks = [
        {"type": "summary", "title": "回答文本", "content": answer},
        {"type": "query", "title": "归一化查询", "content": f"entity: {crop1}；comparison_entity: {crop2}；indicator: 碳汇能力"},
        {"type": "factor", "title": "核心结果", "content": f"{higher_crop}({higher_rate}) > {lower_crop}({lower_rate}) kg C/kg"},
    ]

    graph = {
        "mode": "comparison_graph",
        "focus_entity": crop1,
        "focus_path": [crop1, crop2, "碳吸收率"],
        "summary": "围绕作物碳吸收率差异构建的局部比较图谱",
        "knowledge_graph": {
            "nodes": [
                {"id": "crop1", "label": crop1, "name": crop1, "type": "作物", "entity_type": "作物", "labels": ["碳汇"], "symbolSize": 44, "is_focus": True},
                {"id": "crop2", "label": crop2, "name": crop2, "type": "作物", "entity_type": "作物", "labels": ["碳汇"], "symbolSize": 44, "is_focus": False},
                {"id": "rate1", "label": f"{rate1} kg C/kg", "name": f"{rate1} kg C/kg", "type": "因子值", "entity_type": "因子值", "labels": ["碳吸收率"], "symbolSize": 32},
                {"id": "rate2", "label": f"{rate2} kg C/kg", "name": f"{rate2} kg C/kg", "type": "因子值", "entity_type": "因子值", "labels": ["碳吸收率"], "symbolSize": 32},
            ],
            "edges": [
                {"id": "e1", "source": "crop1", "target": "rate1", "source_label": crop1, "target_label": f"{rate1} kg C/kg", "relation": "碳吸收率", "context": {"source": "杨皓然2015研究 / ecoagri.ac.cn"}},
                {"id": "e2", "source": "crop2", "target": "rate2", "source_label": crop2, "target_label": f"{rate2} kg C/kg", "relation": "碳吸收率", "context": {"source": "杨皓然2015研究 / ecoagri.ac.cn"}},
                {"id": "e3", "source": "crop1" if rate1 >= rate2 else "crop2", "target": "crop2" if rate1 >= rate2 else "crop1", "source_label": higher_crop, "target_label": lower_crop, "relation": "碳吸收率高于", "context": {"source": "杨皓然2015研究 / ecoagri.ac.cn"}},
            ],
        },
    }
    graph["knowledge_graph"]["links"] = list(graph["knowledge_graph"]["edges"])

    return {
        "role": "subagent_1_qa",
        "retrieval_rag": answer,
        "retrieval_rag_structured": pseudo_rag,
        "retrieval_web": None,
        "context_docs": None,
        "answer": answer,
        "llm_reasoning": "",
        "sources": ["本地规则比较", "杨皓然2015研究 / ecoagri.ac.cn"],
        "graph": graph,
        "evidence": evidence,
        "answer_blocks": answer_blocks,
        "calculation": {"kind": None, "result": None, "operator": None, "error": None},
        "timings": {},
    }


def _build_retrieval_query(user_message: str, memory_context: Optional[Dict[str, Any]]) -> str:
    text = _safe_text(user_message)
    params = (memory_context or {}).get("operator_parameters") or {}
    if not text or not params:
        return text

    supplements: List[str] = []
    if not _contains_any(text, _ENTITY_HINTS) and params.get("entity"):
        supplements.append(str(params.get("entity")))
    if not _contains_any(text, _GAS_HINTS) and params.get("gas"):
        supplements.append(str(params.get("gas")))
    if not _contains_any(text, _REGION_HINTS) and params.get("region"):
        supplements.append(str(params.get("region")))
    if "稻" in (params.get("entity") or "") and "单季稻" not in text and params.get("rice_type"):
        supplements.append(str(params.get("rice_type")))

    if not supplements:
        return text
    return f"{text} {' '.join(supplements)}"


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
        "timings": {},
    }

    direct_compare_trace = _build_crop_sink_comparison_trace(user_message)
    if direct_compare_trace:
        return direct_compare_trace

    # ── Step 1: 本地知识库检索（RAG） ──────────────────────────────
    rag_content: Optional[str] = None
    rag_structured: Optional[Dict[str, Any]] = None
    web_structured: Optional[Dict[str, Any]] = None
    effective_message = user_message
    memory_text = _safe_text((memory_context or {}).get("context_text"))
    if memory_text:
        effective_message = f"{user_message}\n当前会话记忆：{memory_text}"
    retrieval_query = _build_retrieval_query(user_message, memory_context)
    force_web_search = _should_force_web_search(user_message)
    if use_rag and use_search and force_web_search:
        try:
            stage_started_at = time.perf_counter()
            with ThreadPoolExecutor(max_workers=2) as executor:
                rag_future = executor.submit(_run_rag_lookup, retrieval_query)
                web_future = executor.submit(_run_web_search, effective_message)
                rag_result = rag_future.result()
                web_structured = web_future.result()
            traces["timings"]["parallel_retrieval"] = round(time.perf_counter() - stage_started_at, 4)

            rag_structured = _filter_rag_structured_for_query(user_message, rag_result.get("structured"))
            raw = rag_result.get("raw")
            if rag_structured and rag_structured.get("hit"):
                traces["retrieval_rag_structured"] = rag_structured
                traces["graph"] = build_context_graph_from_rag(rag_structured)
                traces["evidence"] = _build_evidence_cards(rag_structured, user_message)
                traces["calculation"] = _build_calculation_payload(rag_structured, user_message)
                traces["answer_blocks"] = _build_answer_blocks(rag_structured, user_message)
            if raw and "未找到" not in raw and "知识库中未找到" not in raw:
                if rag_structured and rag_structured.get("hit"):
                    rag_content = raw
                    traces["retrieval_rag"] = raw
                    traces["sources"].append("本地知识库（rag_kb）")
                    logger.info("RAG 检索命中，长度: %d", len(raw))
            web_raw = _build_direct_web_answer(web_structured or {})
            if web_raw and "离线模式" not in web_raw:
                web_content = web_raw
                traces["retrieval_web"] = web_raw
                traces["retrieval_web_structured"] = web_structured
                traces["evidence"] = _merge_evidence_items(traces.get("evidence") or [], _build_web_evidence_cards(web_structured))
                traces["sources"].append("联网搜索")
                logger.info("联网搜索命中，长度: %d", len(web_raw))
        except Exception as e:
            logger.warning("并行检索失败，回退串行执行: %s", e)

    if use_rag and rag_structured is None:
        try:
            stage_started_at = time.perf_counter()
            rag_result = _run_rag_lookup(retrieval_query)
            traces["timings"]["rag"] = round(time.perf_counter() - stage_started_at, 4)
            rag_structured = _filter_rag_structured_for_query(user_message, rag_result.get("structured"))
            raw = rag_result.get("raw")
            if rag_structured and rag_structured.get("hit"):
                traces["retrieval_rag_structured"] = rag_structured
                traces["graph"] = build_context_graph_from_rag(rag_structured)
                traces["evidence"] = _build_evidence_cards(rag_structured, user_message)
                traces["calculation"] = _build_calculation_payload(rag_structured, user_message)
                traces["answer_blocks"] = _build_answer_blocks(rag_structured, user_message)
            if raw and "未找到" not in raw and "知识库中未找到" not in raw:
                if rag_structured and rag_structured.get("hit"):
                    rag_content = raw
                    traces["retrieval_rag"] = raw
                    traces["sources"].append("本地知识库（rag_kb）")
                    logger.info("RAG 检索命中，长度: %d", len(raw))
        except Exception as e:
            logger.warning("RAG 检索失败: %s", e)

    # ── Step 2: 联网搜索（RAG 未命中或强制） ────────────────────────
    if _is_direct_rag_answerable(rag_structured, force_web_search) and not _is_explanation_query(user_message):
        traces["answer"] = _build_direct_rag_answer(rag_structured or {})
        traces["answer_blocks"] = _merge_answer_blocks(traces["answer"], traces.get("answer_blocks") or [])
        if not traces.get("evidence"):
            traces["evidence"] = _build_evidence_cards(rag_structured or {}, user_message)
        return traces

    web_content: Optional[str] = traces.get("retrieval_web")
    if use_search and not web_content and (not rag_content or force_web_search):
        try:
            stage_started_at = time.perf_counter()
            web_structured = _run_web_search(effective_message)
            traces["timings"]["web"] = round(time.perf_counter() - stage_started_at, 4)
            raw = _build_direct_web_answer(web_structured or {})
            if raw and "离线模式" not in raw:
                web_content = raw
                traces["retrieval_web"] = raw
                traces["retrieval_web_structured"] = web_structured
                traces["evidence"] = _merge_evidence_items(traces.get("evidence") or [], _build_web_evidence_cards(web_structured))
                traces["sources"].append("联网搜索")
                logger.info("联网搜索命中，长度: %d", len(raw))
        except Exception as e:
            logger.warning("联网搜索失败: %s", e)

    if web_structured and _is_simple_web_summary_query(user_message) and (not rag_content or force_web_search):
        direct_web_answer = _build_direct_web_answer(web_structured)
        if direct_web_answer:
            traces["answer"] = direct_web_answer
            traces["answer_blocks"] = _merge_answer_blocks(traces["answer"], traces.get("answer_blocks") or [])
            traces["evidence"] = _merge_evidence_items(traces.get("evidence") or [], _build_web_evidence_cards(web_structured))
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
        stage_started_at = time.perf_counter()
        response = llm.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
        traces["timings"]["llm"] = round(time.perf_counter() - stage_started_at, 4)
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

    traces["evidence"] = _merge_evidence_items(traces.get("evidence") or [], _build_web_evidence_cards(web_structured))
    if not traces["evidence"]:
        traces["evidence"] = [
            _make_evidence_item(
                title="当前回答依据",
                text="当前回答主要基于问题解析、会话上下文与系统规则生成，暂未命中高置信度来源证据。",
                evidence_type="fallback",
                level="weak",
                source="system",
                source_id="fallback_qa_llm",
                priority=95,
                tag="fallback",
            )
        ]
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

    if _is_explanation_query(message):
        parts.append("回答要求：这是解释型问题，请优先说明原因、机制或过程，不要只给出因子值；因子和来源只作为支撑信息。")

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


def _build_evidence_cards(rag_structured: Dict[str, Any], user_message: str = "") -> List[Dict[str, Any]]:
    cards: List[Dict[str, Any]] = []
    factor_matches = rag_structured.get("factor_matches") or []
    evidence_cards = rag_structured.get("evidence_cards") or []
    triple_matches = rag_structured.get("triple_matches") or []
    entity_matches = rag_structured.get("entity_matches") or []
    normalized_query = rag_structured.get("normalized_query") or {}
    query_type = _safe_text(rag_structured.get("query_type")) or "general_qa"

    for factor in factor_matches[:3]:
        factor_value = factor.get("factor")
        factor_text = factor_value if factor_value is not None else factor.get("factor_raw")
        condition_parts = [
            _safe_text(factor.get("region")),
            _safe_text(factor.get("scene")),
            _safe_text((factor.get("conditions") or {}).get("factor_name")),
        ]
        cards.append(
            _make_evidence_item(
                title=_safe_text(factor.get("conditions", {}).get("factor_name")) or "因子记录",
                text=f"{_safe_text(factor.get('entity'))} / {_safe_text(factor.get('gas'))}: {factor_text} {_safe_text(factor.get('unit'))}".strip(),
                evidence_type="factor",
                level="strong",
                source=_safe_text(factor.get("source")),
                source_id=_safe_text(factor.get("source_id")) or _safe_text(factor.get("id")),
                condition=" / ".join([item for item in condition_parts if item]),
                link=_resolve_evidence_link(source=factor.get("source")),
                priority=1,
                tag=_safe_text(factor.get("scene")) or "factor",
            )
        )

    for card in evidence_cards[:4]:
        cards.append(
            _make_evidence_item(
                title=_safe_text(card.get("title")) or "证据卡片",
                text=_safe_text(card.get("text"))[:160],
                evidence_type="evidence_card",
                level="strong",
                source=_safe_text(card.get("source")),
                source_id=_safe_text(card.get("source_id")) or _safe_text(card.get("evidence_id")),
                condition=_format_condition_text(card.get("applicable_conditions")),
                link=_resolve_evidence_link(source=card.get("source"), reference=card.get("reference")),
                priority=2,
                tag="evidence",
            )
        )

    for triple in triple_matches[:3]:
        cards.append(
            _make_evidence_item(
                title=_safe_text(triple.get("predicate")) or "关系知识",
                text=f"{_safe_text(triple.get('subject'))} - {_safe_text(triple.get('predicate'))} -> {_safe_text(triple.get('object'))}",
                evidence_type="relation",
                level="strong" if _safe_text(triple.get("source")) else "medium",
                source=_safe_text(triple.get("source")),
                source_id=_safe_text(triple.get("id")),
                link=_resolve_evidence_link(source=triple.get("source")),
                priority=3,
                tag="relation",
            )
        )

    medium_cards: List[Dict[str, Any]] = []
    if normalized_query:
        query_items = [f"{key}={value}" for key, value in normalized_query.items() if value not in (None, "", [])]
        if query_items:
            medium_cards.append(
                _make_evidence_item(
                    title="问题归一化结果",
                    text=f"当前问题被识别为 {query_type}，关键约束：{'；'.join(query_items)}",
                    evidence_type="parameter_source",
                    level="medium",
                    source="system",
                    source_id="normalized_query",
                    priority=10,
                    tag="query",
                )
            )

    if entity_matches:
        top_entities = "、".join(_safe_text(item.get("canonical_name")) for item in entity_matches[:4] if _safe_text(item.get("canonical_name")))
        if top_entities:
            medium_cards.append(
                _make_evidence_item(
                    title="实体识别依据",
                    text=f"本地知识库优先匹配到的核心实体包括：{top_entities}",
                    evidence_type="parameter_source",
                    level="medium",
                    source="rag_kb_entity_index",
                    source_id="entity_matches",
                    priority=11,
                    tag="entity",
                )
            )

    if factor_matches:
        top = factor_matches[0]
        medium_cards.append(
            _make_evidence_item(
                title="规则匹配依据",
                text=(
                    f"该问题命中了因子查询路径，围绕 {_safe_text(top.get('entity'))} / {_safe_text(top.get('gas'))} "
                    f"优先检索结构化因子记录。"
                ),
                evidence_type="operator_rule",
                level="medium",
                source="system",
                source_id="factor_lookup_rule",
                priority=12,
                tag="rule",
            )
        )
    elif triple_matches:
        top = triple_matches[0]
        medium_cards.append(
            _make_evidence_item(
                title="关系检索依据",
                text=(
                    f"当前回答优先基于 {_safe_text(top.get('subject'))} - {_safe_text(top.get('predicate'))} - "
                    f"{_safe_text(top.get('object'))} 这一组结构化关系生成。"
                ),
                evidence_type="operator_rule",
                level="medium",
                source="system",
                source_id="relation_lookup_rule",
                priority=12,
                tag="rule",
            )
        )

    if _is_simple_web_summary_query(user_message) and not normalized_query:
        cards = []
        medium_cards = []

    merged_cards = _merge_evidence_items(cards, medium_cards)
    if merged_cards:
        return merged_cards[:6]

    return [
        _make_evidence_item(
            title="当前回答依据",
            text="当前回答主要基于问题归一化、本地规则与已有结构化知识生成，未命中高置信度来源证据。",
            evidence_type="fallback",
            level="weak",
            source="system",
            source_id="fallback_qa",
            priority=90,
            tag="fallback",
        )
    ]


def _build_calculation_payload(rag_structured: Dict[str, Any], user_message: str = "") -> Dict[str, Any]:
    if _is_explanation_query(user_message) or (_is_simple_web_summary_query(user_message) and not (rag_structured.get("normalized_query") or {})):
        return {"kind": None, "result": None, "operator": None, "error": None}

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


def _build_answer_blocks(rag_structured: Dict[str, Any], user_message: str = "") -> List[Dict[str, Any]]:
    blocks: List[Dict[str, Any]] = []
    normalized_query = rag_structured.get("normalized_query") or {}
    if normalized_query:
        items = [f"{key}: {value}" for key, value in normalized_query.items()]
        blocks.append({"type": "query", "title": "归一化查询", "content": "；".join(items)})

    factor_matches = rag_structured.get("factor_matches") or []
    if factor_matches and not _is_explanation_query(user_message) and not (_is_simple_web_summary_query(user_message) and not normalized_query):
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
