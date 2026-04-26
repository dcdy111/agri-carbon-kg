"""
RAG Tool - 基于 rag_kb 结构化索引的本地知识检索工具

说明：
- 兼容现有 RagTool.run() -> str 的调用方式
- 内部改为加载 backend/data/knowledge_base/rag_kb_* 索引
- 保留 validate_param_against_ontology / get_ontology 等公共接口
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)
_RAG_QUERY_CACHE: Dict[str, Dict[str, Any]] = {}


KB_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "data",
    "knowledge_base",
)

RAG_KB_FILES = {
    "entity_index": os.path.join(KB_DIR, "rag_kb_entity_index.json"),
    "factor_index": os.path.join(KB_DIR, "rag_kb_factor_index.json"),
    "evidence_cards": os.path.join(KB_DIR, "rag_kb_evidence_cards.json"),
    "triple_index": os.path.join(KB_DIR, "rag_kb_triple_index.json"),
    "manifest": os.path.join(KB_DIR, "rag_kb_manifest.json"),
}

LEGACY_ONTOLOGY_PATH = os.path.join(KB_DIR, "ontology.json")

CORE_QUERY_HINTS = {
    "definition": ["什么是", "定义", "含义", "解释", "概念", "是什么"],
    "factor_lookup": ["因子", "系数", "多少", "排放因子", "碳汇系数", "参数"],
    "relation_lookup": ["属于", "关系", "类型", "是什么措施", "碳角色", "作用", "用途"],
    "validation": ["是否合法", "是否支持", "能不能用", "合理吗", "可不可以"],
    "source_explain": ["来源", "从哪来", "依据", "为什么", "参考", "证据"],
}

GAS_ALIAS_MAP = {
    "甲烷": "CH4",
    "ch4": "CH4",
    "methane": "CH4",
    "氧化亚氮": "N2O",
    "n2o": "N2O",
    "nitrous oxide": "N2O",
    "二氧化碳": "CO2",
    "co2": "CO2",
    "carbon dioxide": "CO2",
}

GENERIC_QA_PATTERNS = {
    "什么是碳汇": "碳汇是指自然界中吸收并储存二氧化碳的过程和机制。在农业场景中，农作物生物量积累、土壤有机碳增加、秸秆还田和生物炭等都可形成碳汇。",
    "农业碳排放来源": "农业碳排放主要包括水稻种植甲烷排放、农田氧化亚氮排放、畜禽肠道发酵甲烷排放，以及农机和投入品相关排放。",
    "如何提高农业碳汇": "提高农业碳汇的常见措施包括秸秆还田、免耕、有机肥施用和生物炭等。这些措施通常通过增加土壤有机碳或提高固碳能力发挥作用。",
}

CROP_SINK_FACTORS = {
    "水稻": {"factor": 0.45, "unit": "tCO2/吨", "source": "项目本体规则"},
    "小麦": {"factor": 0.40, "unit": "tCO2/吨", "source": "项目本体规则"},
    "玉米": {"factor": 0.47, "unit": "tCO2/吨", "source": "项目本体规则"},
    "大豆": {"factor": 0.35, "unit": "tCO2/吨", "source": "项目本体规则"},
    "油菜": {"factor": 0.38, "unit": "tCO2/吨", "source": "项目本体规则"},
}

RICE_CH4_REGION_FACTORS = {
    "西南": {"单季稻": {"factor": 156.2, "unit": "kg CH4/hm²", "source": "项目本体规则"}},
    "四川": {"单季稻": {"factor": 156.2, "unit": "kg CH4/hm²", "source": "项目本体规则"}},
    "重庆": {"单季稻": {"factor": 156.2, "unit": "kg CH4/hm²", "source": "项目本体规则"}},
    "中西南": {"单季稻": {"factor": 236.7, "unit": "kg CH4/hm²", "source": "项目本体规则"}},
}

FARMLAND_N2O_REGION_FACTORS = {
    "四川": {"factor": 0.0109, "unit": "kg N2O-N/kg N输入", "source": "项目本体规则"},
    "重庆": {"factor": 0.0109, "unit": "kg N2O-N/kg N输入", "source": "项目本体规则"},
    "贵州": {"factor": 0.0106, "unit": "kg N2O-N/kg N输入", "source": "项目本体规则"},
    "云南": {"factor": 0.0106, "unit": "kg N2O-N/kg N输入", "source": "项目本体规则"},
    "西南": {"factor": 0.0109, "unit": "kg N2O-N/kg N输入", "source": "项目本体规则"},
}

COMMON_ENTITY_SUGGESTIONS = {
    "作物": ["水稻", "小麦", "玉米", "大豆", "油菜"],
    "肥料": ["氮肥", "尿素", "复合肥", "有机肥", "磷肥"],
    "地区": ["四川", "重庆", "贵州", "云南", "西南"],
    "温室气体": ["CH4", "N2O", "CO2"],
    "畜禽": ["奶牛", "肉牛", "猪", "绵羊", "山羊"],
    "措施": ["秸秆还田", "免耕", "生物炭", "有机肥施用"],
}

REGION_ALIAS_MAP = {
    "西南地区": "西南",
    "西南区域": "西南",
    "西南": "西南",
    "四川省": "四川",
    "四川": "四川",
    "重庆市": "重庆",
    "重庆": "重庆",
    "贵州省": "贵州",
    "贵州": "贵州",
    "云南省": "云南",
    "云南": "云南",
}

GENERIC_CONCEPT_ENTITIES = {"碳汇", "碳源", "温室气体", "甲烷", "氧化亚氮", "二氧化碳"}

ENTITY_PARAM_TYPES = {
    "crop_type": "作物",
    "crop": "作物",
    "作物类型": "作物",
    "fertilizer_type": "肥料",
    "fertilizer": "肥料",
    "肥料类型": "肥料",
    "region": "地区",
    "area": "地区",
    "地区": "地区",
    "gas": "温室气体",
    "气体": "温室气体",
    "livestock_type": "畜禽",
    "animal_type": "畜禽",
    "措施": "措施",
}


def _read_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        logger.warning("知识库文件不存在: %s", path)
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_rag_kb() -> Dict[str, Any]:
    data = {
        "entity_index": _read_json(RAG_KB_FILES["entity_index"], []),
        "factor_index": _read_json(RAG_KB_FILES["factor_index"], []),
        "evidence_cards": _read_json(RAG_KB_FILES["evidence_cards"], []),
        "triple_index": _read_json(RAG_KB_FILES["triple_index"], []),
        "manifest": _read_json(RAG_KB_FILES["manifest"], {}),
    }

    alias_to_entity: Dict[str, List[Dict[str, Any]]] = {}
    entity_by_name: Dict[str, Dict[str, Any]] = {}
    entities_by_type: Dict[str, List[str]] = {}
    for record in data["entity_index"]:
        name = (record.get("canonical_name") or "").strip()
        if not name:
            continue
        entity_by_name[name] = record
        entities_by_type.setdefault(record.get("entity_type") or "概念", []).append(name)
        alias_to_entity.setdefault(name.lower(), []).append(record)
        for alias in record.get("aliases") or []:
            if alias:
                alias_to_entity.setdefault(str(alias).lower(), []).append(record)

    evidence_by_source_id: Dict[str, List[Dict[str, Any]]] = {}
    for card in data["evidence_cards"]:
        source_id = str(card.get("source_id") or "").strip()
        if source_id:
            evidence_by_source_id.setdefault(source_id, []).append(card)

    triple_by_subject: Dict[str, List[Dict[str, Any]]] = {}
    triple_by_object: Dict[str, List[Dict[str, Any]]] = {}
    for triple in data["triple_index"]:
        subject = (triple.get("subject") or "").strip()
        obj = (triple.get("object") or "").strip()
        if subject:
            triple_by_subject.setdefault(subject, []).append(triple)
        if obj:
            triple_by_object.setdefault(obj, []).append(triple)

    data["alias_to_entity"] = alias_to_entity
    data["entity_by_name"] = entity_by_name
    data["entities_by_type"] = entities_by_type
    data["evidence_by_source_id"] = evidence_by_source_id
    data["triple_by_subject"] = triple_by_subject
    data["triple_by_object"] = triple_by_object
    return data


def _normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def _rag_cache_ttl_seconds() -> int:
    raw = os.getenv("RAG_QUERY_CACHE_TTL_SECONDS", "1800")
    try:
        return max(60, int(raw))
    except ValueError:
        return 1800


def _rag_cache_get(query: str) -> Optional[Dict[str, Any]]:
    key = _normalize_text(query).lower()
    item = _RAG_QUERY_CACHE.get(key)
    if not item:
        return None
    if time.time() - item["cached_at"] > _rag_cache_ttl_seconds():
        _RAG_QUERY_CACHE.pop(key, None)
        return None
    result = dict(item["result"])
    result["cache_hit"] = True
    return result


def _rag_cache_set(query: str, result: Dict[str, Any]) -> Dict[str, Any]:
    key = _normalize_text(query).lower()
    cached = dict(result)
    cached["cache_hit"] = False
    _RAG_QUERY_CACHE[key] = {
        "cached_at": time.time(),
        "result": cached,
    }
    return cached


def _find_query_type(query: str) -> str:
    for query_type, hints in CORE_QUERY_HINTS.items():
        if any(hint in query for hint in hints):
            return query_type
    if any(key in query for key in ["CH4", "N2O", "CO2", "甲烷", "氧化亚氮", "二氧化碳"]):
        return "factor_lookup"
    return "general_qa"


def _match_entities(query: str, kb: Dict[str, Any]) -> List[Dict[str, Any]]:
    query_lower = query.lower()
    matches: List[Tuple[int, Dict[str, Any]]] = []
    seen = set()
    query_has_gas = any(alias in query_lower for alias in GAS_ALIAS_MAP)
    query_type = _find_query_type(query)
    for alias, records in kb["alias_to_entity"].items():
        if not alias or alias not in query_lower:
            continue
        for record in records:
            name = record["canonical_name"]
            if name in seen:
                continue
            if query_has_gas and name in {"甲烷", "氧化亚氮", "二氧化碳"} and record.get("entity_type") != "温室气体":
                continue
            if (
                query_type in {"factor_lookup", "validation", "source_explain"}
                and name in GENERIC_CONCEPT_ENTITIES
                and record.get("entity_type") != "温室气体"
            ):
                continue
            seen.add(name)
            score = len(alias)
            if record.get("entity_type") == "温室气体":
                score += 20
            if query_type == "factor_lookup" and name in GENERIC_CONCEPT_ENTITIES:
                score -= 8
            if record.get("canonical_name") in {"水稻", "玉米", "小麦", "氮肥", "奶牛", "秸秆还田", "免耕", "生物炭"}:
                score += 3
            matches.append((score, record))
    matches.sort(key=lambda item: (-item[0], item[1]["canonical_name"]))
    return [item[1] for item in matches]


def _extract_normalized_query(query: str, kb: Dict[str, Any], matched_entities: List[Dict[str, Any]]) -> Dict[str, Any]:
    normalized: Dict[str, Any] = {}
    query_lower = query.lower()
    for alias, gas in GAS_ALIAS_MAP.items():
        if alias in query_lower:
            normalized["gas"] = gas
            break
    for alias, region in REGION_ALIAS_MAP.items():
        if alias in query:
            normalized["region"] = region
            break
    for record in matched_entities:
        entity_type = record.get("entity_type")
        name = record.get("canonical_name")
        if entity_type == "作物" and "entity" not in normalized:
            normalized["entity"] = name
        elif entity_type == "肥料" and "entity" not in normalized:
            normalized["entity"] = name
        elif entity_type == "畜禽" and "entity" not in normalized:
            normalized["entity"] = name
        elif entity_type == "温室气体" and "gas" not in normalized and name in {"CH4", "N2O", "CO2"}:
            normalized["gas"] = name
        elif entity_type == "地区" and "region" not in normalized:
            normalized["region"] = name
        elif entity_type == "措施" and "entity" not in normalized:
            normalized["entity"] = name

    if "单季稻" in query:
        normalized["rice_type"] = "单季稻"
    elif "双季早稻" in query:
        normalized["rice_type"] = "双季早稻"
    elif "双季晚稻" in query:
        normalized["rice_type"] = "双季晚稻"
    return normalized


def _score_factor_record(record: Dict[str, Any], normalized_query: Dict[str, Any], query: str) -> int:
    score = 0
    entity = normalized_query.get("entity")
    gas = normalized_query.get("gas")
    region = normalized_query.get("region")
    rice_type = normalized_query.get("rice_type")
    factor_value = record.get("factor")
    unit = _normalize_text(record.get("unit"))
    region_text = " ".join(
        filter(
            None,
            [
                _normalize_text(record.get("region")),
                _normalize_text(record.get("conditions", {}).get("区域或区域条件")),
                _normalize_text(record.get("conditions", {}).get("省（市、自治区）")),
            ],
        )
    )

    if entity and record.get("entity") == entity:
        score += 5
    if gas and record.get("gas") == gas:
        score += 4
    if region and record.get("region") == region:
        score += 3
    if region and region_text and region in region_text:
        score += 3
    if rice_type and record.get("conditions", {}).get("rice_type") == rice_type:
        score += 2
    if entity and entity in _normalize_text(record.get("scene")):
        score += 1
    scene = _normalize_text(record.get("scene"))
    if entity == "水稻" and "水稻种植" in scene:
        score += 4
    if entity == "水稻" and "秸秆露天焚烧" in scene:
        score -= 5
    if entity in {"奶牛", "肉牛", "绵羊", "山羊", "猪"} and "肠道发酵" in scene:
        score += 3
    if gas == "N2O" and "管理土壤" in scene:
        score += 4
    if gas == "N2O" and "粪便管理" in scene:
        score -= 4
    if factor_value is None:
        score -= 10
    if factor_value == 0:
        score -= 4
    if unit in {"No dimension", "Dimensionless"}:
        score -= 6
    if "因子" in query or "系数" in query:
        score += 1
    score += max(0, 6 - int(record.get("source_priority") or 99))
    return score


def _lookup_factors(query: str, normalized_query: Dict[str, Any], kb: Dict[str, Any]) -> List[Dict[str, Any]]:
    if "碳汇系数" in query and normalized_query.get("entity") in CROP_SINK_FACTORS:
        factor = CROP_SINK_FACTORS[normalized_query["entity"]]
        return [{
            "id": f"curated_sink_{normalized_query['entity']}",
            "entity": normalized_query["entity"],
            "entity_type": "作物",
            "scene": "农作物碳汇系数",
            "region": None,
            "gas": "CO2",
            "factor": factor["factor"],
            "unit": factor["unit"],
            "conditions": {"factor_name": "碳汇系数"},
            "source": factor["source"],
            "source_id": None,
            "source_priority": 3,
        }]

    region = normalized_query.get("region")
    if normalized_query.get("entity") == "水稻" and normalized_query.get("gas") == "CH4" and region:
        region_factor = RICE_CH4_REGION_FACTORS.get(region)
        rice_type = normalized_query.get("rice_type", "单季稻")
        if region_factor and rice_type in region_factor:
            factor = region_factor[rice_type]
            return [{
                "id": f"curated_rice_ch4_{region}_{rice_type}",
                "entity": "水稻",
                "entity_type": "作物",
                "scene": "水稻种植",
                "region": region,
                "gas": "CH4",
                "factor": factor["factor"],
                "unit": factor["unit"],
                "conditions": {"rice_type": rice_type, "factor_name": "稻田CH4排放因子"},
                "source": factor["source"],
                "source_id": None,
                "source_priority": 3,
            }]

    if normalized_query.get("gas") == "N2O" and region and region in FARMLAND_N2O_REGION_FACTORS:
        factor = FARMLAND_N2O_REGION_FACTORS[region]
        return [{
            "id": f"curated_farmland_n2o_{region}",
            "entity": normalized_query.get("entity") or "农田土壤",
            "entity_type": "土壤",
            "scene": "管理土壤直接N2O排放",
            "region": region,
            "gas": "N2O",
            "factor": factor["factor"],
            "unit": factor["unit"],
            "conditions": {"factor_name": "农田N2O排放因子"},
            "source": factor["source"],
            "source_id": None,
            "source_priority": 3,
        }]

    records = []
    for record in kb["factor_index"]:
        if normalized_query.get("entity") and record.get("entity") != normalized_query["entity"]:
            continue
        if normalized_query.get("gas") and record.get("gas") != normalized_query["gas"]:
            continue
        if normalized_query.get("region"):
            record_region = _normalize_text(record.get("region"))
            region_text = " ".join(
                filter(
                    None,
                    [
                        record_region,
                        _normalize_text(record.get("conditions", {}).get("区域或区域条件")),
                        _normalize_text(record.get("conditions", {}).get("省（市、自治区）")),
                    ],
                )
            )
            if region_text and normalized_query["region"] not in region_text:
                continue
        if normalized_query.get("rice_type"):
            rice_type = record.get("conditions", {}).get("rice_type")
            if rice_type and rice_type != normalized_query["rice_type"]:
                continue
        records.append(record)

    if not records and normalized_query.get("entity"):
        for record in kb["factor_index"]:
            if record.get("entity") == normalized_query["entity"]:
                if normalized_query.get("gas") and record.get("gas") != normalized_query["gas"]:
                    continue
                records.append(record)

    scored = [(_score_factor_record(record, normalized_query, query), record) for record in records]
    scored.sort(key=lambda item: (-item[0], item[1].get("source_priority", 99), item[1].get("id", "")))
    return [item[1] for item in scored[:8] if item[0] > 0]


def _lookup_relation_triples(normalized_query: Dict[str, Any], matched_entities: List[Dict[str, Any]], kb: Dict[str, Any]) -> List[Dict[str, Any]]:
    names = [record["canonical_name"] for record in matched_entities]
    if normalized_query.get("entity") and normalized_query["entity"] not in names:
        names.append(normalized_query["entity"])
    triples: List[Dict[str, Any]] = []
    seen = set()
    for name in names:
        for triple in kb["triple_by_subject"].get(name, []):
            key = (triple["subject"], triple["predicate"], triple["object"])
            if key not in seen:
                seen.add(key)
                triples.append(triple)
        for triple in kb["triple_by_object"].get(name, []):
            key = (triple["subject"], triple["predicate"], triple["object"])
            if key not in seen:
                seen.add(key)
                triples.append(triple)
    triples.sort(key=lambda item: (item.get("source") != "项目本体规则", item["subject"], item["predicate"]))
    return triples[:8]


def _lookup_evidence(factor_matches: List[Dict[str, Any]], kb: Dict[str, Any]) -> List[Dict[str, Any]]:
    cards: List[Dict[str, Any]] = []
    seen = set()
    for factor in factor_matches[:4]:
        source_id = str(factor.get("source_id") or "").strip()
        for card in kb["evidence_by_source_id"].get(source_id, []):
            key = card.get("evidence_id")
            if key and key not in seen:
                seen.add(key)
                cards.append(card)
    return cards[:6]


def _lookup_definition(query: str, normalized_query: Dict[str, Any], matched_entities: List[Dict[str, Any]], kb: Dict[str, Any]) -> Optional[str]:
    for pattern, answer in GENERIC_QA_PATTERNS.items():
        if pattern in query:
            return answer
    triples = _lookup_relation_triples(normalized_query, matched_entities, kb)
    entity_name = normalized_query.get("entity")
    if entity_name:
        type_triples = [item for item in triples if item.get("subject") == entity_name and item.get("predicate") == "类型"]
        role_triples = [item for item in triples if item.get("subject") == entity_name and item.get("predicate") == "碳角色"]
        desc_triples = [item for item in triples if item.get("subject") == entity_name and item.get("predicate") in {"定义", "描述", "释义"}]
        parts = []
        if type_triples:
            parts.append(f"{entity_name}属于{type_triples[0].get('object')}。")
        if role_triples:
            parts.append(f"其碳角色偏向{role_triples[0].get('object')}。")
        if desc_triples:
            parts.append(desc_triples[0].get("object"))
        if parts:
            return "".join(parts)
    return None


def _build_relation_summary(triples: List[Dict[str, Any]], entity_name: Optional[str] = None) -> str:
    if not triples:
        return ""
    parts: List[str] = []
    focus = entity_name or _normalize_text(triples[0].get("subject"))
    type_triples = [item for item in triples if item.get("subject") == focus and item.get("predicate") == "类型"]
    role_triples = [item for item in triples if item.get("subject") == focus and item.get("predicate") == "碳角色"]
    desc_triples = [item for item in triples if item.get("subject") == focus and item.get("predicate") in {"定义", "描述", "释义"}]
    relation_triples = [
        item for item in triples
        if item.get("predicate") not in {"类型", "碳角色", "定义", "描述", "释义"}
    ]

    if type_triples:
        parts.append(f"{focus}属于{type_triples[0].get('object')}。")
    if role_triples:
        parts.append(f"其碳角色偏向{role_triples[0].get('object')}。")
    if desc_triples:
        parts.append(_normalize_text(desc_triples[0].get("object")))
    if relation_triples and len(parts) < 2:
        top = relation_triples[0]
        parts.append(f"{_normalize_text(top.get('subject'))}与{_normalize_text(top.get('object'))}之间的关系是“{_normalize_text(top.get('predicate'))}”。")
    return "".join(part for part in parts if part)


def _build_ontology_from_indexes(kb: Dict[str, Any]) -> Dict[str, Any]:
    entity_types: Dict[str, Dict[str, Any]] = {}
    for entity_type, names in kb["entities_by_type"].items():
        entity_types[entity_type] = {
            "examples": names[:30],
            "description": f"{entity_type}实体集合",
        }

    relationship_types: Dict[str, Dict[str, Any]] = {}
    for triple in kb["triple_index"]:
        predicate = triple.get("predicate")
        if not predicate or predicate in relationship_types:
            continue
        relationship_types[predicate] = {
            "from": triple.get("subject_type"),
            "to": triple.get("object_type"),
            "label": "知识关系",
            "description": f"{predicate}关系",
        }

    metadata = kb.get("manifest", {})
    return {
        "metadata": {
            "name": metadata.get("name", "rag_kb"),
            "version": metadata.get("version", "1.0.0"),
            "description": "基于 rag_kb 结构化索引构建的本体视图",
        },
        "entity_types": entity_types,
        "relationship_types": relationship_types,
        "common_knowledge": {
            "数据统计": metadata.get("record_counts", {}),
        },
    }


def _load_external_kb() -> Dict[str, Any]:
    if os.path.exists(LEGACY_ONTOLOGY_PATH):
        try:
            with open(LEGACY_ONTOLOGY_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("加载外部知识库失败: %s", e)
    return {}


class RagTool:
    name = "rag_search"
    description = "从本地结构化知识库检索实体、关系、因子和证据，减少大模型幻觉"

    def __init__(self):
        self.kb = _load_rag_kb()
        self.external_kb = _load_external_kb()
        self._stats = {"hits": 0, "misses": 0}

    def search(self, query: str) -> Dict[str, Any]:
        query = _normalize_text(query)
        cached = _rag_cache_get(query)
        if cached:
            return cached
        matched_entities = _match_entities(query, self.kb)
        normalized_query = _extract_normalized_query(query, self.kb, matched_entities)
        query_type = _find_query_type(query)

        result: Dict[str, Any] = {
            "hit": False,
            "query_type": query_type,
            "normalized_query": normalized_query,
            "entity_matches": matched_entities[:8],
            "factor_matches": [],
            "triple_matches": [],
            "evidence_cards": [],
            "message": "",
        }

        if query_type == "definition":
            answer = _lookup_definition(query, normalized_query, matched_entities, self.kb)
            if answer:
                result["hit"] = True
                result["message"] = answer
            result["triple_matches"] = _lookup_relation_triples(normalized_query, matched_entities, self.kb)
            if not result["message"] and result["triple_matches"]:
                result["message"] = _build_relation_summary(result["triple_matches"], normalized_query.get("entity"))
                if result["message"]:
                    result["hit"] = True
            return _rag_cache_set(query, result)

        if query_type in {"factor_lookup", "source_explain", "general_qa"}:
            factor_matches = _lookup_factors(query, normalized_query, self.kb)
            evidence_cards = _lookup_evidence(factor_matches, self.kb)
            result["factor_matches"] = factor_matches
            result["evidence_cards"] = evidence_cards
            if factor_matches:
                result["hit"] = True
            if query_type == "source_explain" and evidence_cards:
                result["message"] = "已找到相关来源说明。"

        if query_type in {"relation_lookup", "general_qa", "validation"}:
            triple_matches = _lookup_relation_triples(normalized_query, matched_entities, self.kb)
            result["triple_matches"] = triple_matches
            if triple_matches:
                result["hit"] = True
                if not result["message"]:
                    result["message"] = _build_relation_summary(triple_matches, normalized_query.get("entity"))

        if query_type == "validation":
            result["message"] = "已完成参数校验候选查询。"

        return _rag_cache_set(query, result)

    def run(self, query: str) -> str:
        logger.info("执行知识库检索: %s", query)
        result = self.search(query)
        if result["hit"]:
            self._stats["hits"] += 1
            return self._format_result(result)
        self._stats["misses"] += 1
        return self._no_result_msg()

    def _format_result(self, result: Dict[str, Any]) -> str:
        if result.get("message") and not result.get("factor_matches") and not result.get("triple_matches"):
            return f"【知识库检索结果（结构化模式）】\n\n{result['message']}"

        lines = ["【知识库检索结果（结构化模式）】"]
        query_type = result.get("query_type")
        if query_type:
            lines.append(f"\n查询类型：{query_type}")

        normalized_query = result.get("normalized_query") or {}
        if normalized_query:
            lines.append("\n【归一化查询】")
            for key, value in normalized_query.items():
                lines.append(f"  • {key}: {value}")

        entity_matches = result.get("entity_matches") or []
        if entity_matches:
            lines.append("\n【命中实体】")
            for entity in entity_matches[:6]:
                aliases = entity.get("aliases") or []
                alias_text = f"；别名: {', '.join(aliases[:4])}" if aliases else ""
                lines.append(f"  • {entity['canonical_name']} [{entity['entity_type']}] {alias_text}")

        factor_matches = result.get("factor_matches") or []
        if factor_matches:
            lines.append("\n【命中因子】")
            for factor in factor_matches[:5]:
                factor_value = factor.get("factor")
                factor_text = factor_value if factor_value is not None else factor.get("factor_raw", "N/A")
                extra = []
                if factor.get("region"):
                    extra.append(f"地区={factor['region']}")
                if factor.get("scene"):
                    extra.append(f"场景={factor['scene']}")
                if factor.get("conditions", {}).get("factor_name"):
                    extra.append(f"类型={factor['conditions']['factor_name']}")
                lines.append(
                    f"  • {factor['entity']} / {factor.get('gas') or '未标注气体'}: "
                    f"{factor_text} {factor.get('unit') or ''} "
                    f"（来源: {factor['source']}；{'；'.join(extra)}）"
                )

        triple_matches = result.get("triple_matches") or []
        if triple_matches:
            lines.append("\n【关系知识】")
            for triple in triple_matches[:6]:
                lines.append(f"  • {triple['subject']} - {triple['predicate']} -> {triple['object']}（来源: {triple['source']}）")

        evidence_cards = result.get("evidence_cards") or []
        if evidence_cards:
            lines.append("\n【来源证据】")
            for card in evidence_cards[:3]:
                text = _normalize_text(card.get("text"))[:120]
                lines.append(f"  • {card.get('title') or '证据卡片'}：{text}（来源: {card['source']}）")

        if result.get("message"):
            lines.append(f"\n提示：{result['message']}")

        return "\n".join(lines)

    def _no_result_msg(self) -> str:
        return """【知识库检索结果】

本地知识库中未找到与您问题直接相关的结构化内容。
请尝试更具体的关键词（如作物名称、温室气体类型、因子、措施、地区）。
我将联网搜索最新信息来补充答案。"""

    def stats(self) -> Dict[str, int]:
        return self._stats.copy()


def create_rag_tool() -> RagTool:
    return RagTool()


def rebuild_knowledge_base():
    _load_rag_kb.cache_clear()
    _RAG_QUERY_CACHE.clear()
    logger.info("rag_kb 索引已重新加载")


def get_ontology() -> Dict[str, Any]:
    kb = _load_rag_kb()
    ontology = _build_ontology_from_indexes(kb)
    if os.path.exists(LEGACY_ONTOLOGY_PATH):
        ontology["external_kb"] = _load_external_kb()
    return ontology


def validate_param_against_ontology(param_key: str, param_value: Any) -> Dict[str, Any]:
    result = {"valid": True, "warning": None, "suggestion": None}
    expected_type = ENTITY_PARAM_TYPES.get(param_key)
    if not expected_type:
        return result

    kb = _load_rag_kb()
    value_text = _normalize_text(param_value)
    if not value_text:
        result["valid"] = False
        result["warning"] = f"参数 '{param_key}' 不能为空"
        return result

    possible_matches = kb["alias_to_entity"].get(value_text.lower(), [])
    match = next((item for item in possible_matches if item.get("entity_type") == expected_type), None)
    if not match and possible_matches:
        match = possible_matches[0]
    if not match:
        result["valid"] = False
        candidates = COMMON_ENTITY_SUGGESTIONS.get(expected_type) or []
        result["warning"] = f"{expected_type} '{param_value}' 不在本地知识库中"
        result["suggestion"] = f"可能是: {', '.join(candidates)}" if candidates else None
        return result

    if match.get("entity_type") != expected_type:
        result["valid"] = False
        result["warning"] = f"'{param_value}' 已识别为 {match.get('entity_type')}，不是 {expected_type}"
        result["suggestion"] = f"标准名称: {match.get('canonical_name')}"
        return result

    if match.get("canonical_name") != value_text:
        result["suggestion"] = f"建议使用标准名称: {match.get('canonical_name')}"
    return result


def _find_best_factor(entity: str, gas: Optional[str] = None, region: Optional[str] = None) -> Optional[Dict[str, Any]]:
    kb = _load_rag_kb()
    candidates = []
    for record in kb["factor_index"]:
        if record.get("entity") != entity:
            continue
        if gas and record.get("gas") != gas:
            continue
        if region and record.get("region") not in (None, region):
            continue
        candidates.append(record)
    candidates.sort(key=lambda item: (item.get("source_priority", 99), item.get("id", "")))
    return candidates[0] if candidates else None


def get_rice_ch4_factor(region: str, rice_type: str = "单季稻") -> Optional[Dict]:
    if region in RICE_CH4_REGION_FACTORS and rice_type in RICE_CH4_REGION_FACTORS[region]:
        factor = RICE_CH4_REGION_FACTORS[region][rice_type]
        return {
            "factor": factor["factor"],
            "unit": factor["unit"],
            "source": factor["source"],
            "region": region,
        }
    kb = _load_rag_kb()
    candidates = []
    for record in kb["factor_index"]:
        if record.get("entity") != "水稻" or record.get("gas") != "CH4":
            continue
        scene = _normalize_text(record.get("scene"))
        if "水稻种植" not in scene:
            continue
        record_region = record.get("region") or _normalize_text(record.get("conditions", {}).get("区域或区域条件"))
        if region and record_region and region not in record_region:
            continue
        cond_rice_type = record.get("conditions", {}).get("rice_type")
        if cond_rice_type and cond_rice_type != rice_type:
            continue
        candidates.append(record)
    candidates.sort(
        key=lambda item: (
            item.get("source_priority", 99),
            region not in str(item.get("conditions", {}).get("区域或区域条件", "")),
            item.get("factor") is None,
            item.get("id", ""),
        )
    )
    if not candidates:
        return None
    record = candidates[0]
    return {
        "factor": record.get("factor"),
        "unit": record.get("unit"),
        "source": record.get("source"),
        "region": record.get("region"),
    }


def get_n2o_factor(region: str) -> Optional[Dict]:
    if region in FARMLAND_N2O_REGION_FACTORS:
        factor = FARMLAND_N2O_REGION_FACTORS[region]
        return {
            "factor": factor["factor"],
            "unit": factor["unit"],
            "source": factor["source"],
            "region": region,
        }
    kb = _load_rag_kb()
    candidates = []
    for record in kb["factor_index"]:
        if record.get("gas") != "N2O":
            continue
        scene = _normalize_text(record.get("scene"))
        if "管理土壤" not in scene and "农田" not in scene:
            continue
        if "粪便管理" in scene or "燃料燃烧" in scene:
            continue
        record_region = record.get("region") or _normalize_text(record.get("conditions", {}).get("区域或区域条件"))
        if region and record_region and region not in record_region:
            continue
        candidates.append(record)
    candidates.sort(
        key=lambda item: (
            item.get("source_priority", 99),
            region not in str(item.get("conditions", {}).get("区域或区域条件", "")),
            item.get("factor") is None,
            _normalize_text(item.get("unit")) in {"No dimension", "Dimensionless"},
            item.get("id", ""),
        )
    )
    if not candidates:
        return None
    record = candidates[0]
    return {
        "factor": record.get("factor"),
        "unit": record.get("unit"),
        "source": record.get("source"),
        "region": record.get("region"),
    }


def get_livestock_ch4_factor(animal_type: str, farming_mode: str = "intensive") -> Optional[float]:
    record = _find_best_factor(animal_type, gas="CH4")
    if not record:
        validation = validate_param_against_ontology("animal_type", animal_type)
        suggestion = validation.get("suggestion")
        if suggestion:
            suggested_name = suggestion.replace("建议使用标准名称: ", "")
            record = _find_best_factor(suggested_name, gas="CH4")
    return record.get("factor") if record else None
