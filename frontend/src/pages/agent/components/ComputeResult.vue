<template>
  <div class="compute-result">
    <div class="result-header">📊 计算结果</div>
    <div class="result-value">
      {{ formatValue(result.value) }}
      <span class="unit">{{ result.unit }}</span>
    </div>
    <div class="result-detail" v-if="result.formula">
      <div class="detail-item">
        <span class="detail-label">计算公式：</span>
        <span class="detail-value">{{ result.formula }}</span>
      </div>
      <div class="detail-item" v-if="result.parameters">
        <span class="detail-label">使用参数：</span>
        <span class="detail-value">{{ formatParams(result.parameters) }}</span>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ComputeResult',
  props: {
    result: Object
  },
  methods: {
    formatValue(value) {
      if (typeof value === 'number') return value.toFixed(2)
      return value
    },
    formatParams(params) {
      return Object.entries(params).map(([k, v]) => `${k}: ${v}`).join('，')
    }
  }
}
</script>

<style scoped>
.compute-result {
  margin-top: 12px;
  padding: 12px;
  background: #e8f0e8;
  border-radius: 10px;
  border-left: 3px solid #2d5a3b;
}

.result-header {
  font-weight: bold;
  font-size: 12px;
  color: #2d5a3b;
  margin-bottom: 6px;
}

.result-value {
  font-size: 20px;
  font-weight: bold;
  color: #2d5a3b;
}

.unit {
  font-size: 12px;
  font-weight: normal;
  color: #666;
}

.result-detail {
  margin-top: 8px;
  padding-top: 6px;
  border-top: 1px solid rgba(44,125,160,0.2);
  font-size: 11px;
}

.detail-label {
  color: #666;
}

.detail-value {
  color: #333;
}
</style>