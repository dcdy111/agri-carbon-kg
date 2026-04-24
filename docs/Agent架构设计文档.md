# 碳源碳汇智能对话系统 - Agent 架构设计文档

> 本文档描述系统的 Agent 体系架构设计，代码与文档保持一致。
> 生成时间：2026年4月

---

## 一、系统架构总览

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                         用户输入                            │
│                   （文本消息输入）                            │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              主 Agent - 输入规范化                            │
│         标签映射（constitution/intent/semantic_field）        │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              主 Agent - 意图分类                              │
│          判断「知识问答」或「图上计算」                         │
└─────┬───────────────────────────────────────┬───────────────┘
      │                                       │
      ▼                                       ▼
┌──────────────────┐              ┌──────────────────────────┐
│   子 Agent 1      │              │      子 Agent 2          │
│   知识问答        │              │   图上计算               │
│                  │              │   ┌─────────┬─────────┐   │
│  ┌────────────┐  │              │   │  2a     │  2b     │   │
│  │ 本地知识库 │  │              │   │ 实体抽取│ 算子执行│   │
│  │ (RAG)     │  │              │   └─────────┴─────────┘   │
│  └────────────┘  │              └──────────────────────────┘
│  ┌────────────┐  │
│  │ 联网搜索   │  │（可选，需配置 API Key）
│  └────────────┘  │
└──────┬───────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│              主 Agent - 推理链整合                            │
│          生成结构化推理链 JSON                               │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                      输出层（JSON 格式）                      │
│  { 回答文本 │ 知识图谱 │ 计算结果 │ 推理链 }                │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 核心流程图（Mermaid）

```mermaid
flowchart TB
    subgraph INPUT["输入层"]
        USER["用户输入"]
    end

    subgraph MAIN["主 Agent 层"]
        NORM["输入规范化"]
        CLASSIFY["意图分类"]
        REASON["推理链整合"]
    end

    subgraph QA_PATH["知识问答路径"]
        QA["子 Agent 1\n知识问答"]
        RAG["本地知识库\n(RAG)"]
        SEARCH["联网搜索\n(可选)"]
    end

    subgraph CALC_PATH["图上计算路径"]
        EXT["子 Agent 2a\n实体抽取"]
        OP["子 Agent 2b\n算子执行"]
        REGISTRY["算子注册表\n(10个算子)"]
    end

    subgraph OUTPUT["输出层（JSON）"]
        ANSWER["回答文本"]
        GRAPH["知识图谱"]
        CALC["计算结果"]
        CHAIN["推理链"]
    end

    INPUT --> NORM
    NORM --> CLASSIFY
    CLASSIFY -->|"知识问答"| QA_PATH
    CLASSIFY -->|"图上计算"| CALC_PATH
    
    QA --> RAG
    QA --> SEARCH
    QA --> REASON
    
    EXT --> OP
    OP --> REGISTRY
    OP --> REASON
    
    REASON --> ANSWER
    REASON --> GRAPH
    REASON --> CALC
    REASON --> CHAIN
```

### 1.3 Agent 体系一览表

| Agent | 核心职责 | 输入 | 输出 |
|-------|---------|------|------|
| **主 Agent - 输入规范化** | 标签映射、错别字纠正 | 用户原始输入 | constitution + intent + semantic_field |
| **主 Agent - 意图分类** | 判断知识问答/图上计算 | 规范化后输入 | intent + entities + parameters |
| **子 Agent 1 - 知识问答** | 本地知识库检索 + 联网搜索 | 用户问题 + 上下文 | 结构化 trace |
| **子 Agent 2a - 抽取** | 实体关系 + 参数字典 | 用户输入 + 意图 | entities + relationships + operator_parameters |
| **子 Agent 2b - 算子** | 算子选择 + 执行 | 2a 的参数 | calculation 结果 |
| **主 Agent - 推理链** | 模板化推理链生成 | 所有子 Agent trace | reasoning_chain JSON |

---

## 二、详细 Agent 设计

### 2.1 主 Agent - 输入规范化

**文件位置**：`backend/agents/input_normalizer.py`

**功能说明**：将用户口语化输入映射为系统标准标签，同时做基础错别字纠正。

#### 设计目的

在进入意图分类前，先进行输入规范化：

| 作用 | 说明 |
|------|------|
| **标签标准化** | 将口语转为结构化标签（constitution/intent/semantic_field） |
| **错别字纠正** | 自动纠正用户输入中的错别字 |
| **关键词提取** | 识别核心关键词，用于后续高置信度修正 |
| **兜底机制** | LLM 不可用时，用关键词表保证系统可用 |

#### 标签体系

| 字段 | 可选值 | 说明 |
|------|--------|------|
| `constitution` | `CARBON_SINK` / `CARBON_SOURCE` / `NEUTRAL` / `UNKNOWN` | 对象类型（碳汇/碳源/中性） |
| `intent` | `CALCULATION` / `KNOWLEDGE` / `DEFINITION` / `RECIPE_RECOMMEND` / `GENERAL` | 用户意图 |
| `semantic_field` | `CARBON_SINK` / `CARBON_SOURCE` / `CARBON_EFFICIENCY` / `GENERAL` | 语义域 |

#### constitution 字段详细说明

| 值 | 英文含义 | 中文含义 | 典型关键词 |
|---|---------|---------|-----------|
| `CARBON_SINK` | Carbon Sink | **碳汇** - 吸收并储存CO₂的过程 | 碳汇、吸收、固定碳、光合、生物量 |
| `CARBON_SOURCE` | Carbon Source | **碳源** - 向大气释放CO₂的过程 | 碳源、排放、化肥、燃油、甲烷 |
| `NEUTRAL` | Neutral | **中性** - 碳循环中性的过程 | 灌溉用水 |
| `UNKNOWN` | Unknown | **未知** - 无法判断 | 其他情况 |

#### intent 字段详细说明

| 值 | 英文含义 | 中文含义 | 触发关键词 |
|---|---------|---------|-----------|
| `CALCULATION` | Calculation | **计算** - 需要执行算子计算碳汇/碳排放量 | 算一下、多少吨、计算 |
| `KNOWLEDGE` | Knowledge | **知识问答** - 询问概念、原理等 | 是什么、碳汇是什么 |
| `DEFINITION` | Definition | **定义解释** - 解释专业术语 | 定义、概念 |
| `RECIPE_RECOMMEND` | Recipe/Recommend | **建议推荐** - 如何提高碳汇/减排措施 | 怎么提高、推荐 |
| `GENERAL` | General | **通用对话** - 其他闲聊 | 其他情况 |

#### semantic_field 字段详细说明

| 值 | 英文含义 | 中文含义 | 涉及内容 |
|---|---------|---------|---------|
| `CARBON_SINK` | Carbon Sink | **碳汇领域** | 光合作用、生物量、固碳 |
| `CARBON_SOURCE` | Carbon Source | **碳源领域** | 排放、化肥、燃油 |
| `CARBON_EFFICIENCY` | Carbon Efficiency | **碳效领域** | 效率对比、碳效分析 |
| `GENERAL` | General | **通用** | 无法归类 |

#### 领域反问机制

当 LLM 无法确定用户问题所属领域（置信度低或返回 UNKNOWN）时，系统会主动反问用户：

**反问触发条件**：
- 置信度 < 0.75
- `constitution` 返回 `UNKNOWN`、`GENERAL` 或无法识别
- `semantic_field` 返回 `UNKNOWN`、`GENERAL` 或无法识别

**反问内容**：同时询问 `constitution`（碳属性）和 `semantic_field`（领域）

**反问示例**：

```
我需要确认一下，关于您的问题：

**1. 您的输入属于哪种碳属性？**
- CARBON_SINK: 碳汇 - 吸收并储存CO₂的过程（如：水稻固碳、森林碳汇）
- CARBON_SOURCE: 碳源 - 向大气释放CO₂的过程（如：化肥排放、稻田甲烷）
- NEUTRAL: 中性 - 碳循环中性的过程（如：灌溉用水）

**2. 您的问题属于哪个领域？**
- CARBON_SINK: 碳汇领域 - 光合作用、生物量、固碳
- CARBON_SOURCE: 碳源领域 - 排放、化肥、燃油
- CARBON_EFFICIENCY: 碳效领域 - 效率对比、碳效分析

请分别回复碳属性和领域，例如：碳汇，碳汇领域
```

**返回格式**：

```json
{
  "need_clarification": true,
  "clarification_type": "domain_selection",
  "question": "我需要确认一下，关于您的问题：\n\n**1. 您的输入属于哪种碳属性？**\n- CARBON_SINK: 碳汇...\n- CARBON_SOURCE: 碳源...\n- NEUTRAL: 中性...\n\n**2. 您的问题属于哪个领域？**\n- CARBON_SINK: 碳汇领域...\n- CARBON_SOURCE: 碳源领域...\n- CARBON_EFFICIENCY: 碳效领域...\n\n请分别回复碳属性和领域，例如：碳汇，碳汇领域",
  "confidence": 0.75,
  "reasoning": "置信度过低或字段无法识别，反问用户确认"
}
```

#### 关键词映射规则（兜底机制）

| constitution 关键词 | 对应值 | intent 关键词 | 对应值 | semantic_field 关键词 | 对应值 |
|-------------------|--------|--------------|--------|---------------------|--------|
| 碳汇、吸收、固定碳、光合、生物量 | CARBON_SINK | 算一下、多少吨、计算 | CALCULATION | 碳汇、吸收、固定 | CARBON_SINK |
| 碳源、排放、化肥、燃油、甲烷 | CARBON_SOURCE | 是什么、啥是、定义 | DEFINITION | 碳源、排放、化肥 | CARBON_SOURCE |
| 灌溉 | NEUTRAL | 推荐、怎么种、怎么养 | RECIPE_RECOMMEND | 碳效、效率、对比 | CARBON_EFFICIENCY |
| 其他 | UNKNOWN | 其他 | GENERAL | 其他 | GENERAL |

> **注意**：LLM 优先执行标签映射；当 LLM 不可用时，使用上方关键词表进行兜底匹配。

#### 输入输出示例

**输入**：
```
用户: "我想算一下种5亩水稻一年能固定多少碳？"
```

**输出**：
```json
{
  "original": "我想算一下种5亩水稻一年能固定多少碳？",
  "normalized": "用户咨询5亩水稻的碳汇量计算",
  "constitution": "CARBON_SINK",
  "intent": "CALCULATION",
  "semantic_field": "CARBON_SINK",
  "keywords_extracted": ["水稻", "碳汇", "计算"],
  "confidence": 0.91,
  "mapping_notes": "识别为碳汇计算意图"
}
```

#### 执行流程

```mermaid
flowchart LR
    INPUT["用户口语输入"]
    LLM["LLM 规范化"]
    KEYWORD["关键词兜底"]
    OUTPUT["标准标签"]

    INPUT --> LLM
    LLM -->|"成功"| OUTPUT
    LLM -->|"失败"| KEYWORD
    KEYWORD --> OUTPUT
```

**核心逻辑**：
1. 优先使用 LLM 进行规范化
2. LLM 失败时，使用关键词快速映射兜底
3. 规范化结果的 `confidence` >= 0.75 时，规范化标签会覆盖主 Agent 的分类结果

**intent 与分类的映射关系**：
| 规范化 intent | 映射为 | 说明 |
|---------------|--------|------|
| `CALCULATION` | `图上计算` | 需要执行算子 |
| `KNOWLEDGE` / `DEFINITION` / `RECIPE_RECOMMEND` / `GENERAL` | `知识问答` | 需要回答问题 |

> 当规范化 `confidence` >= 0.75 且 `intent` 不是 `GENERAL` 时，主 Agent 直接采用规范化的意图进行路由。

---

### 2.2 主 Agent - 意图分类

**文件位置**：`backend/agents/agent_config.py` → `classify_intent()`

**功能说明**：判断用户意图是「知识问答」还是「图上计算」。

#### 设计目的

采用 **LLM 分类 + 规范化修正** 的双重机制，原因如下：

| 层级 | 方式 | 优势 | 局限 |
|------|------|------|------|
| 第一层 | LLM 语义理解 | 能理解复杂语义、上下文 | 可能因表述模糊而误判 |
| 第二层 | 规范化关键词 | 关键词直接反映意图，置信度高 | 无法处理复杂表述 |

**修正的意义**：
- 当用户明确说"算一下"、"多少吨"时，关键词直接判定为 `CALCULATION` → `图上计算`
- 避免 LLM 因理解偏差（如误以为是在"询问"计算方法）而分到错误路径
- 关键词驱动的修正比 LLM 推理更可靠、更快

#### 分类决策树

```mermaid
flowchart TD
    A["用户输入"] --> B["LLM 意图分类"]
    B --> C{意图类型}
    C -->|"知识问答"| D["子 Agent 1\n知识问答"]
    C -->|"图上计算"| E["子 Agent 2a\n实体抽取"]
    C -->|"置信度<0.6"| F["默认知识问答"]
    C -->|"规范化修正"| G["使用规范化标签"]
    
    style D fill:#90EE90
    style E fill:#87CEEB
    style F fill:#FFD700
    style G fill:#FFA500
```

#### 返回字段

```json
{
  "intent": "知识问答" | "图上计算",
  "confidence": 0.0-1.0,
  "entities": ["实体列表"],
  "parameters": {"参数名": "参数值"},
  "reasoning": "分类理由"
}
```

#### 修正机制

主 Agent 意图分类后，会根据规范化结果进行修正：

**修正条件**：规范化 `confidence` >= 0.75 且 `intent` 不是 `GENERAL`

**修正逻辑**：
| 规范化 `intent` 值 | 修正后的分类 | 说明 |
|-------------------|-------------|------|
| `CALCULATION` | `图上计算` | 调用子 Agent 2 执行算子 |
| 其他值（`KNOWLEDGE`/`DEFINITION`/等） | `知识问答` | 调用子 Agent 1 回答问题 |

**示例**：
- 规范化识别到"算/多少"关键词 → `intent = CALCULATION` → 修正为 `图上计算`
- 规范化识别到"是什么/概念"关键词 → `intent = KNOWLEDGE` → 修正为 `知识问答`

---

### 2.3 子 Agent 1 - 知识问答

**文件位置**：`backend/agents/qa_subagent.py` → `run_qa_subagent()`

**功能说明**：回答碳汇领域的知识问题，结合本地知识库和联网搜索。

#### 执行流程

```mermaid
flowchart TD
    A["用户问题"] --> B["本体知识图谱检索"]
    B --> C{命中?}
    C -->|"命中"| D["整合答案"]
    C -->|"未命中"| E["联网搜索"]
    E --> D
    D --> F["结构化 trace"]

    style B fill:#87CEEB
    style E fill:#FFA500
    style F fill:#90EE90
```

#### 检索策略

> 本地知识库基于**官方权威数据集**构建的**本体知识图谱**（`CARBON_ONTOLOGY_KB`），涵盖实体类型、关系类型、碳汇系数等结构化知识，作为基础常识库防止模型犯低级错误。

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 实体类型匹配 | 遍历 `entity_types.examples` 匹配作物/土壤/肥料/地区等实体 |
| 2 | 关系类型匹配 | 遍历 `relationship_types` 匹配"施用/种植/吸收/排放"等关系 |
| 3 | 碳汇系数匹配 | 遍历 `carbon_factors` 查找 IPCC/本地化系数（如水稻=0.45 tCO2/吨） |
| 4 | 标准问答匹配 | 遍历 `qa_patterns` 匹配"什么是碳汇/如何提高"等标准问题 |
| 5 | 构建上下文 | 拼接结构化知识作为 LLM prompt |
| 6 | 降级联网搜索 | 均未命中时调用联网搜索补充 |

#### 检索字段说明

| 字段 | 内容示例 |
|------|---------|
| `entity_types` | 作物（水稻/小麦/玉米）、土壤（红壤/黑土）、肥料（氮肥/尿素）等 |
| `relationship_types` | 施用（作物→投入品，碳源）、种植（地区→作物，碳汇）等 |
| `carbon_factors` | IPCC标准系数 + 中国本地化数据（水稻0.45、稻田CH4 0.69） |
| `qa_patterns` | 标准问答模板（什么是碳汇/碳汇计算方法/农业碳排放来源等） |

#### 输出格式（结构化 trace）

```json
{
  "role": "subagent_1_qa",
  "retrieval_rag": "本体知识图谱检索结果（实体/关系/系数等）",
  "retrieval_web": "联网搜索结果",
  "context_docs": "用户上传的关联文档内容（有则为 string）",
  "answer": "最终答复文本",
  "llm_reasoning": "LLM 推理过程",
  "sources": ["来源列表：本地知识库/联网搜索/用户文档"]
}
```

---

### 2.4 子 Agent 2 - 图上计算（拆分为 2a + 2b）

> 根据职责分离原则，将「子 Agent 2」拆分为两个独立 Agent，使职责更加明确。

#### 2.4.1 子 Agent 2a - 实体关系抽取

**文件位置**：`backend/agents/calculation_subagents.py` → `run_extraction_subagent()`
**核心组件**：`backend/agents/tools/entity_extractor.py` → `CarbonGraphExtractor`

**功能说明**：从用户输入中抽取实体、关系和算子参数。

#### 输出格式（本体模式 JSON）

本体模式基于**官方权威数据集**构建的知识图谱结构，用于图上计算和前端可视化。

```json
{
  // ── 实体列表 ──────────────────────────────────────────────
  "entities": [
    {
      "name": "水稻",
      "type": "作物",
      "labels": ["碳汇"],
      "attributes": {}
    },
    {
      "name": "氮肥",
      "type": "投入品",
      "labels": ["碳源"],
      "attributes": {}
    },
    {
      "name": "北碚区",
      "type": "地区",
      "labels": [],
      "attributes": {}
    }
  ],

  // ── 关系列表（带完整语境） ───────────────────────────────
  "relationships": [
    {
      "from": "北碚区",
      "to": "水稻",
      "relation": "种植",
      "context": {
        "时间": "2024-05",
        "地区": "重庆-北碚区",
        "用量": null,
        "单位": null,
        "作物类型": "水稻",
        "关系标签": "碳汇"
      }
    },
    {
      "from": "北碚区",
      "to": "氮肥",
      "relation": "施用",
      "context": {
        "时间": "2024-05",
        "地区": "重庆-北碚区",
        "用量": 15.2,
        "单位": "kg/亩",
        "作物类型": "水稻",
        "关系标签": "碳源"
      }
    }
  ],

  // ── 知识图谱（用于前端可视化） ──────────────────────────
  "knowledge_graph": {
    "nodes": [
      {"id": "n0", "label": "水稻", "type": "作物", "labels": ["碳汇"]},
      {"id": "n1", "label": "氮肥", "type": "投入品", "labels": ["碳源"]},
      {"id": "n2", "label": "北碚区", "type": "地区", "labels": []}
    ],
    "edges": [
      {"id": "e0", "source": "n2", "target": "n0", "relation": "种植", "context": {...}},
      {"id": "e1", "source": "n2", "target": "n1", "relation": "施用", "context": {...}}
    ]
  },

  // ── 算子参数字典（供后续算子调用） ──────────────────────
  "operator_parameters": {
    "crop_type": "水稻",
    "area": 100,
    "area_unit": "亩",
    "fertilizer_type": "氮肥",
    "fertilizer_amount": 15.2,
    "fertilizer_unit": "kg/亩"
  },

  // ── 抽取备注 ────────────────────────────────────────────
  "extraction_notes": "已识别种植关系和施肥关系，地区为北碚区"
}
```

#### 字段含义

| 字段 | 父结构 | 说明 | 示例 |
|------|--------|------|------|
| `name` | entities | 实体名称 | "水稻"、"氮肥" |
| `type` | entities | 实体类型（来自 ontology） | "作物"、"投入品"、"地区" |
| `labels` | entities | 碳汇/碳源标签 | `["碳汇"]`、`["碳源"]` |
| `from` | relationships | 关系起点 | "北碚区" |
| `to` | relationships | 关系终点 | "水稻" |
| `relation` | relationships | 关系类型（来自 ontology） | "种植"、"施用" |
| `context` | relationships | 关系语境（时间/地区/用量等） | 见下方 |
| `id` | nodes/edges | 图谱节点/边的唯一ID | "n0"、"e0" |
| `source` | edges | 边起点节点ID | "n2" |
| `target` | edges | 边终点节点ID | "n0" |

#### context 字段

| 键 | 说明 | 示例 |
|----|------|------|
| `时间` | 操作发生的时间 | "2024-05" |
| `地区` | 地理区域（可多级） | "重庆-北碚区" |
| `用量` | 数量值（没有则 null） | 15.2 |
| `单位` | 数量单位 | "kg/亩" |
| `作物类型` | 关联的作物 | "水稻" |
| `关系标签` | 碳源/碳汇/中性 | "碳源" |

#### 2.4.2 子 Agent 2b - 算子选择与执行

**文件位置**：`backend/agents/calculation_subagents.py` → `run_operator_subagent()`

**功能说明**：根据抽取的参数选择合适算子并执行计算。

#### 设计目的

采用 **LLM 优先 + 规则引擎兜底** 的双层选择机制：

| 层级 | 方式 | 优势 | 触发条件 |
|------|------|------|----------|
| 第一层 | LLM 智能选择 | 理解复杂语义、参数对齐 | 优先尝试 |
| 第二层 | 规则引擎兜底 | 快速可靠、不依赖 LLM | LLM 失败或无法匹配 |

#### 执行流程

```mermaid
flowchart TD
    A["抽取结果 + operator_parameters"] --> B["参数合并"]
    B --> C["合并参数：抽取参数 + 规则回退提取"]
    C --> D["LLM 选择算子"]
    D --> E{成功?}
    E -->|"成功"| F["执行算子"]
    E -->|"失败"| G["规则引擎兜底"]
    G --> F
    F --> H["返回计算结果"]

    style D fill:#87CEEB
    style G fill:#FFA500
    style H fill:#90EE90
```

#### 详细步骤

| 步骤 | 操作 | 说明 | 代码函数 |
|------|------|------|----------|
| 1 | 参数合并 | 将 `operator_parameters`（抽取结果）与规则提取的参数合并 | `extract_calculation_params()` |
| 2 | LLM 选择算子 | 将用户问题+参数发给 LLM，让 LLM 从算子注册表中选择最匹配的算子 | `_llm_pick_operator()` |
| 3 | 规则引擎兜底 | 若 LLM 选择失败（返回空或报错），根据关键词+参数规则选择算子 | `determine_operator()` |
| 4 | 执行算子 | 调用 `registry.execute()` 执行计算 | `OperatorRegistry.execute()` |
| 5 | 返回结果 | 返回计算值、单位、公式、推理过程 | `format_calculation_response()` |

#### LLM 选择算子流程

**Prompt 示例**

```python
prompt = f"""你是碳源碳汇算子调度专家。根据用户问题与已抽取参数，选择一个最匹配的算子。

可选算子（operator_name 必须与下列 name 完全一致）：
{json.dumps(operators, ensure_ascii=False)}

用户原话：
{user_message}

已合并参数（可在 JSON 中增补或修正数值类型）：
{json.dumps(merged_params, ensure_ascii=False)}

只返回 JSON：
{{
  "operator_name": "算子中文名称或空字符串",
  "parameters": {{}},
  "reasoning": "选择理由"
}}"""
```

**流程图**

```
┌─────────────────────────────────────────────────────────┐
│  输入                                                    │
├─────────────────────────────────────────────────────────┤
│  1. 可选算子列表（来自算子注册表）                         │
│     [农作物碳汇计算, 畜牧碳汇计算, 化肥碳排放计算, ...]   │
│                                                          │
│  2. 用户原话                                             │
│     "我家种了10亩水稻，产量5000公斤"                     │
│                                                          │
│  3. 已合并参数                                           │
│     {crop_type: "水稻", area: 0.667, yield_amount: 5000}│
└─────────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────┐
        │   LLM 分析并选择       │
        │                       │
        │ "根据产量参数和水稻    │
        │  类型，应选择农作物   │
        │  碳汇计算算子"         │
        └───────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  输出                                                    │
├─────────────────────────────────────────────────────────┤
│  {                                                      │
│    "operator_name": "农作物碳汇计算",                   │
│    "parameters": {crop_type: "水稻", yield_amount: 5000},│
│    "reasoning": "根据产量参数匹配农作物碳汇计算算子"     │
│  }                                                      │
└─────────────────────────────────────────────────────────┘
```

**成功/失败判定**

| LLM 返回 | 判定结果 |
|----------|----------|
| `"operator_name": "农作物碳汇计算"` | ✅ 成功，执行该算子 |
| `"operator_name": ""` 或字段缺失 | ❌ 失败，触发规则引擎兜底 |
| JSON 解析异常 | ❌ 失败，触发规则引擎兜底 |

**三层选择机制**：

| 层级 | 方式 | 成功时 | 失败时 |
|------|------|--------|--------|
| 第一层 | LLM 智能选择 | 执行算子 | 进入规则引擎 |
| 第二层 | 规则引擎兜底 | 执行算子 | 进入反问用户 |
| 第三层 | 反问用户选择 | 执行用户选择的算子 | - |

#### 规则引擎兜底逻辑

当 LLM 选择失败时，按以下规则依次匹配：

| # | 匹配条件 | 选择算子 |
|---|----------|----------|
| 1 | 有 `crop_type` + `yield_amount` | 农作物碳汇计算 |
| 2 | 有 `livestock_type` + `count` | 畜牧碳汇计算 |
| 3 | 有 `fertilizer_type` | 化肥碳排放计算 |
| 4 | 有 `soil_type` + `area` | 土壤碳排放计算 |
| 5 | 有 `area` + 文本含"灌溉" | 灌溉碳排放计算 |
| 6 | 有 `biomass` 或 `vegetation_type` | 生物量碳汇计算 |
| 7 | 文本含"稻田"或"水稻" | 稻田甲烷排放计算 |
| 8 | 文本含"氮肥"/"N2O"/"氧化亚氮" | 氮肥N2O排放计算 |
| 9 | 文本含"净碳汇" | 净碳汇计算 |
| 10 | 算子名称直接出现在用户输入中 | 直接匹配该算子 |

**兜底代码示例**

```python
def determine_operator(message: str, params: dict, registry: OperatorRegistry) -> str:
    """规则回退：根据参数与关键词选择算子"""
    # 按优先级依次匹配
    if "crop_type" in params and "yield_amount" in params:
        return "农作物碳汇计算"
    if "livestock_type" in params and "count" in params:
        return "畜牧碳汇计算"
    if "fertilizer_type" in params:
        return "化肥碳排放计算"
    if "soil_type" in params and "area" in params:
        return "土壤碳排放计算"

    # 文本关键词匹配
    if "稻田" in message or "水稻" in message:
        return "稻田甲烷排放计算"
    if "氮肥" in message or "N2O" in message:
        return "氮肥N2O排放计算"

    # 遍历算子列表直接匹配名称
    for op in registry.list_operators():
        if op["name"] in message:
            return op["name"]

    return ""  # 匹配失败
```

**兜底流程图**

```
LLM 选择算子
     │
     ▼
┌─────────────┐
│  返回算子名? │──是──→ 执行算子
└─────────────┘
     │否
     ▼
规则引擎匹配
     │
     ▼
┌─────────────┐
│  匹配成功?   │──是──→ 执行算子
└─────────────┘
     │否
     ▼
┌─────────────────────────────────┐
│      反问用户选择算子            │
│  "请从以下计算类型中选择："      │
│  1. 农作物碳汇计算               │
│  2. 畜牧碳汇计算                │
│  3. ...                          │
└─────────────────────────────────┘
```

#### 算子反问机制

当 LLM 选择和规则引擎都无法确定用户需要的算子时，系统会列出所有可用算子供用户选择：

**反问触发条件**：
- LLM 算子选择失败（返回空）
- 规则引擎也无法匹配

**反问示例**：

```
我无法自动确定您需要的计算类型。请从以下计算类型中选择一个：

1. **农作物碳汇计算** - 根据作物产量计算碳汇量
2. **畜牧碳汇计算** - 估算牲畜养殖碳汇
3. **土壤碳排放计算** - 计算土壤相关碳排放
4. **化肥碳排放计算** - 化肥施用的碳排放
5. **灌溉碳排放计算** - 灌溉过程的碳排放
6. **生物量碳汇计算** - 生物量相关的碳汇
7. **稻田甲烷排放计算** - 稻田甲烷排放
8. **氮肥N2O排放计算** - 氮肥氧化亚氮排放
9. **净碳汇计算** - 净碳汇（碳汇减去排放）

请回复对应的计算类型名称。
```

**返回格式**：

```json
{
  "role": "subagent_2b_operator",
  "operator_name": null,
  "need_clarification": true,
  "clarification_type": "operator_selection",
  "question": "我无法自动确定您需要的计算类型。请从以下计算类型中选择...",
  "error": null,
  "operator_reasoning": ""
}
```

#### 参数合并规则

```python
# 1. 从抽取结果获取参数（来自 LLM 结构化抽取）
merged_params = extraction_trace.get("operator_parameters", {})

# 2. 规则回退提取补充参数（从文本中按规则提取）
rule_params = extract_calculation_params(user_message, merged_params)

# 3. 合并：rule_params 补充 merged_params 中缺失的字段
for k, v in rule_params.items():
    merged_params.setdefault(k, v)
```

#### 规则回退提取机制

**为什么需要规则回退？**

LLM 抽取可能遗漏参数（如产量、面积等数值），规则回退作为**保底机制**，确保算子能正常执行。

**提取规则表**

| 参数键 | 识别规则 | 示例输入 | 提取结果 |
|--------|----------|----------|----------|
| `crop_type` | 固定列表匹配 | "水稻、小麦、玉米..." | `"水稻"` |
| `livestock_type` | 固定列表匹配 | "牛、羊、猪、鸡..." | `"牛"` |
| `fertilizer_type` | 固定列表匹配 | "氮肥、尿素、磷肥..." | `"氮肥"` |
| `soil_type` | 固定列表匹配 | "红壤、黄壤、黑土..." | `"红壤"` |
| `area` | 正则匹配 + 单位转换 | "10亩" | `0.667`（自动转公顷） |
| `yield_amount` | 正则匹配 + 单位转换 | "5000公斤" | `5000`（自动转kg） |
| `count` | 正则匹配 | "100头" | `100` |

**自动单位转换**

```python
# 面积转换（统一转为公顷）
if unit == "亩":
    value *= 0.0667        # 1亩 = 0.0667公顷
elif unit == "平方米":
    value *= 0.0001        # 1m² = 0.0001公顷

# 产量转换（统一转为kg）
if unit in ["吨", "公斤", "千克"]:
    value *= 1000          # 都转为kg
```

**合并流程示例**

```
用户输入: "我家种了10亩水稻，产量5000公斤"

┌─────────────────────────────────────────────┐
│ 1. LLM 抽取结果                             │
│    operator_parameters: {                   │
│      "crop_type": "水稻"     ← 抽到        │
│      "yield_amount": null      ← 漏掉      │
│    }                                        │
└─────────────────────────────────────────────┘
                    ↓ 不完整
┌─────────────────────────────────────────────┐
│ 2. 规则回退补充                             │
│    rule_params: {                          │
│      "area": 0.667,        ← 10亩转公顷    │
│      "yield_amount": 5000   ← 5000公斤    │
│    }                                        │
└─────────────────────────────────────────────┘
                    ↓ 合并
┌─────────────────────────────────────────────┐
│ 3. 最终参数                                 │
│    merged_params: {                        │
│      "crop_type": "水稻",                   │
│      "area": 0.667,                         │
│      "yield_amount": 5000,                  │
│    }                                        │
└─────────────────────────────────────────────┘
```

**setdefault 语义**：已有值不覆盖，没有时才添加。这样 LLM 抽取的准确值优先于规则提取。

#### 规则引擎兜底逻辑

| 条件 | 选择算子 |
|------|---------|
| 有 `crop_type` + `yield_amount` | 农作物碳汇计算 |
| 有 `livestock_type` + `count` | 畜牧碳汇计算 |
| 有 `fertilizer_type` | 化肥碳排放计算 |
| 有 `area` + "灌溉" | 灌溉碳排放计算 |
| 包含"稻田"/"水稻" | 稻田甲烷排放计算 |
| 包含"氮肥"/"N2O" | 氮肥N2O排放计算 |
| 包含"净碳汇" | 净碳汇计算 |

#### 输出格式

```json
{
  "role": "subagent_2b_operator",
  "operator_name": "农作物碳汇计算",
  "parameters": {
    "crop_type": "水稻",
    "area": 100,
    "area_unit": "亩",
    "yield_amount": 500.0
  },
  "calculation": {
    "value": 225.0,
    "unit": "tCO2",
    "formula": "碳汇量 = 产量(kg) × 碳汇系数(kgCO2/kg) / 1000",
    "description": "基于水稻产量500kg，IPCC碳汇系数0.45，计算得到碳汇量225tCO2",
    "operator_reasoning": "水稻为西南地区主要作物，碳汇系数0.45来自IPCC 2019标准"
  },
  "operator_reasoning": "根据用户提供的产量参数，匹配农作物碳汇计算算子",
  "error": null
}
```

---

### 2.5 主 Agent - 推理链整合

**文件位置**：`backend/agents/reasoning_chain.py` → `generate_main_reasoning_chain()`

**功能说明**：汇总所有子 Agent 的执行结果，生成结构化推理链。

#### 输出格式

```json
{
  "template": "【用户输入】{input} → 【意图】{intent} → 【子步骤】{sub_steps_summary} → 【结论】{conclusion}",
  "template_values": {
    "user_input": "",
    "intent": "",
    "sub_steps_summary": "",
    "conclusion": ""
  },
  "steps": [
    {"stage": "意图理解", "content": "..."},
    {"stage": "知识/抽取/计算路径", "content": "..."},
    {"stage": "结果整合", "content": "..."}
  ],
  "warnings": [],
  "confidence": 0.0
}
```

---

## 三、工具层设计

### 3.1 工具层一览表

| 工具 | 说明 | 代码位置 |
|------|------|----------|
| **本地知识库** | 结构化 JSON 本体：实体类型、关系标签、碳汇系数、常识规则 | `backend/agents/tools/rag_tool.py` |
| **联网搜索** | 多级降级：Tavily → SerpAP | `backend/agents/tools/search_tool.py` |

### 3.1.1 联网搜索多级降级机制

**降级流程**：

```
用户请求搜索
     │
     ▼
┌─────────────────┐
│ 1. 尝试 Tavily  │──有 API Key → 返回搜索结果
└─────────────────┘
     │无/失败
     ▼
┌─────────────────┐
│ 2. 尝试 SerpAPI │──有 API Key → 返回搜索结果
└─────────────────┘
```

**说明**：

| 层级 | 搜索方式 | 说明 | 优先级 |
|------|----------|------|--------|
| 1 | Tavily | 专业的 AI 搜索 API，支持摘要生成 | 优先 |
| 2 | SerpAPI | Google 搜索 API，结果权威 | 次优先 |

**降级逻辑代码示例**：

```python
def run(self, query: str) -> str:
    # 1. 尝试 Tavily
    tavily_key = os.getenv("TAVILY_API_KEY")
    result = _get_tavily_results(query, tavily_key)
    if result:
        return result

    # 2. 降级到 SerpAPI
    serpapi_key = os.getenv("SERPAPI_API_KEY")
    result = _get_serpapi_results(query, serpapi_key)
    if result:
        return result
```

**为什么需要多级降级？**
1. **成本考虑**：Tavily/SerpAPI 都是付费 API
2. **稳定性**：任何单一 API 都可能不可用，多级降级确保系统始终能响应
3. **速度**：本地知识库无需网络请求，响应更快
| **算子注册表** | 10个碳汇算子管理 | `backend/operators/operator_registry.py` |
| **实体关系提取** | LLM 结构化输出本地模式 JSON | `backend/agents/tools/entity_extractor.py` |

### 3.2 内置算子列表

| 算子名称 | 功能 | 代码位置 |
|----------|------|----------|
| 农作物碳汇计算 | 根据作物产量计算碳汇量 | `backend/operators/carbon_operators.py` |
| 畜牧碳汇计算 | 估算牲畜养殖碳汇 | `backend/operators/carbon_operators.py` |
| 土壤碳排放计算 | 计算土壤相关碳排放 | `backend/operators/carbon_operators.py` |
| 化肥碳排放计算 | 计算化肥使用碳排放 | `backend/operators/carbon_operators.py` |
| 灌溉碳排放计算 | 计算灌溉过程碳排放 | `backend/operators/carbon_operators.py` |
| 生物量碳汇计算 | 计算生物质碳汇 | `backend/operators/carbon_operators.py` |
| 稻田甲烷排放计算 | 计算稻田 CH4 排放 | `backend/operators/carbon_operators.py` |
| 氮肥N2O排放计算 | 计算氮肥氧化亚氮排放 | `backend/operators/carbon_operators.py` |
| 净碳汇计算 | 碳汇减去排放 | `backend/operators/carbon_operators.py` |
| 碳汇当量计算 | 碳汇与其他指标换算 | `backend/operators/carbon_operators.py` |

---

## 四、本地知识库设计

### 4.1 设计理念

> **核心思路**：用结构化 JSON 本体替代向量检索，直接存储实体类型、关系、碳汇系数等常识性知识，无需向量匹配，速度更快、效果更稳定、减少大模型幻觉。

### 4.2 知识库结构（JSON 本体）

**文件位置**：`backend/agents/tools/rag_tool.py`（内置）

```json
{
  "metadata": {
    "name": "碳源碳汇领域本体知识库",
    "version": "1.0"
  },

  "entity_types": {
    "作物": {
      "examples": ["水稻", "小麦", "玉米", "大豆", "棉花", "油菜", "花生", "薯类"],
      "description": "农作物，通过光合作用吸收CO2形成碳汇"
    },
    "土壤类型": {
      "examples": ["红壤", "黄壤", "黑土", "水稻土", "紫色土"],
      "description": "农田土壤，影响碳汇能力"
    },
    "肥料类型": {
      "examples": ["氮肥", "尿素", "磷肥", "钾肥", "复合肥", "有机肥"],
      "description": "农业投入品，氮肥使用会产生N2O排放"
    },
    "碳汇增强措施": {
      "examples": ["秸秆还田", "免耕", "深松", "有机肥施用", "生物炭"],
      "description": "可增加农业碳汇的管理措施"
    }
  },

  "relationship_types": {
    "施用": {"from": "作物/地区", "to": "投入品", "label": "碳源"},
    "种植": {"from": "地区", "to": "作物", "label": "碳汇"},
    "吸收": {"from": "作物", "to": "CO2", "label": "碳汇"},
    "排放": {"from": "水稻种植/畜禽养殖", "to": "CH4/N2O", "label": "碳源"},
    "还田": {"from": "作物秸秆", "to": "土壤", "label": "碳汇"}
  },

  "carbon_factors": {
    "农作物碳汇系数": {
      "水稻": {"factor": 0.45, "unit": "tCO2/吨"},
      "小麦": {"factor": 0.40, "unit": "tCO2/吨"},
      "玉米": {"factor": 0.47, "unit": "tCO2/吨"}
    },
    "排放因子": {
      "稻田CH4": {"factor": 0.69, "unit": "kgCH4/公顷/天"},
      "氮肥N2O": {"factor": 0.01, "unit": "kgN2O-N/kgN"}
    }
  },

  "qa_patterns": {
    "什么是碳汇": "碳汇是指自然界中吸收并储存二氧化碳的过程...",
    "碳汇计算方法": "碳汇计算主要依据IPCC标准方法学..."
  }
}
```

### 4.3 参数校验

通过 `validate_param_against_ontology()` 校验参数合理性：

```python
# 示例
validate_param_against_ontology("crop_type", "水稻")
# → {"valid": True, "warning": None, "suggestion": None}

validate_param_against_ontology("crop_type", "红枣")
# → {"valid": False, "warning": "作物类型 '红枣' 不在已知列表中", "suggestion": "可能是: 水稻, 小麦, 玉米..."}
```

---

## 五、数据库架构

### 5.1 数据库选型

| 数据库 | 用途 | 存储内容 |
|--------|------|---------|
| **MySQL** | 主数据库 | 对话历史、用户信息、会话管理 |
| **Neo4j** | 实体关系 | 复杂关系查询、图谱可视化 |
| **Redis** | 缓存 | 会话缓存、实时数据 |

## 六、输出层设计（JSON 格式）

### 6.1 输出数据结构

每次对话响应包含四个可独立动态加载的模块：

```json
{
  "success": true,
  "data": {
    "response": "回答文本",
    "intent": "知识问答",
    "session_id": "uuid",
    "graph": { "knowledge_graph": {...} },
    "calculation": { "result": {...} },
    "reasoning_chain": { "steps": [...], "template_values": {...} }
  }
}
```

### 6.2 输出层 JSON 格式详解

#### 6.2.1 回答文本（response）

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `response` | string | 最终回答文本 | "水稻的碳汇量约为..." |
| `intent` | string | 意图类型 | "知识问答" / "图上计算" |
| `session_id` | string | 会话 ID | "abc-123-def" |

#### 6.2.2 知识图谱（graph）

```json
{
  "graph": {
    "entities": [
      {
        "id": "n0",
        "name": "水稻",
        "type": "作物",
        "labels": ["碳汇"],
        "attributes": {}
      }
    ],
    "relationships": [
      {
        "from": "北碚区",
        "to": "水稻",
        "relation": "种植",
        "context": {
          "时间": "2024-05",
          "地区": "重庆-北碚区",
          "用量": 100,
          "单位": "亩",
          "作物类型": "水稻",
          "关系标签": "碳汇"
        }
      }
    ],
    "knowledge_graph": {
      "nodes": [
        {"id": "n0", "label": "水稻", "type": "作物", "labels": ["碳汇"]},
        {"id": "n1", "label": "氮肥", "type": "投入品", "labels": ["碳源"]},
        {"id": "n2", "label": "北碚区", "type": "地区", "labels": []}
      ],
      "edges": [
        {"id": "e0", "source": "n2", "target": "n0", "relation": "种植", "context": {...}},
        {"id": "e1", "source": "n2", "target": "n1", "relation": "施用", "context": {...}}
      ]
    }
  }
}
```

**说明**：
- `entities`：实体列表，用于图谱节点展示
- `relationships`：关系列表（含完整语境信息）
- `knowledge_graph`：前端可视化专用结构，包含 nodes 和 edges

#### 6.2.3 计算结果（calculation）

```json
{
  "calculation": {
    "operator": "农作物碳汇计算",
    "result": {
      "value": 225.0,
      "unit": "tCO2",
      "formula": "碳汇量 = 产量(kg) × 碳汇系数(kgCO2/kg) / 1000",
      "description": "基于水稻产量500kg，IPCC碳汇系数0.45，计算得到碳汇量225tCO2",
      "reasoning": "水稻为西南地区主要作物，碳汇系数0.45来自IPCC 2019标准",
      "tree_equivalent": 10
    },
    "error": null
  }
}
```

**说明**：
- 仅在意图为"图上计算"时有值
- `value`：计算结果数值
- `unit`：单位（tCO2, kgCO2 等）
- `tree_equivalent`：换算为树木吸收量的类比值

#### 6.2.4 推理链（reasoning_chain）

```json
{
  "reasoning_chain": {
    "template": "【用户输入】{input} → 【意图】{intent} → 【子步骤】{sub_steps_summary} → 【结论】{conclusion}",
    "template_values": {
      "user_input": "我想算一下种5亩水稻一年能固定多少碳？",
      "intent": "图上计算",
      "sub_steps_summary": "实体抽取(2a) → 算子执行(2b)",
      "conclusion": "水稻碳汇量约225tCO2"
    },
    "steps": [
      {"stage": "意图理解", "content": "识别为碳汇计算意图（confidence=0.91）"},
      {"stage": "实体抽取", "content": "识别实体：水稻（作物）、5亩（面积）、碳汇量（目标）"},
      {"stage": "算子执行", "content": "农作物碳汇计算算子，参数：crop_type=水稻, area=0.33ha"},
      {"stage": "结果整合", "content": "碳汇量=225tCO2，换算约10棵树一年吸收量"}
    ],
    "warnings": [],
    "confidence": 0.91
  }
}
```

### 6.3 前端动态加载策略

```javascript
// 前端可按需动态加载四个模块
const response = await fetch('/api/chat', {
  method: 'POST',
  body: JSON.stringify({ message: userInput })
});

const { response: text, graph, calculation, reasoning_chain } = response.data;

// 1. 始终显示回答文本
showText(text);

// 2. 如果有图谱数据，渲染知识图谱
if (graph?.knowledge_graph?.nodes?.length) {
  renderKnowledgeGraph(graph.knowledge_graph);
}

// 3. 如果有计算结果，显示计算面板
if (calculation?.result) {
  showCalculationPanel(calculation);
}

// 4. 始终显示推理链（可折叠）
showReasoningChain(reasoning_chain);
```

### 6.4 输出模块对应关系

| 模块 | 触发条件 | 数据来源 | 前端组件 |
|------|----------|----------|----------|
| `response` | 始终 | 所有路径 | ChatMessage |
| `graph` | 图上计算 | 子 Agent 2a 抽取 | KnowledgeGraph |
| `calculation` | 图上计算 | 子 Agent 2b 算子 | CalculationPanel |
| `reasoning_chain` | 始终 | 主 Agent 推理链 | ReasoningChain |

---

## 七、API 接口设计

### 7.1 核心接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 主对话接口（完整 Agent 流程） |
| `/api/chat/history` | GET | 获取对话历史 |
| `/api/chat/operators` | GET | 获取可用算子列表 |
| `/api/chat/calculate` | POST | 直接调用算子计算 |
| `/api/status` | GET | 系统状态检查 |

### 7.2 Chat API 响应结构

```json
{
  "success": true,
  "data": {
    "response": "最终回答文本",
    "intent": "知识问答",
    "session_id": "uuid",
    "graph": {
      "entities": [...],
      "relationships": [...],
      "knowledge_graph": {...}
    },
    "calculation": {
      "operator": "农作物碳汇计算",
      "result": {...}
    },
    "reasoning_chain": {
      "template": "...",
      "steps": [...],
      "template_values": {...}
    },
    "sub_agents": {
      "normalizer": {...},
      "2a_extraction": {...},
      "2b_operator": {...}
    }
  }
}
```

### 7.3 响应字段说明

| 字段 | 路径 | 说明 | 触发条件 |
|------|------|------|----------|
| `response` | data.response | 面向用户的回答文本 | 始终返回 |
| `intent` | data.intent | 意图类型 | 始终返回 |
| `session_id` | data.session_id | 会话标识 | 始终返回 |
| `graph` | data.graph | 知识图谱数据 | 图上计算路径 |
| `calculation` | data.calculation | 计算结果 | 图上计算路径 |
| `reasoning_chain` | data.reasoning_chain | 结构化推理链 | 始终返回 |
| `sub_agents` | data.sub_agents | 子Agent执行详情 | 始终返回（调试用） |

---

## 八、文件结构

### 8.1 当前实现的文件结构

```
backend/
├── agents/
│   ├── __init__.py
│   ├── agent_config.py          # Agent 配置 + 意图分类
│   ├── input_normalizer.py      # 输入规范化 Agent
│   ├── qa_subagent.py           # 子 Agent 1 - 知识问答
│   ├── calculation_subagents.py  # 子 Agent 2a/2b - 抽取+算子
│   ├── reasoning_chain.py       # 主 Agent - 推理链生成
│   └── tools/
│       ├── entity_extractor.py  # 实体关系提取器
│       ├── search_tool.py       # 联网搜索工具（可选）
│       └── rag_tool.py          # 本地知识库（结构化 JSON 本体）
├── operators/
│   ├── __init__.py
│   ├── operator_registry.py     # 算子注册表
│   └── carbon_operators.py      # 10个碳汇算子实现
├── storage/
│   ├── __init__.py
│   ├── mysql_store.py           # MySQL 存储（已实现）
│   ├── mongo_store.py           # MongoDB 存储（已实现）
│   ├── neo4j_store.py           # Neo4j 存储（预留接口）
│   ├── redis_session.py         # Redis 缓存（已实现）
│   └── conversation_service.py  # 对话服务（统一接口）
├── api/
│   ├── __init__.py
│   ├── routes.py                # 路由注册
│   ├── chat.py                  # 对话 API（核心）
│   └── doc_import.py            # 文档导入 API（预留，暂不启用）
├── llm/
│   ├── __init__.py
│   └── qwen_adapter.py          # 通义千问 LLM 适配器
├── config/
│   ├── __init__.py
│   └── settings.py              # 配置管理
├── data/
│   └── knowledge_base/
│       └── ontology.json        # 外部扩展知识库（可选）
├── celery_app.py                # Celery 异步任务
├── app.py                       # Flask 应用入口
└── requirements.txt             # Python 依赖
```

### 8.2 当前支持的功能

| 功能 | 状态 | 说明 |
|------|------|------|
| 文本输入 | ✅ 已支持 | 用户输入文本消息 |
| 联网搜索 | ⏸️ 可选 | 需配置 Tavily/SerpAPI Key |

### 8.3 预留扩展接口

| 模块 | 位置 | 说明 |
|------|------|------|
| Neo4j 图谱 | `storage/neo4j_store.py` | 持久化知识图谱 |

---

## 九、完整数据流

### 8.1 知识问答路径

```mermaid
sequenceDiagram
    participant USER as 用户
    participant NORM as 输入规范化
    participant MAIN as 主Agent
    participant QA as 子Agent1
    participant RAG as 本地知识库
    participant SEARCH as 联网搜索(可选)
    participant REASON as 推理链生成
    participant DB as 数据库

    USER->>NORM: 用户输入
    NORM-->>MAIN: 规范化标签
    MAIN->>QA: 知识问答
    QA->>RAG: RAG检索
    RAG-->>QA: 检索结果
    alt RAG未命中时
        QA->>SEARCH: 联网搜索(可选)
        SEARCH-->>QA: 搜索结果
    end
    QA-->>MAIN: 结构化trace
    MAIN->>REASON: 汇总结果
    REASON->>DB: 落库
    DB-->>USER: 返回回答+推理链
```

### 8.2 图上计算路径

```mermaid
sequenceDiagram
    participant USER as 用户
    participant NORM as 输入规范化
    participant MAIN as 主Agent
    participant EXT as 子Agent2a
    participant OP as 子Agent2b
    participant REG as 算子注册表
    participant REASON as 推理链生成
    participant DB as 数据库

    USER->>NORM: 用户输入
    NORM-->>MAIN: 规范化标签
    MAIN->>EXT: 图上计算
    EXT->>EXT: 实体关系抽取
    EXT->>EXT: 参数字典提取
    EXT-->>OP: 抽取结果
    OP->>REG: 执行算子
    REG-->>OP: 计算结果
    OP-->>MAIN: 算子trace
    MAIN->>REASON: 汇总结果
    REASON->>DB: 落库
    DB-->>USER: 返回计算+图谱+推理链
```

---

