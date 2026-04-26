<template>
  <section class="graph-admin-notice">
    <header class="notice-header">
      <div>
        <p class="eyebrow">Neo4j 图谱模式</p>
        <h2>农作物分类维护已迁移</h2>
      </div>
      <router-link class="action-link" to="/userhome/knowledge/entity">打开前台图谱检索</router-link>
    </header>

    <div class="notice-grid">
      <article class="notice-card">
        <h3>当前数据源</h3>
        <p>该模块不再读写 MySQL `kg_fact / kg_edge` 表，统一改为 Neo4j 图数据库查询。</p>
      </article>
      <article class="notice-card">
        <h3>维护方式</h3>
        <p>如需扩充实体、关系和路径数据，请更新 `graph_portal` 数据集后重新执行导入同步。</p>
      </article>
      <article class="notice-card">
        <h3>使用入口</h3>
        <p>前台“知识服务”中的实体检索、关系检索、路径分析三页已经直接连接 Neo4j。</p>
      </article>
    </div>
  </section>
</template>

<script>
export default {
  name: "AdminKnowledgeNotice",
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
