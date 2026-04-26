"""
碳源碳汇领域：实体关系 + 语境信息抽取（本地模式 JSON）
用于子 Agent 2a（抽取），输出可供图上计算与图谱可视化的结构化数据。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List

from langchain.schema import HumanMessage, SystemMessage

from llm.qwen_adapter import parse_qwen_response

logger = logging.getLogger(__name__)


EXTRACTION_SYSTEM_PROMPT = """你是农业碳源、碳汇与碳效领域的结构化信息抽取专家。

任务：从用户自然语言中抽取
1) 实体列表（作物、土壤、投入品、地区、牲畜、设施等）
2) 带完整语境的关系边（本地模式，不是简单三元组）
3) 便于后续算子调用的参数字典 operator_parameters（键名尽量使用英文小写+下划线）

关系 context 字段必须包含这些键（缺失用 null 或 \"未知\"）：
- 时间
- 地区
- 用量（数值或 null）
- 单位
- 作物类型
- 关系标签（碳源 / 碳汇 / 中性 / 待定）

同时给出 knowledge_graph：nodes 与 edges，供前端可视化。
nodes: {{ id, label, type, labels }}
edges: {{ source, target, relation, context }}

只输出合法 JSON，不要 Markdown 围栏，不要解释文字。"""


def _strip_json_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```json"):
        t = t[7:]
    if t.startswith("```"):
        t = t[3:]
    if t.endswith("```"):
        t = t[:-3]
    return t.strip()


def _empty_graph_payload() -> Dict[str, Any]:
    return {
        "entities": [],
        "relationships": [],
        "knowledge_graph": {"nodes": [], "edges": []},
        "operator_parameters": {},
        "extraction_notes": "",
    }


class CarbonGraphExtractor:
    """子 Agent 2a：实体关系 + 参数抽取（单次 LLM 结构化输出）"""

    def extract(self, llm, user_message: str, intent_hint: Dict[str, Any] | None = None) -> Dict[str, Any]:
        hint = json.dumps(intent_hint or {}, ensure_ascii=False)
        user_block = f"""用户输入：
{user_message}

意图分类参考（可能不完整，仅供参考）：
{hint}

请输出 JSON，Schema：
{{
  "entities": [{{ "name": "", "type": "", "labels": [], "attributes": {{}} }}],
  "relationships": [
    {{
      "from": "",
      "to": "",
      "relation": "",
      "context": {{
        "时间": "",
        "地区": "",
        "用量": null,
        "单位": "",
        "作物类型": "",
        "关系标签": ""
      }}
    }}
  ],
  "knowledge_graph": {{ "nodes": [], "edges": [] }},
  "operator_parameters": {{}},
  "extraction_notes": ""
}}"""
        try:
            resp = llm.invoke(
                [
                    SystemMessage(content=EXTRACTION_SYSTEM_PROMPT),
                    HumanMessage(content=user_block),
                ]
            )
            parsed = parse_qwen_response(resp)
            raw = parsed.get("content") or str(resp)
            data = json.loads(_strip_json_fence(raw))
            return self._normalize(data)
        except Exception as e:
            logger.warning("实体关系抽取失败，使用空结构: %s", e)
            return _empty_graph_payload()

    def _normalize(self, data: Dict[str, Any]) -> Dict[str, Any]:
        base = _empty_graph_payload()
        if not isinstance(data, dict):
            return base
        base["entities"] = data.get("entities") if isinstance(data.get("entities"), list) else []
        base["relationships"] = (
            data.get("relationships") if isinstance(data.get("relationships"), list) else []
        )
        kg = data.get("knowledge_graph")
        if isinstance(kg, dict):
            base["knowledge_graph"]["nodes"] = kg.get("nodes") if isinstance(kg.get("nodes"), list) else []
            base["knowledge_graph"]["edges"] = kg.get("edges") if isinstance(kg.get("edges"), list) else []
        op = data.get("operator_parameters")
        base["operator_parameters"] = op if isinstance(op, dict) else {}
        base["extraction_notes"] = str(data.get("extraction_notes") or "")
        return base


def build_graph_from_entities_relationships(
    entities: List[Dict[str, Any]], relationships: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """若模型未返回 knowledge_graph，则用实体与关系补全简单图结构。"""
    nodes = []
    seen = set()
    for i, e in enumerate(entities or []):
        if not isinstance(e, dict):
            continue
        name = e.get("name") or f"entity_{i}"
        nid = f"n{i}"
        nodes.append(
            {
                "id": nid,
                "label": name,
                "type": e.get("type") or "unknown",
                "labels": e.get("labels") or [],
            }
        )
        seen.add(name)
    name_to_id = {n["label"]: n["id"] for n in nodes}
    edges = []
    for j, r in enumerate(relationships or []):
        if not isinstance(r, dict):
            continue
        a, b = r.get("from"), r.get("to")
        if a not in name_to_id or b not in name_to_id:
            continue
        edges.append(
            {
                "id": f"e{j}",
                "source": name_to_id[a],
                "target": name_to_id[b],
                "relation": r.get("relation") or "",
                "context": r.get("context") if isinstance(r.get("context"), dict) else {},
            }
        )
    return {"nodes": nodes, "edges": edges}
