<template>
  <section class="graph-admin-notice">
    <header class="notice-header">
      <div>
        <p class="eyebrow">Neo4j 图谱模式</p>
        <h2>碳汇数据维护已迁移</h2>
      </div>
      <router-link class="action-link" to="/userhome/knowledge/relation">打开关系检索</router-link>
    </header>

    <div class="notice-grid">
      <article class="notice-card">
        <h3>当前数据源</h3>
        <p>碳汇相关图谱数据已从旧表切换到 Neo4j，后台不再提供基于 MySQL 的增删改查页面。</p>
      </article>
      <article class="notice-card">
        <h3>同步入口</h3>
        <p>维护重点放在 `backend/src/main/resources/graph_portal` 下的导入数据和同步脚本。</p>
      </article>
      <article class="notice-card">
        <h3>查询入口</h3>
        <p>用户侧关系检索与路径检索直接读取图数据库，可用于展示碳汇关联实体和推理链路。</p>
      </article>
    </div>
  </section>
</template>

<script>
export default {
  name: "AdminCarbonNotice",
};
</script>

<style scoped>
.graph-admin-notice {
  min-height: calc(100vh - 63px);
  padding: 32px;
  background: linear-gradient(180deg, #f4fbf6 0%, #eef6ff 100%);
}

.notice-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 24px;
}

.eyebrow {
  margin: 0 0 8px;
  color: #2f7d4d;
  font-size: 13px;
  font-weight: 600;
}

h2 {
  margin: 0;
  color: #1f2937;
  font-size: 28px;
}

.action-link {
  padding: 10px 16px;
  border-radius: 10px;
  background: #2f7d4d;
  color: #fff;
  text-decoration: none;
  white-space: nowrap;
}

.notice-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.notice-card {
  padding: 22px;
  border: 1px solid rgba(47, 125, 77, 0.14);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 12px 30px rgba(31, 41, 55, 0.06);
}

.notice-card h3 {
  margin: 0 0 12px;
  color: #111827;
  font-size: 18px;
}

.notice-card p {
  margin: 0;
  color: #4b5563;
  line-height: 1.75;
}

@media (max-width: 960px) {
  .notice-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .notice-grid {
    grid-template-columns: 1fr;
  }
}
</style>
