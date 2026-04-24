<template>
  <div class="kg-container">
    <div class="input-panel">
      <h3>知识图谱生成</h3>
      <p class="tip">输入段落文字或上传 Word 文件，点击“生成知识图谱”后生成图谱。</p>

      <textarea
        v-model="textContent"
        rows="4"
        placeholder="请输入农业碳效相关段落内容，例如：秸秆还田可提升土壤有机碳，减少焚烧带来的碳排放。"
      ></textarea>

      <div class="upload-row">
        <input type="file" accept=".doc,.docx" @change="handleFileChange" />
        <span v-if="selectedFile" class="file-name">{{ selectedFile.name }}</span>
      </div>

      <button class="generate-btn" @click="generateGraph" :disabled="loading">
        {{ loading ? '生成中...' : '生成知识图谱' }}
      </button>
    </div>

    <div class="graph-panel">
      <div class="graph-toolbar">
        <button class="icon-btn" @click="refreshGraph">↻</button>
        <button class="icon-btn" @click="downloadGraph">⬇</button>
      </div>
      <div ref="graphChart" class="graph-canvas"></div>
      <div v-if="!graphData.nodes.length && !loading" class="empty-tip">暂无图谱数据，请先输入内容后生成</div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE } from '@/config/api.js'

export default {
  name: 'AgentGraph',
  data() {
    return {
      textContent: '',
      selectedFile: null,
      loading: false,
      chart: null,
      graphData: { nodes: [], links: [] }
    }
  },
  mounted() {
    this.initChart()
  },
  beforeDestroy() {
    if (this.chart) {
      this.chart.dispose()
      this.chart = null
    }
  },
  methods: {
    initChart() {
      this.chart = echarts.init(this.$refs.graphChart)
    },
    handleFileChange(event) {
      this.selectedFile = event.target.files[0]
    },
    async generateGraph() {
      if (!this.textContent.trim() && !this.selectedFile) {
        alert('请先输入段落文字或上传 Word 文件')
        return
      }

      this.loading = true
      try {
        const { data } = await axios.post(`${API_BASE}/api/v1/knowledge/graph/generate`, {
          text: (this.textContent || '').trim(),
          fileName: this.selectedFile ? this.selectedFile.name : ''
        })
        if (data && data.success && data.data) {
          const raw = data.data.nodes || []
          const nodes = raw.map((n) => ({
            ...n,
            symbolSize:
              n.symbolSize != null
                ? n.symbolSize
                : typeof n.value === 'number'
                  ? Math.max(24, n.value)
                  : 32
          }))
          this.graphData = { nodes, links: data.data.links || [] }
        } else {
          alert((data && data.message) || '图谱生成失败')
          this.graphData = { nodes: [], links: [] }
        }
        this.renderChart()
      } catch (e) {
        alert('请求失败，请确认后端服务已启动（默认 8888）')
        this.graphData = { nodes: [], links: [] }
      } finally {
        this.loading = false
      }
    },
    renderChart() {
      if (!this.chart) return
      const option = {
        tooltip: { formatter: p => p.dataType === 'edge' ? `${p.data.source} → ${p.data.target}` : p.data.name },
        series: [{
          type: 'graph',
          layout: 'force',
          data: this.graphData.nodes,
          links: this.graphData.links,
          roam: true,
          label: { show: true, position: 'right' },
          force: { repulsion: 500, edgeLength: [80, 150] },
          itemStyle: { color: p => p.data.category === 0 ? '#2d5a3b' : '#5aa9ff' }
        }]
      }
      this.chart.setOption(option, true)
    },
    refreshGraph() {
      this.renderChart()
    },
    downloadGraph() {
      if (!this.chart) return
      const dataURL = this.chart.getDataURL({ pixelRatio: 2, backgroundColor: '#ffffff' })
      const link = document.createElement('a')
      link.href = dataURL
      link.download = `knowledge-graph-${Date.now()}.png`
      link.click()
    }
  }
}
</script>

<style scoped>
.kg-container {
  display: flex;
  gap: 24px;
  height: 100%;
  background: white;
  border-radius: 20px;
  padding: 20px;
}

.input-panel {
  width: 360px;
  background: #f8faf8;
  border-radius: 16px;
  padding: 20px;
}

.input-panel h3 {
  margin: 0 0 8px;
  color: #2d5a3b;
}

.tip {
  font-size: 12px;
  color: #888;
  margin-bottom: 16px;
}

.input-panel textarea {
  width: 100%;
  padding: 12px;
  border: 1px solid #c8dcc8;
  border-radius: 12px;
  resize: vertical;
}

.upload-row {
  margin: 12px 0;
}

.file-name {
  margin-left: 8px;
  font-size: 12px;
  color: #2d5a3b;
}

.generate-btn {
  width: 100%;
  padding: 10px;
  background: #2d5a3b;
  color: white;
  border: none;
  border-radius: 30px;
  cursor: pointer;
}

.graph-panel {
  flex: 1;
  background: #f8faf8;
  border-radius: 16px;
  overflow: hidden;
  position: relative;
}

.graph-toolbar {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 10;
  display: flex;
  gap: 8px;
}

.icon-btn {
  width: 32px;
  height: 32px;
  background: white;
  border: 1px solid #c8dcc8;
  border-radius: 8px;
  cursor: pointer;
}

.graph-canvas {
  width: 100%;
  height: 100%;
  min-height: 450px;
}

.empty-tip {
  position: absolute;
  bottom: 20px;
  left: 0;
  right: 0;
  text-align: center;
  color: #9aae9a;
}
</style>