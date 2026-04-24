# 智禾碳枢 (Agri-Carbon-KG)

> 农田碳效分析与可视化系统 — 中国国际大学生创新大赛（2026）

---

## 项目概述

本项目是一个**农业碳汇智能分析平台**，核心功能包括：
- 碳排放预测（基于 CatBoost 模型）
- 碳汇计算与分析
- 知识图谱（Neo4j + MySQL）
- AI 智能问答助手
- 碳交易估算

## 技术栈

| 模块 | 技术 |
|------|------|
| 前端 | Vue 2 + Element UI + ECharts + Axios |
| 后端 | Spring Boot 2.7 + Java 17 + MyBatis |
| 数据库 | MySQL + Neo4j（可选） |
| 构建 | Vue CLI 5 + Gradle |

## 目录结构

```
agri-carbon-kg-V1.0/
├── frontend/               # Vue 2 前端
│   ├── src/
│   │   ├── pages/         # 页面组件（userhome/adminhome）
│   │   ├── components/    # 公共组件
│   │   ├── router/        # 路由配置
│   │   ├── config/        # API 配置
│   │   └── utils/         # 工具函数
│   └── package.json
│
└── backend/                # Spring Boot 后端
    ├── src/main/java/com/carbon/v2/
    │   ├── api/v1/        # Controller / DTO / Response
    │   ├── service/       # 业务逻辑
    │   ├── mapper/        # MyBatis
    │   ├── entity/        # 实体类
    │   └── config/        # 配置
    └── src/main/resources/
        └── db/migration/   # Flyway SQL 脚本
```

## 开发命令

### 前端

```bash
cd frontend
npm install
npm run serve    # 开发模式（localhost:8080）
npm run build    # 生产构建
```

### 后端

```bash
cd backend
./gradlew bootRun    # 启动后端（localhost:8081）
./gradlew build      # 构建
```

## API 设计规范

- 基础路径：`/api/v1/`
- 认证：JWT Bearer Token
- 响应格式：统一 `Result<T>` 包装

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

## 安全要求

- 所有涉及认证的接口必须携带有效 JWT
- 密码必须加密存储
- SQL 注入防护（MyBatis #{}）
- 敏感操作记录日志

## 注意事项

1. **Vue 2 不是 Vue 3** — 不要用 Composition API
2. **后端端口**：`8081`，前端通过代理访问 `/api`
3. **数据库迁移**：使用 Flyway，SQL 文件放在 `backend/src/main/resources/db/migration/`
4. **Neo4j 可选**：默认关闭，仅图谱查询加速时启用
