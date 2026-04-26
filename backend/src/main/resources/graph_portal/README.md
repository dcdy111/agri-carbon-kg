# graph_portal 数据集说明

本目录存放“知识服务”前端页面和图数据库导入所需的轻量结构化数据。

## 文件说明

- `portal_entity_dataset.json`
  - 给实体查询页使用
  - `domains.crops / domains.knowledge / domains.carbon` 中每条记录都符合前端当前使用的字段：
    - `cname`
    - `rship`
    - `pname`
    - `property`

- `portal_relation_dataset.json`
  - 给关系查询页使用
  - 包含：
    - `entityList`
    - `relationList`
    - `rows`
  - `rows` 中字段：
    - `entity1`
    - `relation`
    - `entity2`
    - `description`

- `portal_path_dataset.json`
  - 给最短路径查询页使用
  - 包含：
    - `entityList`
    - `relationList`
    - `edges`

- `kg_fact_import.json`
  - 面向 `kg_fact` 表的导入中间文件
  - 字段：
    - `domain`
    - `cname`
    - `rship`
    - `pname`
    - `property`

- `kg_edge_import.json`
  - 面向 `kg_edge` 表或 Neo4j 边导入的中间文件
  - 字段：
    - `entity1`
    - `relation`
    - `entity2`

- `manifest.json`
  - 数据来源、生成时间、记录数统计

## 数据来源

当前版本融合了以下来源：

1. `农业数据 新/carbon-knowledge-base-v2.json`
   - 负责概念定义、作物科普、碳效说明、管理措施解释

2. `知识图谱数据集/IPCC_EFDB农业农田碳源碳汇数据/IPCC_EFDB农业农田碳源碳汇数据.json`
   - 负责农业碳排放/碳汇场景的国际权威因子样本

3. `知识图谱数据集/国家温室气体排放因子数据库/农业相关归一化总表.json`
   - 负责补充国内本土化因子，尤其是畜禽和施肥相关关系

4. `知识图谱数据集/Agriculture_KnowledgeGraph-master/high_quality_graph_refined.json`
   - 负责补充少量安全的作物别名/分类关系

5. `知识图谱数据集/ownthink_v2/carbon_knowledge_core_refined.json`
   - 负责补充核心实体定义、别称和基础说明

## 生成方式

运行脚本：

```powershell
python backend\scripts\build_graph_portal_dataset.py
```

## 当前接入方式

当前项目已改为：

1. `graph_portal` 数据集放在 `backend/src/main/resources/graph_portal`
2. Spring Boot 默认按 `app.neo4j.enabled=true` 启动
   - 优先把 `kg_fact_import.json`
   - `kg_edge_import.json`
   自动导入本地 Neo4j
   - 如需临时关闭图数据库链路，可显式设置 `NEO4J_ENABLED=false`
3. 前端三个页面继续走原有后端接口：
   - 实体查询页走 `KG_FACT`
   - 关系查询 / 最短路径页走 `KG_EDGE`

如果资源目录缺失，后端才会回退到旧的 MySQL `kg_fact / kg_edge`。
