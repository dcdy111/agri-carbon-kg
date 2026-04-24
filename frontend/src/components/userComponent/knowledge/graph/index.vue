<template>
  <div class="kg-page">
    <div class="main-layout">
      <div class="top-panel card">
        
        <h4 class="panel-title">知识图谱生成</h4>
        <p class="tip">输入段落文字或上传 Word 文件（.doc/.docx），点击“生成知识图谱”后生成图谱。</p>

        <textarea
          v-model="textContent"
          class="text-input"
          placeholder="请输入农业碳效相关段落内容，例如：秸秆还田可提升土壤有机碳，减少焚烧带来的碳排放。"
        ></textarea>

        <div class="action-row">
          <div class="upload-row">
            <input class="file-input" type="file" accept=".doc,.docx" @change="handleFileChange" />
            <span v-if="selectedFile" class="file-name">已选择：{{ selectedFile.name }}</span>
          </div>

          <div class="actions">
            <button class="btn-generate" @click="generateGraph" :disabled="loading">
              {{ loading ? '生成中...' : '生成知识图谱' }}
            </button>
          </div>
        </div>
      </div>

      <div ref="graphPanel" class="bottom-panel card" :class="{ fullscreen: isFullscreen }">
      <div class="panel-header">
        <div>
          <h4 class="panel-title">知识图谱可视化</h4>
        </div>
        <div class="toolbar"></div>
      </div>

      <div class="graph-wrap">
        <div class="graph-top-actions">
          <button class="icon-btn" title="刷新图谱" aria-label="刷新图谱" @click="refreshGraph">↻</button>
          <button class="icon-btn" title="下载图表" aria-label="下载图表" @click="downloadGraphImage">⬇</button>
          <button
            class="icon-btn"
            :title="isFullscreen ? '退出全屏' : '全屏展示'"
            :aria-label="isFullscreen ? '退出全屏' : '全屏展示'"
            @click="toggleFullscreen"
          >
            {{ isFullscreen ? '⤡' : '⤢' }}
          </button>
        </div>
        <div ref="graphChart" class="graph-canvas"></div>
      </div>

      <div v-if="!graphData.nodes.length" class="empty-tip">暂无图谱数据，请先在上方输入内容或上传文件后生成。</div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE } from '@/config/api.js'

export default {
  name: 'KnowledgeGraphGenerate',
  data() {
    return {
      textContent: '',
      selectedFile: null,
      loading: false,
      chart: null,
      isFullscreen: false,
      graphData: {
        nodes: [],
        links: []
      }
    };
  },
  mounted() {
    this.initChart();
    document.addEventListener('fullscreenchange', this.handleFullscreenChange);
  },
  beforeDestroy() {
    window.removeEventListener('resize', this.handleResize);
    document.removeEventListener('fullscreenchange', this.handleFullscreenChange);
    if (this.chart) {
      this.chart.dispose();
      this.chart = null;
    }
  },
  methods: {
    initChart() {
      this.chart = echarts.init(this.$refs.graphChart);
      this.renderChart();
      window.addEventListener('resize', this.handleResize);
    },
    handleResize() {
      if (this.chart) this.chart.resize();
    },
    handleFullscreenChange() {
      this.isFullscreen = !!document.fullscreenElement;
      this.$nextTick(() => this.handleResize());
    },
    handleFileChange(event) {
      const file = event.target.files[0];
      this.selectedFile = file || null;
    },
    async generateGraph() {
      if (!this.textContent.trim() && !this.selectedFile) {
        this.$message && this.$message.warning('请先输入段落文字或上传 Word 文件');
        return;
      }

      this.loading = true;
      try {
        const { data } = await axios.post(`${API_BASE}/api/v1/knowledge/graph/generate`, {
          text: (this.textContent || '').trim(),
          fileName: this.selectedFile ? this.selectedFile.name : ''
        });
        if (data && data.success && data.data) {
          this.graphData = {
            nodes: data.data.nodes || [],
            links: data.data.links || []
          };
        } else {
          this.$message && this.$message.error((data && data.message) || '图谱生成失败');
          this.graphData = { nodes: [], links: [] };
        }
        this.renderChart();
      } catch (e) {
        this.$message && this.$message.error('请求失败，请确认后端服务已启动（默认 8888）');
        this.graphData = { nodes: [], links: [] };
      } finally {
        this.loading = false;
      }
    },
    refreshGraph() {
      if (!this.graphData.nodes.length) {
        this.$message && this.$message.warning('请先在上方生成图谱');
        return;
      }
      this.renderChart();
      this.$message && this.$message.success('图谱已刷新');
    },
    downloadGraphImage() {
      if (!this.chart) return;
      const dataURL = this.chart.getDataURL({ pixelRatio: 2, backgroundColor: '#ffffff' });
      const link = document.createElement('a');
      link.href = dataURL;
      link.download = `knowledge-graph-${Date.now()}.png`;
      link.click();
    },
    async toggleFullscreen() {
      const panel = this.$refs.graphPanel;
      if (!panel) return;

      if (!document.fullscreenElement) {
        if (panel.requestFullscreen) {
          await panel.requestFullscreen();
        }
      } else if (document.exitFullscreen) {
        await document.exitFullscreen();
      }
      this.handleResize();
    },
    renderChart() {
      if (!this.chart) return;

      const option = {
        backgroundColor: '#ffffff',
        animationDuration: 700,
        animationEasingUpdate: 'quarticInOut',
        tooltip: {
          backgroundColor: 'rgba(29, 43, 58, 0.95)',
          borderWidth: 0,
          textStyle: { color: '#fff' },
          formatter: params => {
            if (params.dataType === 'edge') {
              return `${params.data.source} → ${params.data.target}<br/>关系：${params.data.name || '关联'}`;
            }
            return `实体：${params.data.name}`;
          }
        },
        series: [
          {
            type: 'graph',
            layout: 'force',
            roam: true,
            draggable: true,
            focusNodeAdjacency: true,
            emphasis: {
              focus: 'adjacency',
              lineStyle: { width: 2.2 }
            },
            label: {
              show: true,
              color: '#1e3a4a',
              fontSize: 12,
              fontWeight: 500
            },
            force: {
              repulsion: 500,
              gravity: 0.1,
              edgeLength: [90, 180]
            },
            data: this.graphData.nodes,
            links: this.graphData.links,
            symbolSize: value => Math.max(30, (value.value || 20) * 0.85),
            itemStyle: {
              color: params => (params.data.category === 0 ? '#52c57b' : '#5aa9ff'),
              borderColor: '#ffffff',
              borderWidth: 1.5,
              shadowBlur: 12,
              shadowColor: 'rgba(0,0,0,0.14)'
            },
            lineStyle: {
              color: 'rgba(108,129,146,0.72)',
              curveness: 0.18,
              width: 1.4
            },
            edgeLabel: {
              show: true,
              color: '#607d8b',
              fontSize: 11,
              formatter: params => params.data.name || ''
            }
          }
        ]
      };

      this.chart.setOption(option, true);
    }
  }
};
</script>

<style scoped>
.kg-page {
  background: #fff;
  height: 100vh;
  box-sizing: border-box;
  padding: 14px 18px;
}

.main-layout {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 16px;
  align-items: stretch;
  height: 100%;
  min-height: 0;
}

.card {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.06);
  min-height: 0;
}

.tip {
  color: #666;
  margin-bottom: 10px;
}

.text-input {
  color: rgba(242, 234, 232, 0.5); 
  width: 100%;
  min-height: 140px;
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 10px;
  resize: vertical;
}

.action-row {
  margin-top: 12px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  flex-wrap: wrap;
}

.upload-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.file-input {
  background: transparent;
  color: #2e7d32;
}

.file-name {
  color: #2e7d32;
  max-width: 380px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.actions {
  margin: 0;
}

.btn-generate {
  background: #2e7d32;
  color: #fff;
  border: none;
  padding: 8px 16px;
  border-radius: 8px;
  cursor: pointer;
}

.btn-generate:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.top-panel {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 380px;
}

.bottom-panel {
  position: relative;
  background: #fff;
  height: 100%;
  min-height: 0;
  margin-left: 20px;
  margin-right: 10px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
  
}

.panel-title {
  margin: 0 0 20px;
  font-size: 22px;
  color: #2e7d32;
}

.sub-tip {
  margin: 4px 0 0;
  color: #7d8b95;
  font-size: 13px;
}

.toolbar {
  display: none;
}

.graph-wrap {
  position: relative;
  border: 1px solid #dbe6ee;
  border-radius: 12px;
  background: #fff;
  overflow: hidden;
  height: calc(100% - 52px);
  min-height: 0;
  
}

.graph-top-actions {
  position: absolute;
  top: 10px;
  right: 12px;
  z-index: 6;
  display: flex;
  gap: 8px;
}

.icon-btn {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid #d2dee8;
  background: rgba(255, 255, 255, 0.94);
  color: #1f3b4d;
  padding: 0;
  border-radius: 8px;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}

.icon-btn:hover {
  color: #2e7d32;
  border-color: #2e7d32;
}

.graph-canvas {
  width: 100%;
  height: 100%;
  border-radius: 10px;
  overflow: hidden;
}

.empty-tip {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 20px;
  text-align: center;
  color: #999;
}

.fullscreen {
  width: 100vw;
  height: 100vh;
  margin: 0;
  border-radius: 0;
}

@media (max-width: 1100px) {
  .main-layout {
    grid-template-columns: 1fr;
  }
}

.fullscreen .graph-canvas {
  height: calc(100vh - 120px);
}

.fullscreen .graph-wrap {
  height: calc(100vh - 120px);
}

.fullscreen .graph-top-actions {
  top: 16px;
  right: 16px;
}
</style>
