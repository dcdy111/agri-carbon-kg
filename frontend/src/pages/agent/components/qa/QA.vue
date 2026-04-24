<template>
  <div class="qa-container">
    <!-- 左侧提问区 -->
    <div class="ask-panel">
      <h3>农知问答</h3>

      <!-- 输入框 -->
      <textarea
        v-model="question"
        rows="4"
        placeholder="请输入农业相关问题，如‘阜阳市太和县适合种什么’"
      ></textarea>

      <!-- 热门问题（仅在后端返回模板时显示） -->
      <div class="hot-tags" v-if="hotTags.length">
        <span v-for="t in hotTags" :key="t" class="tag" @click="question = t">{{ t }}</span>
      </div>

      <button class="submit-btn" @click="submitQ">提交</button>
    </div>

    <!-- 右侧答案+图谱 -->
    <div class="answer-panel">
      <div v-if="answer" class="answer-card">
        <div class="answer-txt">{{ answer }}</div>
        <button class="copy-btn" @click="copyAns">复制答案</button>
      </div>
      <div v-if="graph" class="graph-card">
        <div ref="qaGraph" style="width: 100%; height: 400px"></div>
      </div>
      <div v-if="!answer && !loading" class="empty">请先提问…</div>
      <div v-if="loading" class="loading">思考中...</div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'AgentQA',
  data() {
    return {
      question: '',
      answer: '',
      graph: null,
      loading: false,
      hotTags: []
    }
  },
  mounted() {
    this.loadHotTags()
  },
  methods: {
    async loadHotTags() {
      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.QA_TEMPLATES}`)
        if (response.data.success && response.data.data) {
          this.hotTags = response.data.data.map(t => t.example).slice(0, 4)
        }
      } catch (error) {
        console.error('加载问题模板失败:', error)
      }
    },
    async submitQ() {
      if (!this.question.trim()) return
      this.loading = true
      this.answer = ''
      this.graph = null

      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.QA_ASK}`, {
          params: { question: this.question }
        })

        if (response.data.success) {
          this.answer = response.data.answer
          if (response.data.relatedEntities && response.data.relatedEntities.length > 0) {
            this.graph = this.buildGraphFromEntities(response.data.relatedEntities)
            this.$nextTick(() => this.drawGraph())
          }
        } else {
          this.answer = response.data.message || '抱歉，无法回答您的问题。'
        }
      } catch (error) {
        console.error('问答请求失败:', error)
        this.answer = '网络错误，请稍后重试。'
      }
      this.loading = false
    },
    drawGraph() {
      const dom = this.$refs.qaGraph
      if (!dom) return
      const myChart = echarts.init(dom)
      const option = {
        backgroundColor: 'transparent',
        tooltip: { formatter: p => p.dataType === 'edge' ? `${p.data.source} → ${p.data.target}` : p.data.name },
        series: [{
          type: 'graph',
          layout: 'force',
          data: this.graph.nodes,
          links: this.graph.links,
          roam: true,
          label: { show: true, position: 'right' },
          force: { repulsion: 500, edgeLength: [80, 150] }
        }]
      }
      myChart.setOption(option)
      this.$once('hook:beforeDestroy', () => myChart.dispose())
    },
    buildGraphFromEntities(entities) {
      if (!entities || entities.length === 0) return null
      const nodeMap = new Map()
      const links = []
      
      const centerEntity = this.extractEntityFromQuestion()
      if (centerEntity) {
        nodeMap.set(centerEntity, { id: centerEntity, name: centerEntity, symbolSize: 40, itemStyle: { color: '#4caf50' } })
      }
      
      entities.forEach(item => {
        const entity = item.entity
        const relation = item.relation
        if (!entity) return
        if (!nodeMap.has(entity)) {
          nodeMap.set(entity, { id: entity, name: entity, symbolSize: 25, itemStyle: { color: '#2196f3' } })
        }
        if (centerEntity) {
          links.push({ source: centerEntity, target: entity, value: relation || '相关' })
        }
      })
      
      return { nodes: Array.from(nodeMap.values()), links }
    },
    extractEntityFromQuestion() {
      const entities = ['水稻', '小麦', '玉米', '大豆', '高粱', '碳汇']
      for (let entity of entities) {
        if (this.question.includes(entity)) return entity
      }
      return null
    },
    copyAns() {
      navigator.clipboard.writeText(this.answer)
      alert('已复制')
    }
  }
}
</script>

<style scoped>
.qa-container {
  display: flex;
  gap: 24px;
  height: 100%;
  background: white;
  border-radius: 20px;
  padding: 20px;
}

.ask-panel {
  width: 340px;
  background: #f8faf8;
  border-radius: 16px;
  padding: 20px;
}

.ask-panel h3 {
  margin: 0 0 16px;
  color: #2d5a3b;
}

.ask-panel textarea {
  width: 100%;
  padding: 12px;
  border: 1px solid #c8dcc8;
  border-radius: 12px;
  resize: vertical;
}

.hot-tags {
  margin-top: 12px;
}

.tag {
  display: inline-block;
  margin: 4px;
  padding: 4px 12px;
  background: #e8f0e8;
  color: #2d5a3b;
  border-radius: 20px;
  font-size: 12px;
  cursor: pointer;
}

.submit-btn {
  margin-top: 16px;
  width: 100%;
  padding: 10px;
  background: #2d5a3b;
  color: white;
  border: none;
  border-radius: 30px;
  cursor: pointer;
}

.answer-panel {
  flex: 1;
  overflow-y: auto;
}

.answer-card {
  background: #f8faf8;
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 20px;
}

.answer-txt {
  line-height: 1.6;
  color: #333;
}

.copy-btn {
  margin-top: 12px;
  background: none;
  border: none;
  color: #2d5a3b;
  cursor: pointer;
}

.graph-card {
  background: #f8faf8;
  border-radius: 16px;
  padding: 16px;
}

.empty, .loading {
  text-align: center;
  padding: 60px;
  color: #9aae9a;
}
</style>