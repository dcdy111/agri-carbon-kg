/**
 * API 统一配置（默认端口见 .env.development）
 *
 * 后端约定：
 * - 规范路径：`/api/v1/...`（与 Spring Controller 一致）
 * - 兼容路径：与旧版 axios 相同的不带前缀路径（如 `/crop/pages`），后端已做双映射
 *
 * 响应格式（勿用 BaseResponse 再包一层；门户接口已按 axios 直接使用 response.data）：
 * - 登录 POST /api/v1/auth/login：BaseResponse，data.user 含 id、account、realname、role(数字 0/1/2)、tier；data.accessToken
 * - 农田 crop：分页 { records, total }；selectId 为对象；delete 为纯文本
 * - crops/carbon/knowledge listByKeyWord：数组 [{ cname, rship, pname, property }]
 * - relation/path：{ success, data }
 * - qa：模板 { success, data:[{example}] }；问答 { success, answer, relatedEntities }
 * - prediction POST /api/v1/prediction/co2-emission：体含中文键；可选 method=ml|catboost 走 CatBoost，否则经验线性；{ success, data:{ co2_emission, province, city, county, unit, prediction_method?, co2_intensity_kg_per_mu? } }
 * - 种植业系数法 POST /api/v1/operators/planting-emission/coefficient：体 { fertilizerKg, pesticideKg, filmKg, dieselKg, sowingAreaHa, irrigationAreaHa }；{ success, emissionKgC, method, coefficients? }
 * - agent：POST /api/v1/agent/chat，体 { question, fileNames }；返回 { type, content, graphData?, reasoningChain? }
 * - 知识图谱生成：POST /api/v1/knowledge/graph/generate，体 { text, fileName? }；返回 { success, data:{ nodes, links } }
 * - 门户聚合 GET /api/v1/portal/welcome-stats | carbon-map | carbon-sink | catalogue-tree | carbon-knowledge
 * - 碳交易演示 POST /api/v1/portal/carbon-trade/estimate，体 { measureType, areaMu, years, carbonPrice }
 * - 管理端（需 Header: Authorization: Bearer <access_token>，且账号 role=ADMIN）：/api/v1/admin/catalogue、kg-facts、users
 *
 * 开发联调：.env.development 中 VUE_APP_API_BASE 留空 + vue.config.js devServer.proxy 转发到 8888，可避免 CORS。
 * 打包预览 dist：.env.production 填完整后端地址，如 http://localhost:8888
 */

/**
 * 解析后端 origin：
 * - 未设置：浏览器当前主机 + :8888（与 .env.development 一致）
 * - 显式 ""：相对路径，请求同源的 /api/v1/...（需网关/Nginx 反代到后端）
 * - http(s)://host:port：直连该后端（生产请勿再写成 /api，避免与 API_PATHS 重复）
 */
function resolveApiBase() {
  const v = process.env.VUE_APP_API_BASE;
  if (v === "") {
    if (typeof window !== "undefined" && window.location && window.location.hostname) {
      return window.location.protocol + "//" + window.location.hostname + ":8888";
    }
    return "http://127.0.0.1:8888";
  }
  if (v != null && String(v).trim() !== "") {
    return String(v).trim().replace(/\/$/, "");
  }
  if (typeof window !== "undefined" && window.location && window.location.hostname) {
    return window.location.protocol + "//" + window.location.hostname + ":8888";
  }
  return "http://localhost:8888";
}

const API_BASE = resolveApiBase();

/** 规范 REST 前缀，新代码优先使用：API_V1 + '/crop/pages' 等 */
const API_V1 = API_BASE + "/api/v1";

export {
  API_BASE,
  API_V1
}

// 路径常量（与后端 Controller 一致；含 /api/v1 规范写法）
export const API_PATHS = {
  AUTH_LOGIN: '/api/v1/auth/login',
  AUTH_REGISTER: '/api/v1/auth/register',
  AUTH_LOGOUT: '/api/v1/auth/logout',
  USER_CHECK: '/api/v1/users/check',
  /** 当前登录用户（需 Bearer access_token），返回 BaseResponse，data 为 Me */
  USER_ME: '/api/v1/users/me',

  CROP_PAGES: '/api/v1/crop/pages',
  CROP_SELECT_ID: '/api/v1/crop/selectId',
  CROP_SAVE: '/api/v1/crop/save',
  /** 与 `${CROP_ITEM}/${cropId}` 配合：PUT 更新、DELETE 删除 */
  CROP_ITEM: '/api/v1/crop',
  CROP_LIKE: '/api/v1/crop/like',

  CROPS_LIST_BY_KEYWORD: '/api/v1/crops/listByKeyWord',
  CARBON_LIST_BY_KEYWORD: '/api/v1/carbon/listByKeyWord',
  KNOWLEDGE_LIST_BY_KEYWORD: '/api/v1/knowledge/listByKeyWord',

  RELATION_GET_ENTITY_LIST: '/api/v1/relation/getEntityList',
  RELATION_GET_RELATION_LIST: '/api/v1/relation/getRelationList',
  RELATION_SEARCH_BY_ENTITY: '/api/v1/relation/searchByEntity',
  RELATION_SEARCH_BY_RELATION: '/api/v1/relation/searchByRelation',

  PATH_GET_ENTITY_LIST: '/api/v1/path/getEntityList',
  PATH_GET_RELATION_LIST: '/api/v1/path/getRelationList',
  PATH_FIND_SHORTEST: '/api/v1/path/findShortestPath',

  QA_TEMPLATES: '/api/v1/qa/getQuestionTemplates',
  QA_ASK: '/api/v1/qa/ask',

  PREDICTION_CO2: '/api/v1/prediction/co2-emission',

  /** 李波(2011) 六源系数法 Et（kg C），业务在后端 */
  OPERATOR_PLANTING_COEFFICIENT: '/api/v1/operators/planting-emission/coefficient',

  AGENT_CHAT: '/api/v1/agent/chat',
  AGENT_HISTORY: '/api/v1/agent/history',
  AGENT_SESSIONS: '/api/v1/agent/sessions',
  AGENT_SESSION_SAVE: '/api/v1/agent/session',
  AGENT_SESSION_DELETE: '/api/v1/agent/session/delete',
  AGENT_OPERATORS: '/api/v1/agent/operators',
  AGENT_CALCULATE: '/api/v1/agent/calculate',
  KNOWLEDGE_GRAPH_GENERATE: '/api/v1/knowledge/graph/generate',

  OPERATOR_RECORDS: '/api/v1/operator-records',

  PORTAL_WELCOME_STATS: '/api/v1/portal/welcome-stats',
  PORTAL_CARBON_MAP: '/api/v1/portal/carbon-map',
  PORTAL_CARBON_SINK: '/api/v1/portal/carbon-sink',
  PORTAL_CATALOGUE_TREE: '/api/v1/portal/catalogue-tree',
  PORTAL_CARBON_KNOWLEDGE: '/api/v1/portal/carbon-knowledge',
  PORTAL_CARBON_TRADE_ESTIMATE: '/api/v1/portal/carbon-trade/estimate',

  ADMIN_CATALOGUE_LIST: '/api/v1/admin/catalogue/list',
  ADMIN_CATALOGUE: '/api/v1/admin/catalogue',
  ADMIN_USERS_LIST: '/api/v1/admin/users/list',
  ADMIN_USERS: '/api/v1/admin/users',

  // 兼容旧路径（等价于上面带 /api/v1 的接口）
  LEGACY_CROP_PAGES: '/crop/pages'
}
