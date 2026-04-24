## Carbon V2 Backend

这是 V2 后端（Spring Boot）目录骨架，用于承接 `系统接口设计_v1.md` 中 `/api/v1/**` 的新接口实现。

### 目录约定

- `src/main/java/com/carbon/v2/api/v1/controller/`：对外 API（只放 `/api/v1/**`）
- `src/main/java/com/carbon/v2/api/v1/dto/`：请求/响应 DTO（含统一 `BaseResponse`）
- `src/main/java/com/carbon/v2/api/v1/service/`：业务服务接口/实现（后续补）
- `src/main/java/com/carbon/v2/api/v1/repository/`：Repository/Mapper（后续补）
- `src/main/java/com/carbon/v2/api/v1/entity/`：实体（后续补）
- `src/main/java/com/carbon/v2/config/`：配置（跨域、鉴权、异常处理等，后续补）
- `src/main/java/com/carbon/v2/common/`：通用工具与常量（后续补）

### 本地启动

```bash
gradle bootRun
```

默认端口：`8888`，健康检查：`GET /api/v1/health`

