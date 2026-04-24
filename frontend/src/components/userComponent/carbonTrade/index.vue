<template>
  <div class="trade-page">
    <div class="hero card">
      <h2>农田碳交易</h2>
      <p>
        先估算减排/增汇量，再计算可交易的碳信用与参考收益，
        帮助快速理解“怎么把低碳行为变成可交易价值”。
      </p>
      <a class="link-btn" href="https://www.cets.org.cn/" target="_blank" rel="noopener noreferrer">
        进入全国碳排放权交易系统（CETS）
      </a>
    </div>

    <div class="main-grid">
      <div class="card form-card">
        <h3>农田碳信用估算</h3>

        <label>措施类型</label>
        <select v-model="form.measureType">
          <option value="straw_return">秸秆还田</option>
          <option value="reduced_fertilizer">减量施肥</option>
          <option value="conservation_tillage">保护性耕作</option>
          <option value="water_management">节水灌溉优化</option>
        </select>

        <label>面积（亩）</label>
        <input v-model.number="form.areaMu" type="number" min="0" placeholder="例如：500" />

        <label>实施年限（年）</label>
        <input v-model.number="form.years" type="number" min="1" placeholder="例如：3" />

        <label>碳价参考（元/吨CO₂e）</label>
        <input v-model.number="form.carbonPrice" type="number" min="0" placeholder="例如：80" />

        <button class="calc-btn" @click="calculate">计算可交易规模</button>
      </div>

      <div class="card result-card">
        <h3>估算结果</h3>

        <div v-if="result" class="result-list">
          <p><b>措施：</b>{{ measureNameMap[form.measureType] }}</p>
          <p><b>预计减排/增汇：</b>{{ result.totalCO2e.toFixed(2) }} 吨 CO₂e</p>
          <p><b>可交易碳信用（估算）：</b>{{ result.tradeable.toFixed(2) }} 吨 CO₂e</p>
          <p><b>参考收益：</b>{{ result.revenue.toFixed(2) }} 元</p>
          <p class="tip">注：该页面为教学演示，真实交易需按方法学、监测核证、登记规则执行。</p>
        </div>

        <div v-else class="empty">请先输入参数并点击“计算可交易规模”。</div>
      </div>
    </div>

    <div class="card flow-card">
      <h3>农田碳交易流程</h3>
      <ol>
        <li>确定低碳措施与边界（地块、周期、活动数据）。</li>
        <li>按方法学核算减排/增汇量，形成项目数据。</li>
        <li>第三方核证后登记为可交易碳信用。</li>
        <li>在交易平台完成挂牌、撮合与结算。</li>
      </ol>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'carbonTrade',
  data() {
    return {
      form: {
        measureType: 'straw_return',
        areaMu: 0,
        years: 1,
        carbonPrice: 80
      },
      measureNameMap: {
        straw_return: '秸秆还田',
        reduced_fertilizer: '减量施肥',
        conservation_tillage: '保护性耕作',
        water_management: '节水灌溉优化'
      },
      result: null
    };
  },
  methods: {
    async calculate() {
      try {
        const { data } = await axios.post(
          `${API_BASE}${API_PATHS.PORTAL_CARBON_TRADE_ESTIMATE}`,
          {
            measureType: this.form.measureType,
            areaMu: Number(this.form.areaMu) || 0,
            years: Math.max(1, Number(this.form.years) || 1),
            carbonPrice: Number(this.form.carbonPrice) || 0,
          }
        )
        this.result = {
          totalCO2e: data.totalCO2e,
          tradeable: data.tradeable,
          revenue: data.revenue,
        }
      } catch (e) {
        console.error(e)
        this.result = null
        this.$message.error('估算失败，请检查网络或稍后重试')
      }
    }
  }
};
</script>

<style scoped>
.trade-page {
  padding: 16px 18px;
  background: #fff;
  min-height: calc(100vh - 63px);
  box-sizing: border-box;
}

.card {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
}

.hero h2,
.card h3 {
  margin: 0 0 10px;
  color: #1f4b3a;
}

.link-btn {
  display: inline-block;
  margin-top: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  text-decoration: none;
  background: #2e7d32;
  color: #fff;
}

.main-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.form-card label {
  display: block;
  margin: 8px 0 4px;
  color: #4a4a4a;
}

.form-card input,
.form-card select {
  width: 100%;
  height: 36px;
  border: 1px solid #d9d9d9;
  border-radius: 8px;
  padding: 0 10px;
  box-sizing: border-box;
}

.calc-btn {
  margin-top: 12px;
  border: none;
  background: #2e7d32;
  color: #fff;
  border-radius: 8px;
  height: 36px;
  padding: 0 14px;
  cursor: pointer;
}

.result-list p {
  margin: 8px 0;
}

.tip {
  color: #7a7a7a;
  font-size: 13px;
}

.empty {
  color: #999;
}

.flow-card ol {
  margin: 8px 0 0 18px;
}

.flow-card li {
  margin: 6px 0;
}

@media (max-width: 900px) {
  .main-grid {
    grid-template-columns: 1fr;
  }
}
</style>

