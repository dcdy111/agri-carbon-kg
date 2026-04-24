<template>
  <div class="reasoning-chain">
    <div class="chain-header" @click="collapsed = !collapsed">
      <div class="header-left">
        <span class="header-icon">🔗</span>
        <span class="header-title">推理逻辑 & 计算过程</span>
      </div>
      <span class="toggle-icon">{{ collapsed ? '▼' : '▲' }}</span>
    </div>
    
    <div v-show="!collapsed" class="chain-content">
      <!-- 无数据状态 -->
      <div v-if="!chain || chain.length === 0" class="empty-state">
        <span>暂无推理过程</span>
      </div>
      
      <!-- 时间线样式展示推理步骤 -->
      <div v-else class="reasoning-timeline">
        <div v-for="(step, idx) in chain" :key="idx" class="reasoning-step">
          <div class="step-marker">
            <span class="step-number">{{ idx + 1 }}</span>
          </div>
          <div class="step-content">
            <div class="step-text">{{ step }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ReasoningChain',
  props: {
    chain: {
      type: Array,
      default: () => []
    }
  },
  data() {
    return {
      collapsed: false  // 默认展开，方便查看效果
    }
  }
}
</script>

<style scoped>
.reasoning-chain {
  background: #fafbfc;
  border-radius: 12px;
  border: 1px solid #e8ecef;
  overflow: hidden;
  margin-top: 12px;
}

.chain-header {
  background: #f0f5f0;
}

.chain-header:hover {
  background: #eef2f5;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  font-size: 16px;
}

.header-title {
  color: #2d5a3b;
}

.toggle-icon {
  font-size: 12px;
  color: #88929e;
  transition: transform 0.2s;
}

.chain-content {
  padding: 16px;
  border-top: 1px solid #e8ecef;
  max-height: 400px;
  overflow-y: auto;
}

.empty-state {
  text-align: center;
  padding: 24px;
  color: #999;
  font-size: 13px;
}

.reasoning-timeline {
  position: relative;
}

.reasoning-step {
  display: flex;
  gap: 14px;
  margin-bottom: 16px;
}

.reasoning-step:last-child {
  margin-bottom: 0;
}

.step-marker {
  flex-shrink: 0;
}

.step-number {
  background: #2d5a3b;
}

.step-content {
  flex: 1;
  padding-top: 2px;
}

.step-text {
  font-size: 13px;
  line-height: 1.5;
  color: #444;
}

/* 自定义滚动条 */
.chain-content::-webkit-scrollbar {
  width: 4px;
}

.chain-content::-webkit-scrollbar-track {
  background: #e8ecef;
  border-radius: 4px;
}

.chain-content::-webkit-scrollbar-thumb {
  background: #2c7da0;
  border-radius: 4px;
}
</style>