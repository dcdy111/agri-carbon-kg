"""
统一本体化中间层构建器

目标：
1. 知识问答与图上计算共用一份底层语义结构
2. 先生成 semantic_parse / knowledge，再生成前端展示字段
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from agents.tools.rag_tool import _load_rag_kb


def _text(value: Any) -> str:
    return str(value or "").strip()


def _unique_dicts(items: List[Dict[str, Any]], key_fields: List[str]) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    seen = set()
    for item in items:
        key = tuple(_text(item.get(field)) for field in key_fields)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def normalize_operator_parameters(parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """统一算子参数键名，避免不同链路输出多套别名。"""
    alias_map = {
        "crop": "crop_type",
        "crop_name": "crop_type",
        "fertilizer": "fertilizer_type",
        "fertilizer_name": "fertilizer_type",
        "livestock": "livestock_type",
        "province": "region",
        "city": "region",
    }
    normalized: Dict[str, Any] = {}
    for key, value in dict(parameters or {}).items():
        canonical_key = alias_map.get(key, key)
        if canonical_key not in normalized or normalized[canonical_key] in (None, "", []):
            normalized[canonical_key] = value
    return normalized


def merge_operator_parameters(*parameter_sets: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """按顺序合并参数，后出现的非空值覆盖前面的空值或缺失值。"""
    merged: Dict[str, Any] = {}
    for params in parameter_sets:
        for key, value in normalize_operator_parameters(params).items():
            if key not in merged or merged[key] in (None, "", []):
                merged[key] = value
            elif value not in (None, "", []):
                merged[key] = value
    return merged


def extract_rule_operator_parameters(message: str, existing_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """规则回退提取图上计算常用参数，并统一映射到标准键名。"""
    params: Dict[str, Any] = {}

    crops = ["水稻", "小麦", "玉米", "大豆", "棉花", "油菜", "花生", "薯类"]
    for crop in crops:
        if crop in message:
            params["crop_type"] = crop
            break

    livestock = ["牛", "羊", "猪", "鸡", "鸭"]
    for animal in livestock:
        if animal in message:
            params["livestock_type"] = animal
            break

    soils = ["红壤", "黄壤", "黑土", "水稻土", "紫色土"]
    for soil in soils:
        if soil in message:
            params["soil_type"] = soil
            break

    fertilizers = ["氮肥", "尿素", "磷肥", "钾肥", "复合肥"]
    for fert in fertilizers:
        if fert in message:
            params["fertilizer_type"] = fert
            break

    yield_match = re.search(r"(\d+(?:\.\d+)?)\s*(kg|吨|公斤|千克)", message)
    if yield_match:
        value = float(yield_match.group(1))
        unit = yield_match.group(2)
        if unit in ["吨", "公斤", "千克"]:
            value *= 1000
        params["yield_amount"] = value

    area_match = re.search(r"(\d+(?:\.\d+)?)\s*(公顷|亩|平方米|ha)", message)
    if area_match:
        value = float(area_match.group(1))
        unit = area_match.group(2)
        if unit == "亩":
            value *= 0.0667
        elif unit == "平方米":
            value *= 0.0001
        params["area"] = value

    total_area_match = re.search(r"(\d+(?:\.\d+)?)\s*(千公顷)", message)
    if total_area_match:
        params["total_area"] = float(total_area_match.group(1))

    count_match = re.search(r"(\d+(?:\.\d+)?)\s*(头|只|羽)", message)
    if count_match:
        params["count"] = int(float(count_match.group(1)))

    year_match = re.search(r"(20\d{2})\s*年?", message)
    if year_match:
        params["year"] = int(year_match.group(1))

    steps_match = re.search(r"未来\s*(\d+)\s*年", message)
    if steps_match:
        params["steps"] = int(steps_match.group(1))

    country_keywords = {
        "中国": "China",
        "美国": "United States of America",
        "印度": "India",
        "巴西": "Brazil",
        "日本": "Japan",
        "德国": "Germany",
    }
    for zh, en in country_keywords.items():
        if zh in message:
            params["country"] = en
            break

    return merge_operator_parameters(existing_params, params)


def empty_ontology_payload() -> Dict[str, Any]:
    return {
        "semantic_parse": {
            "focus_entities": [],
            "candidate_entities": [],
            "relationships": [],
            "operator_parameters": {},
            "constraints": {},
            "extraction_notes": {
                "summary": "",
                "missing_fields": [],
                "assumptions": [],
            },
        },
        "knowledge": {
            "entity_facts": [],
            "relation_facts": [],
            "factor_facts": [],
            "evidence_items": [],
        },
        "graph": None,
        "calculation": {"kind": None, "result": None, "operator": None, "error": None},
    }


def build_ontology_payload(
    *,
    user_message: str,
    extraction_graph: Optional[Dict[str, Any]] = None,
    operator_parameters: Optional[Dict[str, Any]] = None,
    rag_structured: Optional[Dict[str, Any]] = None,
    evidence_items: Optional[List[Dict[str, Any]]] = None,
    calculation: Optional[Dict[str, Any]] = None,
    graph: Optional[Dict[str, Any]] = None,
    extraction_notes: str = "",
) -> Dict[str, Any]:
    payload = empty_ontology_payload()

    semantic_parse = build_semantic_parse(
        user_message=user_message,
        extraction_graph=extraction_graph,
        operator_parameters=operator_parameters,
        rag_structured=rag_structured,
        extraction_notes=extraction_notes,
    )
    knowledge = build_knowledge_layer(
        extraction_graph=extraction_graph,
        rag_structured=rag_structured,
        evidence_items=evidence_items,
    )

    payload["semantic_parse"] = semantic_parse
    payload["knowledge"] = knowledge
    payload["graph"] = graph or build_graph_projection(
        semantic_parse=semantic_parse,
        extraction_graph=extraction_graph,
        rag_structured=rag_structured,
    )
    payload["calculation"] = calculation or payload["calculation"]
    return payload


def build_semantic_parse(
    *,
    user_message: str,
    extraction_graph: Optional[Dict[str, Any]] = None,
    operator_parameters: Optional[Dict[str, Any]] = None,
    rag_structured: Optional[Dict[str, Any]] = None,
    extraction_notes: str = "",
) -> Dict[str, Any]:
    focus_entities: List[Dict[str, Any]] = []
    candidate_entities: List[Dict[str, Any]] = []
    relationships: List[Dict[str, Any]] = []
    parameters = normalize_operator_parameters(operator_parameters)

    extraction_entities = (extraction_graph or {}).get("entities") or []
    extraction_relationships = (extraction_graph or {}).get("relationships") or []

    if extraction_entities:
        for idx, entity in enumerate(extraction_entities):
            item = {
                "name": _text(entity.get("name")),
                "type": _text(entity.get("type")) or "概念",
                "labels": entity.get("labels") or [],
                "attributes": entity.get("attributes") or {},
            }
            if idx < 3:
                focus_entities.append(item)
            else:
                candidate_entities.append(item)

    if extraction_relationships:
        for rel in extraction_relationships:
            relationships.append(
                {
                    "from": _text(rel.get("from")),
                    "to": _text(rel.get("to")),
                    "relation": _text(rel.get("relation")),
                    "context": rel.get("context") if isinstance(rel.get("context"), dict) else {},
                }
            )

    if rag_structured:
        normalized_query = rag_structured.get("normalized_query") or {}
        entity_matches = rag_structured.get("entity_matches") or []
        triple_matches = rag_structured.get("triple_matches") or []
        factor_matches = rag_structured.get("factor_matches") or []

        if not focus_entities:
            preferred_names = [
                _text(normalized_query.get("entity")),
                _text(normalized_query.get("region")),
                _text(normalized_query.get("gas")),
            ]
            for preferred_name in preferred_names:
                if not preferred_name:
                    continue
                matched = next(
                    (item for item in entity_matches if _text(item.get("canonical_name")) == preferred_name),
                    None,
                )
                if matched:
                    focus_entities.append(
                        {
                            "name": _text(matched.get("canonical_name")),
                            "type": _text(matched.get("entity_type")) or "概念",
                            "labels": matched.get("labels") or [],
                            "attributes": {},
                        }
                    )
            for entity in entity_matches[:3]:
                if any(_text(entity.get("canonical_name")) == item["name"] for item in focus_entities):
                    continue
                focus_entities.append(
                    {
                        "name": _text(entity.get("canonical_name")),
                        "type": _text(entity.get("entity_type")) or "概念",
                        "labels": entity.get("labels") or [],
                        "attributes": {},
                    }
                )
        for entity in entity_matches[3:8]:
            candidate_entities.append(
                {
                    "name": _text(entity.get("canonical_name")),
                    "type": _text(entity.get("entity_type")) or "概念",
                    "labels": entity.get("labels") or [],
                    "attributes": {},
                }
            )

        if not relationships:
            for triple in triple_matches[:8]:
                relationships.append(
                    {
                        "from": _text(triple.get("subject")),
                        "to": _text(triple.get("object")),
                        "relation": _text(triple.get("predicate")) or "关联",
                        "context": {
                            "来源": _text(triple.get("source")),
                            "关系标签": _text(triple.get("predicate")),
                        },
                    }
                )
            for factor in factor_matches[:4]:
                source_entity = _text(factor.get("entity"))
                target_entity = _text(factor.get("gas")) or _text(factor.get("scene"))
                relationships.append(
                    {
                        "from": source_entity,
                        "to": target_entity,
                        "relation": _text(factor.get("conditions", {}).get("factor_name")) or "因子关联",
                        "context": {
                            "地区": _text(factor.get("region")),
                            "单位": _text(factor.get("unit")),
                            "数值": factor.get("factor"),
                            "关系标签": "参数命中",
                            "来源": _text(factor.get("source")),
                        },
                    }
                )

        for key, value in normalized_query.items():
            if value is not None and key not in parameters:
                parameters[key] = value

        if factor_matches and "factor_value" not in parameters:
            top = factor_matches[0]
            if top.get("factor") is not None:
                parameters["factor_value"] = top.get("factor")
                parameters["factor_unit"] = top.get("unit")

    focus_entities = _unique_dicts(focus_entities, ["name", "type"])
    candidate_entities = _unique_dicts(candidate_entities, ["name", "type"])
    relationships = _unique_dicts(relationships, ["from", "to", "relation"])

    summary = extraction_notes or _build_semantic_summary(user_message, focus_entities, relationships, parameters)

    constraints = {
        "region": parameters.get("region"),
        "time": parameters.get("time") or parameters.get("year"),
        "gas": parameters.get("gas"),
    }
    constraints = {key: value for key, value in constraints.items() if value not in (None, "", [])}

    return {
        "focus_entities": focus_entities,
        "candidate_entities": candidate_entities,
        "relationships": relationships,
        "operator_parameters": parameters,
        "constraints": constraints,
        "extraction_notes": {
            "summary": summary,
            "missing_fields": [],
            "assumptions": [],
        },
    }


def build_knowledge_layer(
    *,
    extraction_graph: Optional[Dict[str, Any]] = None,
    rag_structured: Optional[Dict[str, Any]] = None,
    evidence_items: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    entity_facts: List[Dict[str, Any]] = []
    relation_facts: List[Dict[str, Any]] = []
    factor_facts: List[Dict[str, Any]] = []

    if extraction_graph:
        for entity in (extraction_graph.get("entities") or []):
            entity_facts.append(
                {
                    "name": _text(entity.get("name")),
                    "type": _text(entity.get("type")) or "概念",
                    "labels": entity.get("labels") or [],
                    "source": "extraction",
                }
            )
        for rel in (extraction_graph.get("relationships") or []):
            relation_facts.append(
                {
                    "from": _text(rel.get("from")),
                    "to": _text(rel.get("to")),
                    "relation": _text(rel.get("relation")),
                    "context": rel.get("context") if isinstance(rel.get("context"), dict) else {},
                    "source": "extraction",
                }
            )

    if rag_structured:
        for entity in (rag_structured.get("entity_matches") or [])[:8]:
            entity_facts.append(
                {
                    "name": _text(entity.get("canonical_name")),
                    "type": _text(entity.get("entity_type")) or "概念",
                    "labels": entity.get("labels") or [],
                    "aliases": entity.get("aliases") or [],
                    "source": ",".join(entity.get("sources") or []),
                }
            )
        for triple in (rag_structured.get("triple_matches") or [])[:12]:
            relation_facts.append(
                {
                    "from": _text(triple.get("subject")),
                    "to": _text(triple.get("object")),
                    "relation": _text(triple.get("predicate")),
                    "context": {"source": _text(triple.get("source"))},
                    "source": _text(triple.get("source")),
                }
            )
        for factor in (rag_structured.get("factor_matches") or [])[:8]:
            factor_facts.append(
                {
                    "entity": _text(factor.get("entity")),
                    "entity_type": _text(factor.get("entity_type")),
                    "gas": _text(factor.get("gas")),
                    "scene": _text(factor.get("scene")),
                    "region": _text(factor.get("region")),
                    "factor": factor.get("factor"),
                    "unit": _text(factor.get("unit")),
                    "conditions": factor.get("conditions") or {},
                    "source": _text(factor.get("source")),
                }
            )

    evidence = evidence_items or []
    return {
        "entity_facts": _unique_dicts(entity_facts, ["name", "type"]),
        "relation_facts": _unique_dicts(relation_facts, ["from", "to", "relation"]),
        "factor_facts": _unique_dicts(factor_facts, ["entity", "gas", "scene", "region"]),
        "evidence_items": evidence,
    }


def build_display_payload(
    *,
    ontology_payload: Dict[str, Any],
    response_text: str,
    reasoning_chain: Dict[str, Any],
    evidence: Optional[List[Dict[str, Any]]] = None,
    answer_blocks: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    return {
        "response": response_text,
        "graph": ontology_payload.get("graph"),
        "calculation": ontology_payload.get("calculation"),
        "reasoning_chain": reasoning_chain,
        "evidence": evidence if evidence is not None else ontology_payload.get("knowledge", {}).get("evidence_items", []),
        "answer_blocks": answer_blocks or [{"type": "summary", "title": "回答文本", "content": response_text}],
        "ontology_payload": ontology_payload,
    }


def build_graph_projection(
    *,
    semantic_parse: Dict[str, Any],
    extraction_graph: Optional[Dict[str, Any]] = None,
    rag_structured: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    if rag_structured:
        graph = build_context_graph_from_rag(rag_structured)
        if graph:
            return graph
    return _build_default_graph(semantic_parse, extraction_graph)


def build_context_graph_from_rag(rag_structured: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    entities = rag_structured.get("entity_matches") or []
    factors = rag_structured.get("factor_matches") or []
    triples = rag_structured.get("triple_matches") or []
    normalized_query = rag_structured.get("normalized_query") or {}
    focus_entity = _text(normalized_query.get("entity")) or _text(normalized_query.get("gas"))
    focus_path = [
        item
        for item in [
            normalized_query.get("entity"),
            normalized_query.get("gas"),
            normalized_query.get("region"),
            normalized_query.get("rice_type"),
        ]
        if _text(item)
    ]

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    seen_nodes = set()
    seen_edges = set()

    def add_node(
        name: Any,
        entity_type: Any,
        *,
        labels: Optional[List[str]] = None,
        category: int = 0,
        symbol_size: int = 36,
    ) -> None:
        node_name = _text(name)
        node_type = _text(entity_type) or "概念"
        key = (node_name, node_type)
        if not node_name:
            return
        if key in seen_nodes:
            for node in nodes:
                if node.get("label") == node_name and node.get("type") == node_type:
                    node["category"] = max(int(node.get("category", 0)), category)
                    node["symbolSize"] = max(int(node.get("symbolSize", 0)), symbol_size)
                    if labels:
                        node["labels"] = list(dict.fromkeys((node.get("labels") or []) + labels))
                    return
            return
        seen_nodes.add(key)
        nodes.append(
            {
                "id": f"n{len(nodes)}",
                "label": node_name,
                "name": node_name,
                "type": node_type,
                "entity_type": node_type,
                "labels": labels or [],
                "category": category,
                "symbolSize": symbol_size,
                "is_focus": node_name == focus_entity,
            }
        )

    def add_edge(source: Any, target: Any, relation: Any, *, context: Optional[Dict[str, Any]] = None) -> None:
        source_name = _text(source)
        target_name = _text(target)
        relation_name = _text(relation) or "关联"
        key = (source_name, target_name, relation_name)
        if not source_name or not target_name or key in seen_edges:
            return
        seen_edges.add(key)
        source_node = next((node for node in nodes if node.get("label") == source_name), None)
        target_node = next((node for node in nodes if node.get("label") == target_name), None)
        if not source_node or not target_node:
            return
        edges.append(
            {
                "id": f"e{len(edges)}",
                "source": source_node["id"],
                "target": target_node["id"],
                "source_label": source_name,
                "target_label": target_name,
                "relation": relation_name,
                "context": context or {},
                "label": {"show": True, "formatter": relation_name},
            }
        )

    for entity in entities[:8]:
        add_node(
            entity.get("canonical_name"),
            entity.get("entity_type"),
            labels=entity.get("labels") or [],
            category=0,
            symbol_size=40,
        )

    for factor in factors[:6]:
        entity_name = _text(factor.get("entity"))
        gas_name = _text(factor.get("gas"))
        factor_label = _text(factor.get("conditions", {}).get("factor_name")) or "因子"
        add_node(entity_name, factor.get("entity_type") or "概念", category=0, symbol_size=42)
        if gas_name:
            add_node(gas_name, "温室气体", category=1, symbol_size=30)
            add_edge(
                entity_name,
                gas_name,
                factor_label,
                context={
                    "region": _text(factor.get("region")),
                    "unit": _text(factor.get("unit")),
                    "factor": factor.get("factor"),
                    "source": _text(factor.get("source")),
                },
            )

    for triple in triples[:8]:
        subject = _text(triple.get("subject"))
        obj = _text(triple.get("object"))
        predicate = _text(triple.get("predicate")) or "关联"
        add_node(subject, triple.get("subject_type") or "概念", category=0, symbol_size=38)
        add_node(obj, triple.get("object_type") or "概念", category=2, symbol_size=30)
        add_edge(subject, obj, predicate, context={"source": _text(triple.get("source"))})

    if focus_entity:
        try:
            kb = _load_rag_kb()
            hop1 = (kb.get("triple_by_subject", {}).get(focus_entity, []) + kb.get("triple_by_object", {}).get(focus_entity, []))[:10]
            for triple in hop1:
                subject = _text(triple.get("subject"))
                obj = _text(triple.get("object"))
                predicate = _text(triple.get("predicate")) or "关联"
                add_node(
                    subject,
                    triple.get("subject_type") or "概念",
                    category=0 if subject == focus_entity else 2,
                    symbol_size=42 if subject == focus_entity else 30,
                )
                add_node(obj, triple.get("object_type") or "概念", category=2, symbol_size=30)
                add_edge(subject, obj, predicate, context={"source": _text(triple.get("source"))})

            if focus_entity == _text(normalized_query.get("entity")):
                for factor in kb.get("factor_index", []):
                    if _text(factor.get("entity")) != focus_entity:
                        continue
                    gas_name = _text(factor.get("gas"))
                    region_name = _text(factor.get("region")) or _text(normalized_query.get("region"))
                    factor_name = _text(factor.get("conditions", {}).get("factor_name")) or _text(factor.get("scene")) or "因子"
                    if gas_name:
                        add_node(gas_name, "温室气体", category=1, symbol_size=32)
                        add_edge(focus_entity, gas_name, factor_name, context={"source": _text(factor.get("source"))})
                    if region_name:
                        add_node(region_name, "地区", category=3, symbol_size=28)
                        add_edge(region_name, focus_entity, "适用地区", context={"source": _text(factor.get("source"))})
                    if len(edges) >= 12:
                        break
        except Exception:
            pass

    if not nodes:
        return None
    return {
        "mode": "context_graph",
        "knowledge_graph": {
            "nodes": nodes,
            "edges": edges,
            "links": edges,
        },
        "focus_entity": focus_entity or None,
        "focus_path": focus_path,
        "summary": "围绕当前问答焦点实体扩展的一跳/两跳局部知识图谱",
    }


def _build_default_graph(semantic_parse: Dict[str, Any], extraction_graph: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if extraction_graph and extraction_graph.get("knowledge_graph"):
        kg = extraction_graph.get("knowledge_graph") or {}
        nodes = kg.get("nodes") or []
        edges = kg.get("edges") or []
        if nodes or edges:
            focus = semantic_parse.get("focus_entities") or []
            return {
                "mode": "semantic_graph",
                "focus_entity": focus[0]["name"] if focus else None,
                "focus_path": [item["name"] for item in focus[:4]],
                "knowledge_graph": {"nodes": nodes, "edges": edges},
                "summary": "根据抽取结果生成的语义图谱",
            }

    relationships = semantic_parse.get("relationships") or []
    focus_entities = semantic_parse.get("focus_entities") or []
    candidate_entities = semantic_parse.get("candidate_entities") or []
    all_entities = focus_entities + candidate_entities
    if not all_entities:
        return None

    nodes = []
    name_to_id: Dict[str, str] = {}
    for idx, entity in enumerate(all_entities):
        node_id = f"n{idx}"
        name_to_id[entity["name"]] = node_id
        nodes.append(
            {
                "id": node_id,
                "label": entity["name"],
                "type": entity["type"],
                "labels": entity.get("labels") or [],
            }
        )

    edges = []
    for idx, rel in enumerate(relationships):
        source = name_to_id.get(rel.get("from"))
        target = name_to_id.get(rel.get("to"))
        if not source or not target:
            continue
        edges.append(
            {
                "id": f"e{idx}",
                "source": source,
                "target": target,
                "relation": rel.get("relation"),
                "context": rel.get("context") or {},
            }
        )

    return {
        "mode": "semantic_graph",
        "focus_entity": focus_entities[0]["name"] if focus_entities else None,
        "focus_path": [item["name"] for item in focus_entities[:4]],
        "knowledge_graph": {"nodes": nodes, "edges": edges},
        "summary": "基于统一中间层投影出的知识图谱",
    }


def _build_semantic_summary(
    user_message: str,
    focus_entities: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    parameters: Dict[str, Any],
) -> str:
    focus_names = [item["name"] for item in focus_entities[:3] if item.get("name")]
    rel_names = [item["relation"] for item in relationships[:3] if item.get("relation")]
    param_names = [key for key, value in parameters.items() if value not in (None, "", [])][:5]

    parts = [f"围绕用户问题“{user_message}”完成结构化解析"]
    if focus_names:
        parts.append(f"识别焦点实体：{'、'.join(focus_names)}")
    if rel_names:
        parts.append(f"识别关系：{'、'.join(rel_names)}")
    if param_names:
        parts.append(f"抽取参数：{'、'.join(param_names)}")
    return "；".join(parts)
