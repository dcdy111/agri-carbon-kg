<template>
  <div class="entity-workspace">
    <aside class="workspace-sidebar">
      <div class="sidebar-header">
        <p class="eyebrow">Entity Explorer</p>
        <h2>实体查询中心</h2>
        <p class="sidebar-desc">
          统一查看作物分类、知识事实和碳汇相关节点，快速完成实体检索与结果浏览。
        </p>
      </div>

      <div class="mode-list">
        <button
          v-for="item in queryModes"
          :key="item.key"
          type="button"
          :class="['mode-card', { active: current === item.key }]"
          @click="switchView(item.key)"
        >
          <span class="mode-icon">{{ item.code }}</span>
          <span class="mode-copy">
            <strong>{{ item.title }}</strong>
            <small>{{ item.desc }}</small>
          </span>
        </button>
      </div>

      <div class="sidebar-footnote">
        <div class="metric-chip">
          <span>当前模式</span>
          <strong>{{ currentMeta.short }}</strong>
        </div>
        <div class="metric-chip">
          <span>输出形式</span>
          <strong>表格 + 图谱</strong>
        </div>
      </div>
    </aside>

    <section class="workspace-main">
      <div class="main-header">
        <div>
          <p class="eyebrow">{{ currentMeta.short }}</p>
          <h1>{{ currentMeta.title }}</h1>
          <p>{{ currentMeta.helper }}</p>
        </div>
        <div class="header-tags">
          <span>实体检索</span>
          <span>结构化结果</span>
          <span>ECharts 图谱</span>
        </div>
      </div>

      <div class="content-shell">
        <component :is="currentComponent"></component>
      </div>
    </section>
  </div>
</template>

<script>
export default {
  name: "EntityQuery",
  data() {
    return {
      current: "crops",
      queryModes: [
        {
          key: "crops",
          code: "C",
          short: "分类图谱",
          title: "农作物分类查询",
          desc: "查看作物分类归属与层级关系",
          helper: "适合快速核对作物分类、归属类别和基础信息。"
        },
        {
          key: "knowledge",
          code: "K",
          short: "知识图谱",
          title: "农作物知识查询",
          desc: "查看作物知识事实与补充说明",
          helper: "适合检索作物知识点、属性说明和关联概念。"
        },
        {
          key: "carbon",
          code: "G",
          short: "碳汇图谱",
          title: "碳汇查询",
          desc: "查看碳汇场景与作物语义关系",
          helper: "适合查询碳汇、稻田、种植方式等语义节点关系。"
        }
      ]
    };
  },
  computed: {
    currentMeta() {
      return this.queryModes.find(item => item.key === this.current) || this.queryModes[0];
    },
    currentComponent() {
      if (this.current === "crops") return () => import("./cropsGraph/index.vue");
      if (this.current === "knowledge") return () => import("./knowledgeGraph/index.vue");
      return () => import("./carbonGraph/index.vue");
    }
  },
  methods: {
    switchView(type) {
      this.current = type;
    }
  }
};
</script>

<style scoped>
.entity-workspace {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 20px;
  min-height: calc(100vh - 63px);
  padding: 24px;
  background:
    radial-gradient(circle at top left, rgba(123, 167, 102, 0.14), transparent 26%),
    linear-gradient(180deg, #eef5ee 0%, #e4efe4 100%);
}

.workspace-sidebar,
.content-shell,
.main-header {
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(36, 64, 43, 0.08);
  box-shadow: 0 18px 38px rgba(31, 54, 33, 0.08);
  backdrop-filter: blur(12px);
}

.workspace-sidebar {
  border-radius: 24px;
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.eyebrow {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #5c7861;
  font-weight: 700;
}

.sidebar-header h2,
.main-header h1 {
  margin: 0;
  color: #173121;
  font-weight: 700;
  letter-spacing: 0;
}

.sidebar-header h2 {
  font-size: 25px;
  line-height: 1.2;
}

.sidebar-desc,
.main-header p {
  margin: 10px 0 0;
  color: #617466;
  line-height: 1.7;
  font-size: 13px;
}

.mode-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mode-card {
  width: 100%;
  border: 1px solid rgba(35, 68, 43, 0.08);
  background: linear-gradient(180deg, #f7faf7 0%, #eff5ef 100%);
  border-radius: 16px;
  padding: 14px;
  display: flex;
  align-items: center;
  gap: 12px;
  text-align: left;
  transition: all 0.2s ease;
}

.mode-card:hover {
  transform: translateY(-1px);
  border-color: rgba(48, 96, 62, 0.16);
  box-shadow: 0 12px 24px rgba(37, 67, 44, 0.08);
}

.mode-card.active {
  background: linear-gradient(135deg, #214832 0%, #2d5a3b 100%);
  border-color: transparent;
  box-shadow: 0 18px 28px rgba(33, 72, 50, 0.22);
}

.mode-icon {
  width: 36px;
  height: 36px;
  border-radius: 12px;
  background: rgba(34, 68, 44, 0.09);
  color: #20452f;
  font-size: 14px;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.mode-card.active .mode-icon {
  background: rgba(255, 255, 255, 0.16);
  color: #ffffff;
}

.mode-copy {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.mode-copy strong {
  color: #173121;
  font-size: 14px;
}

.mode-copy small {
  color: #6b7f70;
  font-size: 12px;
  line-height: 1.4;
}

.mode-card.active .mode-copy strong,
.mode-card.active .mode-copy small {
  color: #ffffff;
}

.sidebar-footnote {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.metric-chip {
  border-radius: 14px;
  padding: 12px 14px;
  background: #f3f7f3;
  border: 1px solid rgba(31, 55, 38, 0.08);
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #5d7263;
  font-size: 12px;
}

.metric-chip strong {
  color: #173121;
  font-size: 13px;
}

.workspace-main {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.main-header {
  border-radius: 24px;
  padding: 22px 26px;
  display: flex;
  justify-content: space-between;
  gap: 18px;
  align-items: flex-start;
}

.main-header h1 {
  font-size: 28px;
  line-height: 1.15;
}

.header-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.header-tags span {
  padding: 8px 12px;
  border-radius: 999px;
  background: #edf5ee;
  color: #345241;
  font-size: 12px;
  border: 1px solid rgba(35, 68, 43, 0.08);
}

.content-shell {
  flex: 1;
  min-height: 0;
  border-radius: 24px;
  overflow: hidden;
}

.content-shell :deep(.kg-panel-page),
.content-shell :deep(.relation-container),
.content-shell :deep(.path-container) {
  min-height: 100%;
}

@media (max-width: 1100px) {
  .entity-workspace {
    grid-template-columns: 1fr;
  }

  .main-header {
    flex-direction: column;
  }

  .header-tags {
    justify-content: flex-start;
  }
}
</style>
