"""
构建首版 rag_kb 本地知识库索引。

输出文件：
- backend/data/knowledge_base/rag_kb_entity_index.json
- backend/data/knowledge_base/rag_kb_factor_index.json
- backend/data/knowledge_base/rag_kb_evidence_cards.json
- backend/data/knowledge_base/rag_kb_triple_index.json
- backend/data/knowledge_base/rag_kb_manifest.json
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


SOURCE_PRIORITY = {
    "国家温室气体排放因子数据库": 1,
    "IPCC_EFDB": 2,
    "项目本体规则": 3,
    "AgriKG": 4,
    "ownthink": 5,
}

ENTITY_TYPE_MAP = {
    "作物": "作物",
    "肥料": "肥料",
    "温室气体": "温室气体",
    "土壤": "土壤",
    "碳汇措施": "措施",
    "农业措施": "措施",
    "畜禽": "畜禽",
    "灌溉": "措施",
    "地区": "地区",
    "实体": "概念",
}

ENTITY_KEYWORDS = [
    {"canonical": "水稻", "entity_type": "作物", "aliases": ["稻田", "稻", "稻谷", "单季稻", "双季稻", "水稻种植"], "keywords": ["水稻", "rice", "单季稻", "双季稻", "稻田"]},
    {"canonical": "小麦", "entity_type": "作物", "aliases": ["wheat"], "keywords": ["小麦", "wheat"]},
    {"canonical": "玉米", "entity_type": "作物", "aliases": ["corn", "maize"], "keywords": ["玉米", "corn", "maize"]},
    {"canonical": "大豆", "entity_type": "作物", "aliases": ["soybean"], "keywords": ["大豆", "soybean"]},
    {"canonical": "油菜", "entity_type": "作物", "aliases": ["rapeseed"], "keywords": ["油菜", "rapeseed"]},
    {"canonical": "花生", "entity_type": "作物", "aliases": ["peanut"], "keywords": ["花生", "peanut"]},
    {"canonical": "马铃薯", "entity_type": "作物", "aliases": ["potato", "薯类"], "keywords": ["马铃薯", "potato", "薯类"]},
    {"canonical": "棉花", "entity_type": "作物", "aliases": ["cotton"], "keywords": ["棉花", "cotton"]},
    {"canonical": "甘蔗", "entity_type": "作物", "aliases": ["sugarcane"], "keywords": ["甘蔗", "sugarcane"]},
    {"canonical": "茶叶", "entity_type": "作物", "aliases": ["茶"], "keywords": ["茶叶", "茶树", "tea"]},
    {"canonical": "氮肥", "entity_type": "肥料", "aliases": ["氮素肥料", "nitrogen fertilizer"], "keywords": ["氮肥", "nitrogen fertilizer", "nitrogen input"]},
    {"canonical": "尿素", "entity_type": "肥料", "aliases": ["urea"], "keywords": ["尿素", "urea"]},
    {"canonical": "磷肥", "entity_type": "肥料", "aliases": ["phosphate fertilizer"], "keywords": ["磷肥"]},
    {"canonical": "钾肥", "entity_type": "肥料", "aliases": ["potash fertilizer"], "keywords": ["钾肥"]},
    {"canonical": "复合肥", "entity_type": "肥料", "aliases": ["compound fertilizer"], "keywords": ["复合肥"]},
    {"canonical": "有机肥", "entity_type": "肥料", "aliases": ["organic fertilizer"], "keywords": ["有机肥"]},
    {"canonical": "CH4", "entity_type": "温室气体", "aliases": ["甲烷", "METHANE"], "keywords": ["CH4", "甲烷", "METHANE"]},
    {"canonical": "N2O", "entity_type": "温室气体", "aliases": ["氧化亚氮", "NITROUS OXIDE"], "keywords": ["N2O", "氧化亚氮", "NITROUS OXIDE"]},
    {"canonical": "CO2", "entity_type": "温室气体", "aliases": ["二氧化碳", "CARBON DIOXIDE"], "keywords": ["CO2", "二氧化碳", "CARBON DIOXIDE"]},
    {"canonical": "秸秆还田", "entity_type": "措施", "aliases": ["straw return"], "keywords": ["秸秆还田", "straw return"]},
    {"canonical": "免耕", "entity_type": "措施", "aliases": ["no-tillage", "no till"], "keywords": ["免耕", "no-tillage", "no till"]},
    {"canonical": "生物炭", "entity_type": "措施", "aliases": ["biochar"], "keywords": ["生物炭", "biochar"]},
    {"canonical": "农田土壤", "entity_type": "土壤", "aliases": ["cropland soil", "managed soils"], "keywords": ["农田土壤", "cropland", "managed soils", "soil organic carbon"]},
    {"canonical": "土壤有机碳", "entity_type": "土壤", "aliases": ["SOC"], "keywords": ["土壤有机碳", "soil organic carbon", "SOC"]},
    {"canonical": "奶牛", "entity_type": "畜禽", "aliases": ["dairy cattle"], "keywords": ["奶牛", "dairy cattle"]},
    {"canonical": "肉牛", "entity_type": "畜禽", "aliases": ["非奶牛", "beef cattle"], "keywords": ["肉牛", "非奶牛", "beef cattle"]},
    {"canonical": "猪", "entity_type": "畜禽", "aliases": ["swine", "pig"], "keywords": ["猪", "swine", "pig"]},
    {"canonical": "山羊", "entity_type": "畜禽", "aliases": ["goat"], "keywords": ["山羊", "goat"]},
    {"canonical": "绵羊", "entity_type": "畜禽", "aliases": ["sheep"], "keywords": ["绵羊", "sheep"]},
]

CORE_REGIONS = [
    "四川", "重庆", "贵州", "云南", "西南", "中西南", "华北", "华东", "华南", "东北", "西北",
    "北京", "天津", "河北", "河南", "山东", "黑龙江", "吉林", "辽宁", "浙江", "上海", "江苏",
    "安徽", "江西", "湖南", "湖北", "广东", "广西", "海南", "福建", "内蒙古", "新疆", "甘肃",
    "青海", "西藏", "陕西", "山西", "宁夏",
]

OWNTHINK_RELATION_WHITELIST = {
    "别名", "别称", "定义", "释义", "用途", "作用", "分类", "类型", "特点",
    "影响", "方法", "原理", "意义", "含义", "应用", "来源", "性质"
}

NOISE_NAME_KEYWORDS = [
    "期刊", "杂志", "出版社", "主办单位", "国际刊号", "国内刊号", "邮发代号",
]

CURATED_ROLE_TRIPLES = {
    "秸秆还田": {"entity_type": "措施", "role": "碳汇"},
    "免耕": {"entity_type": "措施", "role": "碳汇"},
    "生物炭": {"entity_type": "措施", "role": "碳汇"},
    "氮肥": {"entity_type": "肥料", "role": "碳源"},
    "尿素": {"entity_type": "肥料", "role": "碳源"},
}

CORE_GASES = {"CH4", "N2O", "CO2"}

ENTITY_CANONICAL_REDIRECT = {
    "甲烷": "CH4",
    "氧化亚氮": "N2O",
    "二氧化碳": "CO2",
    "METHANE": "CH4",
    "NITROUS OXIDE": "N2O",
    "CARBON DIOXIDE": "CO2",
}

ENTITY_TYPE_OVERRIDE = {
    "CH4": "温室气体",
    "N2O": "温室气体",
    "CO2": "温室气体",
    "碳汇": "概念",
    "碳源": "概念",
}

ENTITY_LABEL_WHITELIST = {
    "碳汇", "碳源", "碳效", "农业基础", "农田", "作物", "肥料", "土壤", "措施", "畜禽", "地区",
    "农田秸秆露天焚烧", "尿素施用", "管理土壤直接N2O排放", "管理土壤间接N2O排放", "水稻种植", "农田"
}

AGRIKG_PREDICATE_MAP = {
    "rdf:type": "类型",
    "rdfs:description": "描述",
    "agri-carbon:carbonLabel": "碳角色",
}


def clean_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return re.sub(r"\s+", " ", text)


def normalize_formula_tokens(text: Optional[str]) -> str:
    raw = text or ""
    trans = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
    return raw.translate(trans)


def clean_alias_text(value: Any) -> Optional[str]:
    text = clean_text(value)
    if not text:
        return None
    if text.startswith("<meta") or text.startswith('"'):
        return None
    if "http://" in text or "https://" in text:
        return None
    if text.startswith("因子"):
        return None
    if "METHANE" in text and ("CARBON DIOXIDE" in text or "NITROUS OXIDE" in text):
        return None
    if "NON METHANE" in text:
        return None
    if text.count(" ") > 4:
        return None
    if len(text) > 50:
        return None
    return text


def unique_list(values: Iterable[Any]) -> List[Any]:
    result = []
    seen = set()
    for value in values:
        if value is None:
            continue
        key = json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else str(value)
        if key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result


def parse_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = clean_text(value)
    if not text:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def detect_region(*texts: Any) -> Optional[str]:
    merged = " ".join(filter(None, (clean_text(text) for text in texts)))
    for region in CORE_REGIONS:
        if region in merged:
            return region
    return None


def map_gas(value: Any) -> Optional[str]:
    text = normalize_formula_tokens(clean_text(value) or "").upper()
    if not text:
        return None
    if "CH4" in text or "METHANE" in text or "甲烷" in text:
        return "CH4"
    if "N2O" in text or "氧化亚氮" in text or "NITROUS OXIDE" in text:
        return "N2O"
    if "CO2" in text or "CARBON DIOXIDE" in text or "二氧化碳" in text:
        return "CO2"
    return clean_text(value)


def normalize_label(label: Any) -> Optional[str]:
    text = clean_text(label)
    if not text:
        return None
    if text in CORE_GASES:
        return None
    if text.startswith("agri-carbon:") or text.startswith("rdf:") or text.startswith("rdfs:"):
        return None
    if text.startswith("按"):
        return None
    if text in ENTITY_LABEL_WHITELIST:
        return text
    return None


def normalize_predicate(predicate: Optional[str]) -> Optional[str]:
    text = clean_text(predicate)
    if not text:
        return None
    return AGRIKG_PREDICATE_MAP.get(text, text)


def normalize_entity_type(raw_type: Optional[str]) -> str:
    if raw_type in ENTITY_TYPE_MAP:
        return ENTITY_TYPE_MAP[raw_type]
    if not raw_type:
        return "概念"
    return raw_type


def detect_core_entity(*texts: Any) -> Tuple[Optional[str], Optional[str], List[str]]:
    merged = " ".join(filter(None, (clean_text(text) for text in texts)))
    merged_lower = merged.lower()
    found_aliases: List[str] = []
    for item in ENTITY_KEYWORDS:
        for keyword in item["keywords"]:
            if keyword.lower() in merged_lower:
                found_aliases.append(keyword)
                return item["canonical"], item["entity_type"], unique_list(found_aliases + item["aliases"])
    return None, None, []


def is_noisy_entity_name(name: Optional[str], description: Optional[str] = None) -> bool:
    text = clean_text(name) or ""
    desc = clean_text(description) or ""
    if not text:
        return True
    lower = text.lower()
    if len(text) > 40:
        return True
    if text.startswith("<meta") or text.startswith('"'):
        return True
    if "http://" in lower or "https://" in lower:
        return True
    if "[" in text or "]" in text:
        return True
    if "content=" in lower:
        return True
    if text.count("与") >= 2 or text.count("、") >= 2:
        return True
    if "关于" in text or "批准" in text or "学习活动" in text or "问题的说明" in text or "政务公开办" in text:
        return True
    if any(token in text for token in ["聚合物", "添加剂", "议定书", "政务", "公告", "项目"]):
        return True
    if any(token in text for token in ["政府", "公告", "议定书", "实验室", "检测方法", "试剂盒", "共和国", "中华人民共和国"]):
        return True
    if any(token in text for token in ["塑料书", "童话", "研讨会", "实施方案", "功能分析", "选育", "推广", "防治"]):
        return True
    if "长期施肥下" in text or "间、套种" in text:
        return True
    if "技术" in text and len(text) > 18:
        return True
    if "影响" in text and len(text) > 18:
        return True
    if re.search(r"[A-Za-z0-9_-]{15,}", text):
        return True
    if any(keyword in text for keyword in NOISE_NAME_KEYWORDS):
        return True
    if any(keyword in desc for keyword in NOISE_NAME_KEYWORDS):
        return True
    return False


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


class EntityRegistry:
    def __init__(self) -> None:
        self._records: Dict[str, Dict[str, Any]] = {}

    def add(
        self,
        canonical_name: Optional[str],
        entity_type: Optional[str],
        *,
        aliases: Optional[Iterable[str]] = None,
        labels: Optional[Iterable[str]] = None,
        validation_enabled: bool = True,
        source: Optional[str] = None,
    ) -> None:
        name = clean_text(canonical_name)
        if not name:
            return
        name = ENTITY_CANONICAL_REDIRECT.get(name, name)
        entity_type = normalize_entity_type(entity_type)
        entity_type = ENTITY_TYPE_OVERRIDE.get(name, entity_type)
        record = self._records.setdefault(
            name,
            {
                "canonical_name": name,
                "entity_type": entity_type,
                "aliases": [],
                "labels": [],
                "validation_enabled": validation_enabled,
                "sources": [],
            },
        )
        if record["entity_type"] == "概念" and entity_type != "概念":
            record["entity_type"] = entity_type
        if name in ENTITY_TYPE_OVERRIDE:
            record["entity_type"] = ENTITY_TYPE_OVERRIDE[name]
        if aliases:
            normalized_aliases = []
            for alias in aliases:
                alias_text = clean_alias_text(alias)
                if not alias_text:
                    continue
                if ENTITY_CANONICAL_REDIRECT.get(alias_text) == name:
                    normalized_aliases.append(alias_text)
                    continue
                if alias_text == name:
                    continue
                normalized_aliases.append(alias_text)
            record["aliases"] = unique_list(record["aliases"] + normalized_aliases)
        if labels:
            record["labels"] = unique_list(record["labels"] + [normalize_label(x) for x in labels if normalize_label(x)])
        if source:
            record["sources"] = unique_list(record["sources"] + [source])
        record["validation_enabled"] = record["validation_enabled"] or validation_enabled

    def build_index(self) -> List[Dict[str, Any]]:
        records = []
        for item in self._records.values():
            aliases = item["aliases"]
            if item["entity_type"] == "温室气体":
                alias_whitelist = {
                    "CH4": {"甲烷", "METHANE"},
                    "N2O": {"氧化亚氮", "NITROUS OXIDE"},
                    "CO2": {"二氧化碳", "CARBON DIOXIDE"},
                }.get(item["canonical_name"], set())
                aliases = [alias for alias in aliases if alias in alias_whitelist]
            item["aliases"] = unique_list(aliases)
            records.append(item)
        return sorted(records, key=lambda item: (item["entity_type"], item["canonical_name"]))

    def infer_type(self, name: Optional[str]) -> Optional[str]:
        text = clean_text(name)
        if not text:
            return None
        record = self._records.get(text)
        if record:
            return record["entity_type"]
        return None


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_from_national_factors(data: List[Dict[str, Any]], entities: EntityRegistry) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    for row in data:
        factor_key = next((key for key in row.keys() if "因子" in str(key) and "因子ID" not in str(key)), None)
        factor_value = row.get(factor_key) if factor_key else None
        factor_numeric = parse_float(factor_value)
        table_name = clean_text(row.get("表名"))
        entity_name = table_name.split("-")[-1] if table_name else None
        scene = table_name
        gas = map_gas(factor_key or table_name)
        region = detect_region(table_name, row.get("详情"))
        entity_type = None
        aliases: List[str] = []
        factor_name = None
        if "甲烷转化因子" in (table_name or ""):
            factor_name = "甲烷转化因子"
            gas = "CH4"
        elif "甲烷" in (table_name or ""):
            factor_name = "甲烷排放因子"
        elif "氧化亚氮" in (table_name or "") or "N2O" in (table_name or ""):
            factor_name = "N2O排放因子"
        elif "二氧化碳" in (table_name or "") or "CO2" in (table_name or ""):
            factor_name = "CO2因子"

        if any(key in (table_name or "") for key in ["奶牛", "猪", "山羊", "绵羊", "牛"]):
            entity_type = "畜禽"
        elif any(key in (table_name or "") for key in ["肥", "尿素"]):
            entity_type = "肥料"
        elif any(key in (table_name or "") for key in ["水稻", "小麦", "玉米", "大豆", "油菜", "花生", "棉花"]):
            entity_type = "作物"
        elif "土壤" in (table_name or ""):
            entity_type = "土壤"

        core_entity, core_type, core_aliases = detect_core_entity(entity_name)
        if core_entity and core_type != "温室气体":
            entity_name = core_entity
            entity_type = core_type
            aliases.extend(core_aliases)
        elif not entity_name:
            fallback_entity, fallback_type, fallback_aliases = detect_core_entity(table_name, row.get("英文表名"))
            if fallback_entity and fallback_type != "温室气体":
                entity_name = fallback_entity
                entity_type = fallback_type
                aliases.extend(fallback_aliases)

        conditions = {}
        for key, value in row.items():
            key_text = clean_text(key)
            if not key_text or key_text in {"来源标签", "表名", "英文表名", "territoryId", "因子ID", "单位", "小数位", "详情", "变异系数（%）"}:
                continue
            if factor_key and key_text == factor_key:
                continue
            value_text = clean_text(value)
            if value_text:
                conditions[key_text] = value_text
        if factor_name:
            conditions["factor_name"] = factor_name

        unit = clean_text(row.get("单位"))
        source_id = clean_text(row.get("因子ID"))
        record: Dict[str, Any] = {
            "id": f"national_{source_id}" if source_id else f"national_{len(records) + 1}",
            "entity": entity_name,
            "entity_type": entity_type or "概念",
            "scene": scene,
            "region": region,
            "gas": gas,
            "factor": factor_numeric,
            "unit": unit,
            "conditions": conditions,
            "source": "国家温室气体排放因子数据库",
            "source_id": source_id,
            "source_priority": SOURCE_PRIORITY["国家温室气体排放因子数据库"],
        }
        if factor_numeric is None and clean_text(factor_value):
            record["factor_raw"] = clean_text(factor_value)
        if gas not in CORE_GASES:
            if factor_name == "甲烷转化因子":
                record["gas"] = "CH4"
            else:
                record["gas"] = None
        records.append(record)

        entities.add(
            entity_name,
            entity_type,
            aliases=aliases,
            labels=["碳源" if record.get("gas") in {"CH4", "N2O"} else None],
            source="国家温室气体排放因子数据库",
        )
        if gas:
            entities.add(gas, "温室气体", aliases=[row.get("ghgCode"), factor_key], source="国家温室气体排放因子数据库")
        detected_region = detect_region(region)
        if detected_region:
            entities.add(detected_region, "地区", source="国家温室气体排放因子数据库")
    return records


def build_from_ipcc_factors(data: List[Dict[str, Any]], entities: EntityRegistry) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    scene_map = {
        "3.B.2": "农田",
        "3.C.1.b": "农田秸秆露天焚烧",
        "3.C.3": "尿素施用",
        "3.C.4": "管理土壤直接N2O排放",
        "3.C.5": "管理土壤间接N2O排放",
        "3.C.7": "水稻种植",
    }
    for row in data:
        ipcc_code = clean_text(row.get("抓取分类代码"))
        scene = scene_map.get(ipcc_code or "", clean_text(row.get("IPCC2006分类")))
        gas = map_gas(row.get("气体"))
        if gas not in CORE_GASES:
            continue
        entity_name, entity_type, aliases = detect_core_entity(
            row.get("描述"),
            row.get("技术或实践"),
            row.get("参数或条件"),
            row.get("区域或区域条件"),
            row.get("减排或控制技术"),
            scene,
        )
        if not entity_name:
            if ipcc_code == "3.C.7":
                entity_name, entity_type = "水稻", "作物"
            elif ipcc_code == "3.C.3":
                entity_name, entity_type = "尿素", "肥料"
            else:
                entity_name, entity_type = "农田土壤", "土壤"

        conditions = {}
        for key in ["参数类型", "描述", "技术或实践", "参数或条件", "区域或区域条件", "减排或控制技术", "其他属性", "碳库", "IPCC工作表"]:
            value = clean_text(row.get(key))
            if value:
                conditions[key] = value

        value = row.get("数值")
        factor_numeric = parse_float(value)
        source_id = clean_text(row.get("因子编号"))
        record: Dict[str, Any] = {
            "id": f"ipcc_{source_id}" if source_id else f"ipcc_{len(records) + 1}",
            "entity": entity_name,
            "entity_type": entity_type or "概念",
            "scene": scene,
            "region": None,
            "gas": gas,
            "factor": factor_numeric,
            "unit": clean_text(row.get("单位")),
            "conditions": conditions,
            "source": "IPCC_EFDB",
            "source_id": source_id,
            "source_priority": SOURCE_PRIORITY["IPCC_EFDB"],
        }
        if factor_numeric is None and clean_text(value):
            record["factor_raw"] = clean_text(value)
        records.append(record)

        entities.add(
            entity_name,
            entity_type,
            aliases=aliases,
            labels=[scene],
            source="IPCC_EFDB",
        )
        if gas:
            entities.add(gas, "温室气体", aliases=[row.get("气体")], source="IPCC_EFDB")
    return records


def build_national_evidence(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cards = []
    for row in data:
        source_id = clean_text(row.get("pkid"))
        text_parts = [
            clean_text(row.get("factorSourcesDetailed")),
            clean_text(row.get("scopeDescription")),
            clean_text(row.get("factorNature")),
        ]
        applicable_conditions = {
            key: clean_text(row.get(key))
            for key in ["region", "timeRepresentative", "time", "ghgCode", "unit"]
            if clean_text(row.get(key))
        }
        reference = unique_list(
            [
                clean_text(row.get("factorSources")),
                clean_text(row.get("factorProvider")),
                clean_text(row.get("fileId")),
            ]
        )
        cards.append(
            {
                "evidence_id": f"national_evidence_{source_id}" if source_id else f"national_evidence_{len(cards) + 1}",
                "source_id": source_id,
                "source": "国家温室气体排放因子数据库",
                "title": clean_text(row.get("name")) or clean_text(row.get("ghgCode")) or "国家因子库证据卡片",
                "text": "；".join([part for part in text_parts if part]) or clean_text(row.get("value")) or "",
                "formula": clean_text(row.get("formula")),
                "updated_at": clean_text(row.get("updateTime")),
                "applicable_conditions": applicable_conditions,
                "reference": reference,
            }
        )
    return cards


def build_ipcc_evidence(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cards = []
    for row in data:
        source_id = clean_text(row.get("因子编号"))
        applicable_conditions = {
            key: clean_text(row.get(key))
            for key in ["参数类型", "技术或实践", "参数或条件", "区域或区域条件", "减排或控制技术", "气体"]
            if clean_text(row.get(key))
        }
        reference = unique_list(
            [
                clean_text(row.get("技术参考")),
                clean_text(row.get("数据来源")),
                clean_text(row.get("数据提供方")),
                clean_text(row.get("IPCC工作表")),
            ]
        )
        cards.append(
            {
                "evidence_id": f"ipcc_evidence_{source_id}" if source_id else f"ipcc_evidence_{len(cards) + 1}",
                "source_id": source_id,
                "source": "IPCC_EFDB",
                "title": clean_text(row.get("IPCC2006分类")) or "IPCC EFDB 证据卡片",
                "text": "；".join(
                    part for part in [
                        clean_text(row.get("描述")),
                        clean_text(row.get("技术或实践")),
                        clean_text(row.get("参数或条件")),
                    ] if part
                ),
                "formula": clean_text(row.get("公式")),
                "updated_at": None,
                "applicable_conditions": applicable_conditions,
                "reference": reference,
            }
        )
    return cards


def build_entities_from_agrikg(data: Dict[str, Any], entities: EntityRegistry) -> None:
    for item in data.get("entities", []):
        name = clean_text(item.get("name"))
        entity_type = normalize_entity_type(clean_text(item.get("type")))
        description = clean_text(item.get("description"))
        if is_noisy_entity_name(name, description):
            continue
        entities.add(
            name,
            entity_type,
            labels=item.get("labels") or [],
            aliases=[],
            source="AgriKG",
        )

    for rel in data.get("relationships", []):
        if clean_text(rel.get("relation")) != "别名":
            continue
        source = clean_text(rel.get("from"))
        target = clean_text(rel.get("to"))
        if not source or not target or is_noisy_entity_name(source) or is_noisy_entity_name(target):
            continue
        inferred_type = entities.infer_type(target) or entities.infer_type(source) or "概念"
        entities.add(target, inferred_type, aliases=[source], source="AgriKG")
        entities.add(source, inferred_type, aliases=[target], source="AgriKG")


def build_entities_from_ownthink(data: Dict[str, Any], entities: EntityRegistry) -> None:
    graph = data.get("graph", {})
    for item in graph.get("entities", []):
        name = clean_text(item.get("label"))
        entity_type = normalize_entity_type(clean_text(item.get("type")))
        labels = item.get("labels") or []
        carbon_label = clean_text(item.get("carbon_label"))
        description = None
        attrs = item.get("attributes") or {}
        for key in ["描述", "定义", "释义"]:
            description = clean_text(attrs.get(key))
            if description:
                break
        if is_noisy_entity_name(name, description):
            continue
        if entity_type == "概念" and not carbon_label:
            continue
        entities.add(
            name,
            entity_type,
            labels=unique_list([normalize_label(x) for x in labels] + ([carbon_label] if carbon_label else [])),
            source="ownthink",
        )
        aliases = []
        for key in ["别称", "别名", "中文名", "中文学名", "外文名", "英文名", "英文名称"]:
            value = clean_text(attrs.get(key))
            if not value:
                continue
            aliases.extend([part.strip() for part in re.split(r"[；;、,/]", value) if clean_alias_text(part.strip())])
        if aliases:
            entities.add(name, entity_type, aliases=aliases[:8], source="ownthink")


def build_triples(
    agrikg_graph: Dict[str, Any],
    agrikg_triples: Dict[str, Any],
    ownthink: Dict[str, Any],
    entities: EntityRegistry,
) -> List[Dict[str, Any]]:
    triples: List[Dict[str, Any]] = []

    for item in agrikg_graph.get("relationships", []):
        subject = clean_text(item.get("from"))
        predicate = normalize_predicate(item.get("relation"))
        obj = clean_text(item.get("to"))
        if not subject or not predicate or not obj:
            continue
        if predicate not in {"别名"}:
            continue
        triples.append(
            {
                "subject": subject,
                "predicate": predicate,
                "object": obj,
                "subject_type": entities.infer_type(subject) or "概念",
                "object_type": entities.infer_type(obj) or "概念",
                "source": "AgriKG",
            }
        )

    for item in agrikg_triples.get("triples", []):
        subject = clean_text(item.get("subject"))
        predicate = normalize_predicate(item.get("predicate"))
        obj = clean_text(item.get("object"))
        if not subject or not predicate or not obj:
            continue
        if item.get("predicate") == "rdf:type" and obj.startswith("agri-carbon:"):
            obj = obj.split(":", 1)[1]
        if predicate not in {"类型", "碳角色", "描述", "别名"}:
            continue
        if len(subject) > 40 or len(obj) > 80:
            continue
        triples.append(
            {
                "subject": subject,
                "predicate": predicate,
                "object": obj,
                "subject_type": entities.infer_type(subject) or "概念",
                "object_type": (
                    "标签" if predicate == "碳角色" else
                    "类型" if predicate == "类型" else
                    entities.infer_type(obj) or "概念"
                ),
                "source": "AgriKG",
            }
        )

    for item in ownthink.get("graph", {}).get("relationships", []):
        subject = clean_text(item.get("from"))
        predicate = clean_text(item.get("relation"))
        obj = clean_text(item.get("to"))
        if not subject or not predicate or not obj:
            continue
        if predicate not in OWNTHINK_RELATION_WHITELIST:
            continue
        if len(subject) > 40 or len(obj) > 80:
            continue
        if is_noisy_entity_name(subject) or is_noisy_entity_name(obj):
            continue
        triples.append(
            {
                "subject": subject,
                "predicate": predicate,
                "object": obj,
                "subject_type": entities.infer_type(subject) or "概念",
                "object_type": entities.infer_type(obj) or "概念",
                "source": "ownthink",
            }
        )

    for subject, info in CURATED_ROLE_TRIPLES.items():
        triples.append(
            {
                "subject": subject,
                "predicate": "类型",
                "object": info["entity_type"],
                "subject_type": info["entity_type"],
                "object_type": "类型",
                "source": "项目本体规则",
            }
        )
        triples.append(
            {
                "subject": subject,
                "predicate": "碳角色",
                "object": info["role"],
                "subject_type": info["entity_type"],
                "object_type": "标签",
                "source": "项目本体规则",
            }
        )

    return unique_list(triples)


def build_manifest(
    source_files: Dict[str, str],
    entity_index: List[Dict[str, Any]],
    factor_index: List[Dict[str, Any]],
    evidence_cards: List[Dict[str, Any]],
    triple_index: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return {
        "name": "rag_kb",
        "version": "1.0.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_files": source_files,
        "record_counts": {
            "entity_index": len(entity_index),
            "factor_index": len(factor_index),
            "evidence_cards": len(evidence_cards),
            "triple_index": len(triple_index),
        },
        "field_schema_summary": {
            "entity_index": ["canonical_name", "entity_type", "aliases", "labels", "validation_enabled", "sources"],
            "factor_index": ["id", "entity", "entity_type", "scene", "region", "gas", "factor", "unit", "conditions", "source", "source_id", "source_priority"],
            "evidence_cards": ["evidence_id", "source_id", "source", "title", "text", "formula", "updated_at", "applicable_conditions", "reference"],
            "triple_index": ["subject", "predicate", "object", "subject_type", "object_type", "source"],
        },
        "notes": [
            "首版索引优先服务 Agent 问答，不追求知识图谱全量覆盖。",
            "国家因子库与 IPCC EFDB 共同构成 factor_index 主数据源。",
            "AgriKG 与 ownthink 仅作为实体和关系补充，不作为首版主因子来源。",
            "首版允许存在 null 字段，但不伪造值。",
        ],
    }


def dump_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    project_dir = backend_dir.parent
    data_root = backend_dir / "data" / "knowledge_base"
    dataset_root = project_dir.parent / "知识图谱数据集"
    ensure_dir(data_root)

    source_files = {
        "national_factor_table": str(dataset_root / "国家温室气体排放因子数据库" / "农业相关归一化总表.json"),
        "national_factor_detail": str(dataset_root / "国家温室气体排放因子数据库" / "农业相关因子详情.json"),
        "ipcc_efdb": str(dataset_root / "IPCC_EFDB农业农田碳源碳汇数据" / "IPCC_EFDB农业农田碳源碳汇数据.json"),
        "agrikg_graph": str(dataset_root / "Agriculture_KnowledgeGraph-master" / "high_quality_graph_refined.json"),
        "agrikg_triples": str(dataset_root / "Agriculture_KnowledgeGraph-master" / "carbon_triples_refined.json"),
        "ownthink_core": str(dataset_root / "ownthink_v2" / "carbon_knowledge_core_refined.json"),
    }

    national_factor_data = load_json(Path(source_files["national_factor_table"]))
    national_detail_data = load_json(Path(source_files["national_factor_detail"]))
    ipcc_factor_data = load_json(Path(source_files["ipcc_efdb"]))
    agrikg_graph = load_json(Path(source_files["agrikg_graph"]))
    agrikg_triples = load_json(Path(source_files["agrikg_triples"]))
    ownthink_core = load_json(Path(source_files["ownthink_core"]))

    entities = EntityRegistry()
    for item in ENTITY_KEYWORDS:
        entities.add(item["canonical"], item["entity_type"], aliases=item["aliases"], source="项目本体规则")

    factor_index = []
    factor_index.extend(build_from_national_factors(national_factor_data, entities))
    factor_index.extend(build_from_ipcc_factors(ipcc_factor_data, entities))

    build_entities_from_agrikg(agrikg_graph, entities)
    build_entities_from_ownthink(ownthink_core, entities)

    evidence_cards = []
    evidence_cards.extend(build_national_evidence(national_detail_data))
    evidence_cards.extend(build_ipcc_evidence(ipcc_factor_data))

    triple_index = build_triples(agrikg_graph, agrikg_triples, ownthink_core, entities)
    entity_index = entities.build_index()
    manifest = build_manifest(source_files, entity_index, factor_index, evidence_cards, triple_index)

    dump_json(data_root / "rag_kb_entity_index.json", entity_index)
    dump_json(data_root / "rag_kb_factor_index.json", factor_index)
    dump_json(data_root / "rag_kb_evidence_cards.json", evidence_cards)
    dump_json(data_root / "rag_kb_triple_index.json", triple_index)
    dump_json(data_root / "rag_kb_manifest.json", manifest)

    print("rag_kb 首版索引构建完成")
    print(json.dumps(manifest["record_counts"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
