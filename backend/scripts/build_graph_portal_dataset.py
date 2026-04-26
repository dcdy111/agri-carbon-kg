"""
构建前端知识图谱查询专用数据集。

输出目录：
- backend/src/main/resources/graph_portal/portal_entity_dataset.json
- backend/src/main/resources/graph_portal/portal_relation_dataset.json
- backend/src/main/resources/graph_portal/portal_path_dataset.json
- backend/src/main/resources/graph_portal/kg_fact_import.json
- backend/src/main/resources/graph_portal/kg_edge_import.json
- backend/src/main/resources/graph_portal/manifest.json

目标：
1. 一次生成前端实体查询、关系查询、最短路径查询所需结构化数据；
2. 同时生成可导入 kg_fact / kg_edge 的标准化 JSON；
3. 融合本地原始数据与已固化到仓库的官方权威补充清单，不在构建时进行联网抓取。
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


CORE_CROPS = ["水稻", "小麦", "玉米", "大豆", "油菜", "花生", "棉花", "茶叶"]
CORE_GASES = {"CH4", "N2O", "CO2", "甲烷", "二氧化碳", "氧化亚氮"}
OWNTHINK_CORE_ENTITIES = {
    "温室气体", "二氧化碳", "甲烷", "尿素", "氮肥", "碳汇", "碳源", "免耕",
    "土壤有机碳", "水稻", "小麦", "玉米", "大豆", "秸秆还田", "光合作用"
}
AGRIKG_ALIAS_TARGETS = {"大豆", "玉米", "小麦", "棉花", "花生", "油菜", "高粱"}
IPCC_SCENE_NAME_MAP = {
    "3.B.2": "农田",
    "3.C.1.b": "农田秸秆露天焚烧",
    "3.C.3": "尿素施用",
    "3.C.4": "管理土壤直接N2O排放",
    "3.C.5": "管理土壤间接N2O排放",
    "3.C.7": "水稻种植",
}

CROP_CATEGORY_MAP = {
    "谷物类碳汇": ["水稻", "小麦", "玉米"],
    "豆类作物碳汇": ["大豆"],
    "油料作物碳汇": ["油菜", "花生"],
    "纤维作物碳汇": ["棉花"],
    "经济林木碳汇": ["茶叶"],
}

CROP_KNOWLEDGE_TOPIC_MAP = {
    "水稻碳效率": "水稻",
    "小麦碳效率": "小麦",
    "玉米碳效率": "玉米",
    "大豆碳效率": "大豆",
}

KEY_CONCEPTS = ["碳源", "碳汇", "碳效", "CH4", "N2O", "CO2", "土壤有机碳", "低碳农业"]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def clean_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return " ".join(text.split())


def unique_list(items: Iterable[Any]) -> List[Any]:
    result: List[Any] = []
    seen = set()
    for item in items:
        if item is None:
            continue
        key = json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_carbon_knowledge_base(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    # 该文件存在两个未转义双引号，做最小修复后再解析。
    text = text.replace(
        '"subtitle": "农田里的"碳排放"",',
        '"subtitle": "农田里的\\"碳排放\\"",',
    )
    text = text.replace(
        '"subtitle": "为何甲烷让水稻"碳成本"高？",',
        '"subtitle": "为何甲烷让水稻\\"碳成本\\"高？",',
    )
    return json.loads(text)


def normalize_gas_name(value: Any) -> Optional[str]:
    text = clean_text(value)
    if not text:
        return None
    upper = text.upper()
    if "CH4" in upper or "METHANE" in upper or "甲烷" in text:
        return "CH4"
    if "N2O" in upper or "NITROUS OXIDE" in upper or "氧化亚氮" in text:
        return "N2O"
    if "CO2" in upper or "CARBON DIOXIDE" in upper or "二氧化碳" in text:
        return "CO2"
    return text


def is_noisy_name(name: Optional[str]) -> bool:
    text = clean_text(name) or ""
    if not text:
        return True
    if len(text) > 40:
        return True
    noise_keywords = ["期刊", "杂志", "出版社", "研究所", "管理办法", "条例", "许可证", "旅游", "山庄"]
    return any(keyword in text for keyword in noise_keywords)


def find_module(carbon_kb: Dict[str, Any], title: str) -> Optional[Dict[str, Any]]:
    for module in carbon_kb.get("modules", []):
        if clean_text(module.get("title")) == title:
            return module
    return None


def find_topic(topics: Iterable[Dict[str, Any]], title: str) -> Optional[Dict[str, Any]]:
    for topic in topics:
        if clean_text(topic.get("title")) == title:
            return topic
    return None


def summarize_factor(row: Dict[str, Any]) -> str:
    bits = [
        clean_text(row.get("分类名称")),
        clean_text(row.get("气体")),
        clean_text(row.get("描述")),
    ]
    value = clean_text(row.get("数值"))
    unit = clean_text(row.get("单位"))
    if value and unit:
        bits.append(f"典型数值 {value} {unit}")
    region = clean_text(row.get("区域或区域条件"))
    if region:
        bits.append(f"适用条件 {region}")
    return "；".join([bit for bit in bits if bit])


def summarize_national_factor(row: Dict[str, Any]) -> str:
    table_name = clean_text(row.get("表名"))
    factor_key = next((key for key in row.keys() if "因子" in str(key) and "ID" not in str(key)), None)
    factor_value = clean_text(row.get(factor_key)) if factor_key else None
    unit = clean_text(row.get("单位"))
    stage = clean_text(row.get("饲养阶段"))
    provider = clean_text((row.get("详情") or {}).get("factorProvider"))
    details = clean_text((row.get("详情") or {}).get("factorSourcesDetailed"))
    bits = [table_name]
    if stage:
        bits.append(f"适用对象 {stage}")
    if factor_value and unit:
        bits.append(f"典型数值 {factor_value} {unit}")
    if provider:
        bits.append(f"提供方 {provider}")
    if details:
        bits.append(details)
    return "；".join([bit for bit in bits if bit])


def pick_ipcc_samples(ipcc_rows: List[Dict[str, Any]]) -> Dict[Tuple[str, str], Dict[str, Any]]:
    samples: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in ipcc_rows:
        code = clean_text(row.get("抓取分类代码"))
        scene = IPCC_SCENE_NAME_MAP.get(code or "", clean_text(row.get("抓取分类中文名")) or clean_text(row.get("IPCC2006分类")))
        gas = normalize_gas_name(row.get("气体"))
        if not scene or not gas:
            continue
        key = (scene, gas)
        if key not in samples:
            samples[key] = row
    return samples


def pick_national_samples(national_rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    samples: Dict[str, Dict[str, Any]] = {}
    patterns = {
        "奶牛_CH4": ["动物肠道发酵-甲烷排放因子-奶牛"],
        "肉牛_CH4": ["动物肠道发酵-甲烷排放因子-肉牛"],
        "水牛_CH4": ["动物肠道发酵-甲烷排放因子-水牛"],
        "猪_CH4": ["动物肠道发酵-甲烷排放因子-猪"],
        "山羊_CH4": ["动物肠道发酵-甲烷排放因子-山羊"],
        "绵羊_CH4": ["动物肠道发酵-甲烷排放因子-绵羊"],
        "氮肥_N2O": ["农用地", "氧化亚氮"],
        "尿素_CO2": ["尿素", "二氧化碳"],
    }
    for key, keywords in patterns.items():
        for row in national_rows:
            table_name = clean_text(row.get("表名")) or ""
            if all(keyword in table_name for keyword in keywords):
                samples[key] = row
                break
    return samples


def build_entity_domain_rows(carbon_kb: Dict[str, Any], ipcc_samples: Dict[Tuple[str, str], Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    datasets: Dict[str, List[Dict[str, Any]]] = {
        "crops": [],
        "knowledge": [],
        "carbon": [],
    }

    # crops：作物分类与作物碳汇定位
    sink_module = find_module(carbon_kb, "碳汇篇") or {}
    crop_sink_topic = find_topic(sink_module.get("topics", []), "作物碳汇") or {}
    crop_children = crop_sink_topic.get("children", [])
    for child in crop_children:
        group_title = clean_text(child.get("title"))
        summary = clean_text(child.get("summary"))
        if not group_title or not summary:
            continue
        for group_name, crops in CROP_CATEGORY_MAP.items():
            if group_title == group_name:
                for crop in crops:
                    datasets["crops"].append(
                        {
                            "domain": "crops",
                            "cname": crop,
                            "rship": "属于",
                            "pname": group_title.replace("碳汇", ""),
                            "property": f"{summary}；来源：carbon-knowledge-base-v2.json",
                            "source": "carbon-knowledge-base-v2.json",
                        }
                    )

    # knowledge：作物科普、碳效、概念定义
    efficiency_module = find_module(carbon_kb, "碳效篇") or {}
    crop_eff_topic = find_topic(efficiency_module.get("topics", []), "作物碳效率") or {}
    for child in crop_eff_topic.get("children", []):
        title = clean_text(child.get("title"))
        summary = clean_text(child.get("summary"))
        crop = CROP_KNOWLEDGE_TOPIC_MAP.get(title or "")
        if crop and summary:
            datasets["knowledge"].append(
                {
                    "domain": "knowledge",
                    "cname": crop,
                    "rship": "碳效率",
                    "pname": title,
                    "property": f"{summary}；来源：carbon-knowledge-base-v2.json",
                    "source": "carbon-knowledge-base-v2.json",
                }
            )

    intro_module = find_module(carbon_kb, "认知入门") or {}
    for topic in intro_module.get("topics", []):
        title = clean_text(topic.get("title"))
        summary = clean_text(topic.get("summary"))
        definition = clean_text((topic.get("content") or {}).get("definition"))
        if not title or not (summary or definition):
            continue
        concept = title.replace("什么是", "").replace("？", "").strip()
        if concept in {"碳源", "碳汇", "碳效"}:
            datasets["knowledge"].append(
                {
                    "domain": "knowledge",
                    "cname": concept,
                    "rship": "定义",
                    "pname": "农业概念",
                    "property": f"{definition or summary}；来源：carbon-knowledge-base-v2.json",
                    "source": "carbon-knowledge-base-v2.json",
                }
            )

    # carbon：碳排放、碳汇、措施、IPCC 场景
    carbon_rows = [
        ("水稻种植", "产生", "CH4", "IPCC 水稻种植场景的核心温室气体为甲烷。"),
        ("农田秸秆露天焚烧", "产生", "CO2", "秸秆露天焚烧是农田碳排放的重要来源。"),
        ("农田秸秆露天焚烧", "产生", "CH4", "农田秸秆露天焚烧会产生甲烷排放。"),
        ("农田秸秆露天焚烧", "产生", "N2O", "农田秸秆露天焚烧会产生氧化亚氮排放。"),
        ("管理土壤直接N2O排放", "产生", "N2O", "管理土壤直接排放是农业氧化亚氮排放核心来源。"),
        ("管理土壤间接N2O排放", "产生", "N2O", "管理土壤间接排放同样会形成 N2O 排放。"),
        ("尿素施用", "产生", "CO2", "尿素施用对应二氧化碳排放过程。"),
        ("秸秆还田", "促进", "土壤有机碳", "秸秆还田是提升土壤碳汇的重要途径。"),
        ("有机肥施用", "促进", "土壤有机碳", "有机肥施用可显著提升土壤碳汇。"),
        ("免耕/少耕技术", "促进", "土壤碳汇", "减少土壤扰动可增加土壤碳汇。"),
        ("间歇灌溉", "减少", "CH4", "不同灌溉方式显著影响稻田甲烷排放。"),
        ("大豆", "减少", "氮肥需求", "豆科作物的共生固氮减少氮肥需求，间接减排。"),
        ("作物光合作用", "形成", "碳汇", "作物通过光合作用吸收并固定 CO2。"),
    ]
    for cname, rship, pname, desc in carbon_rows:
        property_text = desc
        sample = None
        if cname in {"水稻种植", "农田秸秆露天焚烧", "管理土壤直接N2O排放", "管理土壤间接N2O排放", "尿素施用"}:
            sample = ipcc_samples.get((cname, pname))
        if sample:
            property_text = f"{desc}；{summarize_factor(sample)}；来源：IPCC_EFDB农业农田碳源碳汇数据.json"
            source = "IPCC_EFDB农业农田碳源碳汇数据.json"
        else:
            property_text = f"{desc}；来源：carbon-knowledge-base-v2.json"
            source = "carbon-knowledge-base-v2.json"
        datasets["carbon"].append(
            {
                "domain": "carbon",
                "cname": cname,
                "rship": rship,
                "pname": pname,
                "property": property_text,
                "source": source,
            }
        )

    for domain in datasets:
        datasets[domain] = unique_list(datasets[domain])
    return datasets


def extend_with_ownthink(entity_rows: Dict[str, List[Dict[str, Any]]], ownthink: Dict[str, Any]) -> None:
    entities = {item["label"]: item for item in ownthink.get("graph", {}).get("entities", []) if item.get("label") in OWNTHINK_CORE_ENTITIES}
    for name, entity in entities.items():
        attrs = entity.get("attributes") or {}
        desc = clean_text(attrs.get("描述"))
        entity_type = clean_text(entity.get("type")) or "概念"
        if desc:
            entity_rows["knowledge"].append(
                {
                    "domain": "knowledge",
                    "cname": name,
                    "rship": "定义",
                    "pname": entity_type,
                    "property": f"{desc}；来源：ownthink_v2",
                    "source": "ownthink_v2",
                }
            )
        alias_value = clean_text(attrs.get("别称") or attrs.get("别名") or attrs.get("外文名") or attrs.get("英文名"))
        if alias_value:
            alias = alias_value.split("；")[0].split("、")[0].split(",")[0].strip()
            if alias and len(alias) <= 24 and alias != name:
                entity_rows["knowledge"].append(
                    {
                        "domain": "knowledge",
                        "cname": name,
                        "rship": "别称",
                        "pname": alias,
                        "property": f"{name}的别称/外文名补充；来源：ownthink_v2",
                        "source": "ownthink_v2",
                    }
                )


def extend_with_agrikg(entity_rows: Dict[str, List[Dict[str, Any]]], agrikg: Dict[str, Any]) -> None:
    for rel in agrikg.get("relationships", []):
        source = clean_text(rel.get("from"))
        target = clean_text(rel.get("to"))
        relation = clean_text(rel.get("relation"))
        if not source or not target or not relation:
            continue
        if target not in AGRIKG_ALIAS_TARGETS:
            continue
        if is_noisy_name(source) or is_noisy_name(target) or source == target:
            continue
        mapped_relation = "别名" if relation == "别名" else "属于" if relation == "parent taxon" else relation
        entity_rows["crops"].append(
            {
                "domain": "crops",
                "cname": source,
                "rship": mapped_relation,
                "pname": target,
                "property": f"{source}与{target}的关系来自 AgriKG 精炼子图；来源：Agriculture_KnowledgeGraph-master",
                "source": "Agriculture_KnowledgeGraph-master",
            }
        )


def extend_with_national(entity_rows: Dict[str, List[Dict[str, Any]]], national_samples: Dict[str, Dict[str, Any]]) -> None:
    row_specs = [
        ("奶牛", "对应因子", "甲烷排放因子", "奶牛_CH4"),
        ("肉牛", "对应因子", "甲烷排放因子", "肉牛_CH4"),
        ("水牛", "对应因子", "甲烷排放因子", "水牛_CH4"),
        ("猪", "对应因子", "甲烷排放因子", "猪_CH4"),
        ("山羊", "对应因子", "甲烷排放因子", "山羊_CH4"),
        ("绵羊", "对应因子", "甲烷排放因子", "绵羊_CH4"),
        ("尿素", "关联", "CO2排放", "尿素_CO2"),
        ("氮肥", "关联", "N2O排放", "氮肥_N2O"),
    ]
    for cname, rship, pname, sample_key in row_specs:
        sample = national_samples.get(sample_key)
        if not sample:
            continue
        entity_rows["carbon"].append(
            {
                "domain": "carbon",
                "cname": cname,
                "rship": rship,
                "pname": pname,
                "property": f"{summarize_national_factor(sample)}；来源：国家温室气体排放因子数据库",
                "source": "国家温室气体排放因子数据库",
            }
        )

        if pname == "甲烷排放因子":
            entity_rows["carbon"].append(
                {
                    "domain": "carbon",
                    "cname": cname,
                    "rship": "肠道发酵排放",
                    "pname": "CH4",
                    "property": f"{summarize_national_factor(sample)}；来源：国家温室气体排放因子数据库",
                    "source": "国家温室气体排放因子数据库",
                }
            )


def extend_with_official_curated(entity_rows: Dict[str, List[Dict[str, Any]]], official_rows: List[Dict[str, Any]]) -> None:
    for row in official_rows:
        domain = clean_text(row.get("domain"))
        cname = clean_text(row.get("cname"))
        rship = clean_text(row.get("rship"))
        pname = clean_text(row.get("pname"))
        property_text = clean_text(row.get("property"))
        source = clean_text(row.get("source"))
        if not all([domain, cname, rship, pname, property_text, source]):
            continue
        if domain not in entity_rows:
            continue
        entity_rows[domain].append(
            {
                "domain": domain,
                "cname": cname,
                "rship": rship,
                "pname": pname,
                "property": property_text,
                "source": source,
            }
        )


def build_relation_rows(entity_rows: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for items in entity_rows.values():
        for item in items:
            rows.append(
                {
                    "entity1": item["cname"],
                    "relation": item["rship"],
                    "entity2": item["pname"],
                    "description": item["property"],
                    "domain": item["domain"],
                    "source": item["source"],
                }
            )

    bridge_rows = [
        ("水稻", "种植于", "水稻种植", "水稻相关排放与碳汇分析常通过水稻种植场景展开。", "carbon"),
        ("水稻种植", "发生于", "稻田", "稻田是水稻甲烷排放的重要场景。", "carbon"),
        ("尿素", "作用于", "尿素施用", "尿素是尿素施用排放场景的核心投入品。", "carbon"),
        ("氮肥", "关联", "管理土壤直接N2O排放", "氮肥投入与土壤直接 N2O 排放高度相关。", "carbon"),
        ("奶牛", "产生", "CH4", "奶牛肠道发酵会产生甲烷排放。", "carbon"),
        ("猪", "产生", "CH4", "猪养殖相关甲烷排放可由国家因子库支持。", "carbon"),
        ("山羊", "产生", "CH4", "山羊肠道发酵会产生甲烷排放。", "carbon"),
        ("绵羊", "产生", "CH4", "绵羊肠道发酵会产生甲烷排放。", "carbon"),
        ("免耕", "对应", "免耕/少耕技术", "免耕是保护性耕作和土壤固碳的重要措施。", "carbon"),
        ("甲烷", "对应", "CH4", "甲烷的常用缩写为 CH4。", "knowledge"),
        ("二氧化碳", "对应", "CO2", "二氧化碳的常用缩写为 CO2。", "knowledge"),
        ("CH4", "属于", "碳源", "甲烷是农业碳源的重要温室气体。", "knowledge"),
        ("N2O", "属于", "碳源", "氧化亚氮是农业碳源的重要温室气体。", "knowledge"),
        ("CO2", "属于", "碳源", "二氧化碳是农业碳源的重要温室气体。", "knowledge"),
        ("土壤有机碳", "属于", "土壤碳汇", "土壤有机碳是农田土壤碳汇核心表征。", "knowledge"),
        ("土壤碳汇", "属于", "碳汇", "土壤碳汇是农业碳汇的重要组成部分。", "knowledge"),
        ("谷物类", "属于", "作物", "谷物类是主要粮食作物类型。", "crops"),
        ("豆类作物", "属于", "作物", "豆类作物具有固氮与减排优势。", "crops"),
        ("油料作物", "属于", "作物", "油料作物具备生物量与固碳利用价值。", "crops"),
        ("纤维作物", "属于", "作物", "纤维作物具有工业利用与碳固定特点。", "crops"),
        ("经济林木", "属于", "作物", "多年生经济林木具有长期碳汇优势。", "crops"),
        ("大豆", "具有", "根瘤菌固氮", "大豆通过共生固氮减少化学氮投入。", "knowledge"),
        ("根瘤菌固氮", "减少", "氮肥需求", "生物固氮可以减少化肥依赖。", "carbon"),
        ("氮肥需求", "关联", "管理土壤直接N2O排放", "氮素投入与土壤 N2O 排放高度相关。", "carbon"),
        ("间歇灌溉", "作用于", "水稻种植", "间歇灌溉是稻田甲烷减排关键管理措施。", "carbon"),
        ("秸秆还田", "作用于", "土壤有机碳", "秸秆还田直接作用于土壤有机碳累积。", "carbon"),
        ("有机肥施用", "作用于", "土壤有机碳", "有机肥施用提高土壤有机碳。", "carbon"),
        ("免耕/少耕技术", "作用于", "土壤碳汇", "保护性耕作提升农田固碳。", "carbon"),
        ("作物光合作用", "吸收", "CO2", "作物通过光合作用吸收二氧化碳形成碳汇。", "carbon"),
        ("碳源", "对立于", "碳汇", "碳源与碳汇共同构成农业碳平衡核心概念。", "knowledge"),
        ("碳效", "评估", "碳源", "碳效评估需要同时考虑排放端。", "knowledge"),
        ("碳效", "评估", "碳汇", "碳效评估需要同时考虑固碳端。", "knowledge"),
    ]
    for entity1, relation, entity2, description, domain in bridge_rows:
        rows.append(
            {
                "entity1": entity1,
                "relation": relation,
                "entity2": entity2,
                "description": f"{description}；来源：融合整理",
                "domain": domain,
                "source": "fusion-curated",
            }
        )

    deduped: List[Dict[str, Any]] = []
    seen = set()
    for row in rows:
        key = (row["entity1"], row["relation"], row["entity2"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def infer_entity_type(name: str) -> str:
    if name in CORE_CROPS:
        return "作物"
    if name in {"奶牛", "猪", "山羊", "绵羊"}:
        return "畜禽"
    if name in {"谷物类", "豆类作物", "油料作物", "纤维作物", "经济林木", "作物"}:
        return "作物分类"
    if name in {"CH4", "N2O", "CO2", "甲烷排放因子", "CO2排放", "N2O排放"}:
        return "温室气体"
    if name in {"碳源", "碳汇", "碳效", "土壤碳汇"}:
        return "概念"
    if "土壤" in name:
        return "土壤"
    if name in {"秸秆还田", "有机肥施用", "免耕/少耕技术", "间歇灌溉", "作物光合作用", "根瘤菌固氮"}:
        return "措施"
    if name in {"水稻种植", "农田秸秆露天焚烧", "管理土壤直接N2O排放", "管理土壤间接N2O排放", "尿素施用"}:
        return "排放场景"
    if name in {"稻田"}:
        return "场景"
    return "概念"


def build_path_dataset(relation_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    entity_set = set()
    relation_set = set()
    edges = []
    for row in relation_rows:
        entity_set.add(row["entity1"])
        entity_set.add(row["entity2"])
        relation_set.add(row["relation"])
        edges.append(
            {
                "entity1": row["entity1"],
                "relation": row["relation"],
                "entity2": row["entity2"],
                "source": row["source"],
            }
        )

    return {
        "entityList": sorted(entity_set, key=lambda x: (x not in CORE_CROPS, x)),
        "relationList": sorted(relation_set),
        "edges": edges,
    }


def build_entity_catalog(entity_rows: Dict[str, List[Dict[str, Any]]], relation_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    properties: Dict[str, List[str]] = defaultdict(list)
    domains: Dict[str, set] = defaultdict(set)
    sources: Dict[str, set] = defaultdict(set)
    for items in entity_rows.values():
        for item in items:
            properties[item["cname"]].append(item["property"])
            properties[item["pname"]].append(item["property"])
            domains[item["cname"]].add(item["domain"])
            domains[item["pname"]].add(item["domain"])
            sources[item["cname"]].add(item["source"])
            sources[item["pname"]].add(item["source"])
    for row in relation_rows:
        domains[row["entity1"]].add(row["domain"])
        domains[row["entity2"]].add(row["domain"])
        sources[row["entity1"]].add(row["source"])
        sources[row["entity2"]].add(row["source"])

    entities = []
    for name in sorted(properties.keys() | domains.keys()):
        summary = next((text for text in properties.get(name, []) if text), "")
        entities.append(
            {
                "name": name,
                "type": infer_entity_type(name),
                "domains": sorted(domains.get(name, [])),
                "summary": summary[:220] if summary else "",
                "sources": sorted(sources.get(name, [])),
            }
        )
    return entities


def build_import_payloads(entity_rows: Dict[str, List[Dict[str, Any]]], relation_rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    kg_facts = []
    for domain, items in entity_rows.items():
        for item in items:
            kg_facts.append(
                {
                    "domain": domain,
                    "cname": item["cname"],
                    "rship": item["rship"],
                    "pname": item["pname"],
                    "property": item["property"],
                    "source": item["source"],
                }
            )
    kg_edges = []
    for row in relation_rows:
        kg_edges.append(
            {
                "entity1": row["entity1"],
                "relation": row["relation"],
                "entity2": row["entity2"],
                "source": row["source"],
                "domain": row["domain"],
                "description": row["description"],
            }
        )
    return kg_facts, kg_edges


def build_source_audit(entity_rows: Dict[str, List[Dict[str, Any]]], relation_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    domain_source_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for domain, items in entity_rows.items():
        for item in items:
            domain_source_counts[domain][item["source"]] += 1

    relation_source_counts: Dict[str, int] = defaultdict(int)
    for row in relation_rows:
        relation_source_counts[row["source"]] += 1

    return {
        "entity_domain_sources": {
            domain: dict(sorted(source_counts.items(), key=lambda x: x[0]))
            for domain, source_counts in domain_source_counts.items()
        },
        "relation_sources": dict(sorted(relation_source_counts.items(), key=lambda x: x[0])),
    }


def dump_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    project_dir = backend_dir.parent
    contest_root = project_dir.parent
    output_dir = backend_dir / "src" / "main" / "resources" / "graph_portal"
    ensure_dir(output_dir)

    dataset_root = contest_root / "知识图谱数据集"
    carbon_kb_path = contest_root / "农业数据 新" / "carbon-knowledge-base-v2.json"
    ipcc_kb_path = dataset_root / "IPCC_EFDB农业农田碳源碳汇数据" / "IPCC_EFDB农业农田碳源碳汇数据.json"
    national_kb_path = dataset_root / "国家温室气体排放因子数据库" / "农业相关归一化总表.json"
    agrikg_path = dataset_root / "Agriculture_KnowledgeGraph-master" / "high_quality_graph_refined.json"
    ownthink_path = dataset_root / "ownthink_v2" / "carbon_knowledge_core_refined.json"
    official_curated_path = backend_dir / "scripts" / "graph_portal_official_curated.json"

    carbon_kb = load_carbon_knowledge_base(carbon_kb_path)
    ipcc_rows = load_json(ipcc_kb_path)
    national_rows = load_json(national_kb_path)
    agrikg = load_json(agrikg_path)
    ownthink = load_json(ownthink_path)
    official_curated_rows = load_json(official_curated_path)
    ipcc_samples = pick_ipcc_samples(ipcc_rows)
    national_samples = pick_national_samples(national_rows)

    entity_rows = build_entity_domain_rows(carbon_kb, ipcc_samples)
    extend_with_ownthink(entity_rows, ownthink)
    extend_with_agrikg(entity_rows, agrikg)
    extend_with_national(entity_rows, national_samples)
    extend_with_official_curated(entity_rows, official_curated_rows)
    for domain in entity_rows:
        entity_rows[domain] = unique_list(entity_rows[domain])
    relation_rows = build_relation_rows(entity_rows)
    path_dataset = build_path_dataset(relation_rows)
    entity_catalog = build_entity_catalog(entity_rows, relation_rows)
    kg_facts, kg_edges = build_import_payloads(entity_rows, relation_rows)
    source_audit = build_source_audit(entity_rows, relation_rows)

    entity_dataset = {
        "meta": {
            "name": "portal_entity_dataset",
            "version": "1.0.0",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "description": "前端实体查询专用数据集，按 crops / knowledge / carbon 三域输出。",
        },
        "entities": entity_catalog,
        "domains": entity_rows,
    }

    relation_dataset = {
        "meta": {
            "name": "portal_relation_dataset",
            "version": "1.0.0",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "description": "前端关系查询专用数据集，字段与 relation 页面和 kg_edge 导入相兼容。",
        },
        "entityList": path_dataset["entityList"],
        "relationList": path_dataset["relationList"],
        "rows": relation_rows,
    }

    path_payload = {
        "meta": {
            "name": "portal_path_dataset",
            "version": "1.0.0",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "description": "前端最短路径查询专用数据集，可直接用于后端 BFS 或导入 Neo4j。",
        },
        **path_dataset,
    }

    manifest = {
        "name": "graph_portal_dataset",
        "version": "1.0.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_files": {
            "carbon_knowledge_base": str(carbon_kb_path),
            "ipcc_direct": str(ipcc_kb_path),
            "national_factor_table": str(national_kb_path),
            "agrikg_refined": str(agrikg_path),
            "ownthink_refined": str(ownthink_path),
            "official_curated": str(official_curated_path),
        },
        "record_counts": {
            "entity_catalog": len(entity_catalog),
            "crops_rows": len(entity_rows["crops"]),
            "knowledge_rows": len(entity_rows["knowledge"]),
            "carbon_rows": len(entity_rows["carbon"]),
            "relation_rows": len(relation_rows),
            "path_edges": len(path_dataset["edges"]),
        },
        "notes": [
            "entity 数据集直接对齐前端实体查询页的 cname/rship/pname/property 结构。",
            "relation/path 数据集直接对齐现有 relation / path 页面接口字段。",
            "kg_fact_import / kg_edge_import 可作为后续写入 MySQL 或导入 Neo4j 的中间层文件。",
        ],
    }

    dump_json(output_dir / "portal_entity_dataset.json", entity_dataset)
    dump_json(output_dir / "portal_relation_dataset.json", relation_dataset)
    dump_json(output_dir / "portal_path_dataset.json", path_payload)
    dump_json(output_dir / "kg_fact_import.json", kg_facts)
    dump_json(output_dir / "kg_edge_import.json", kg_edges)
    dump_json(output_dir / "source_audit.json", source_audit)
    dump_json(output_dir / "manifest.json", manifest)

    print("graph_portal 数据集构建完成")
    print(json.dumps(manifest["record_counts"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
