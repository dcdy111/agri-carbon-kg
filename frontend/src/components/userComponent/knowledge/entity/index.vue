<template>
  <div class="entity-wrapper">
    <!-- 左侧菜单 -->
    <div class="left-menu">
      <div class="menu-header">
        <h3>📋 实体查询</h3>
        <p>选择查询类型</p>
      </div>
      <ul>
        <li 
          :class="{ active: current === 'crops' }"
          @click="switchView('crops')"
        >
          <span class="menu-icon">🌾</span>
          <div class="menu-text">
            <span class="menu-title">农作物分类查询</span>
            <span class="menu-desc">了解农作物分类体系</span>
          </div>
        </li>
        <li 
          :class="{ active: current === 'knowledge' }"
          @click="switchView('knowledge')"
        >
          <span class="menu-icon">📚</span>
          <div class="menu-text">
            <span class="menu-title">农作物知识查询</span>
            <span class="menu-desc">获取作物详细信息</span>
          </div>
        </li>
        <li 
          :class="{ active: current === 'carbon' }"
          @click="switchView('carbon')"
        >
          <span class="menu-icon">🌍</span>
          <div class="menu-text">
            <span class="menu-title">碳汇查询</span>
            <span class="menu-desc">查询碳汇相关数据</span>
          </div>
        </li>
      </ul>
    </div>

    <!-- 右侧内容区 -->
    <div class="right-view">
      <div class="content-card">
        <component :is="currentComponent"></component>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: "EntityQuery",

  data() {
    return {
      current: "crops",
    };
  },

  computed: {
    currentComponent() {
      if (this.current === "crops") {
        return () => import("./cropsGraph/index.vue");
      } else if (this.current === "knowledge") {
        return () => import("./knowledgeGraph/index.vue");
      } else if (this.current === "carbon") {
        return () => import("./carbonGraph/index.vue");
      }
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
.entity-wrapper {
  display: flex;
  height: calc(100vh - 63px);
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  padding: 20px;
  gap: 20px;
}

/* 左侧菜单 */
.left-menu {
  width: 280px;
  background: white;
  border-radius: 24px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  flex-shrink: 0;
}

.menu-header {
  padding: 24px 20px;
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  color: white;
}

.menu-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
  font-weight: 600;
}

.menu-header p {
  margin: 0;
  font-size: 12px;
  opacity: 0.8;
}

.left-menu ul {
  list-style: none;
  padding: 12px;
  margin: 0;
}

.left-menu li {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 6px;
  border-radius: 14px;
}

.menu-icon {
  font-size: 28px;
}

.menu-text {
  flex: 1;
}

.menu-title {
  display: block;
  font-size: 15px;
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
}

.menu-desc {
  display: block;
  font-size: 11px;
  color: #8892a0;
}

/* 激活菜单项 */
.left-menu li.active {
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  box-shadow: 0 4px 12px rgba(45, 90, 59, 0.25);
}

.left-menu li.active .menu-title {
  color: white;
}

.left-menu li.active .menu-desc {
  color: rgba(255, 255, 255, 0.7);
}

/* 悬停效果 */
.left-menu li:hover:not(.active) {
  background: #f0f5f0;
}

/* 右侧内容 */
.right-view {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.content-card {
  background: white;
  border-radius: 24px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* 让子组件填满卡片 */
.right-view :deep(.crops-container),
.right-view :deep(.knowledge-container),
.right-view :deep(.carbon-container) {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
}
</style>