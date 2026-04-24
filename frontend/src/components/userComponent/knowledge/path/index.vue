<template>
  <div class="path-container">
    <div class="page-header">
      <div class="header-icon">🛤️</div>
      <div class="header-text">
        <h2>最短路径查询</h2>
        <p>查询农作物之间的关联路径</p>
      </div>
    </div>

    <div class="path-content">
      <!-- 左侧查询 -->
      <div class="query-panel">
        <div class="field">
          <label>起点</label>
          <el-select v-model="start" filterable clearable allow-create default-first-option placeholder="请选择或输入农作物" :loading="metaLoading">
            <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
          </el-select>
        </div>

        <div class="field">
          <label>终点</label>
          <el-select v-model="end" filterable clearable allow-create default-first-option placeholder="请选择或输入农作物" :loading="metaLoading">
            <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
          </el-select>
        </div>

        <div class="field">
          <label>关系（选填）</label>
          <el-select v-model="relation" filterable clearable allow-create default-first-option placeholder="请选择或输入关系，留空表示不限" :loading="metaLoading">
            <el-option v-for="r in sortedRelationList" :key="r" :label="r" :value="r" />
          </el-select>
        </div>

        <el-button type="primary" class="search-btn" :loading="loading" @click="doSearch">
          搜索路径
        </el-button>

        <div v-if="pathDesc" class="path-card">
          <div class="path-tit">📌 最短路径</div>
          <div class="path-txt">{{ pathDesc }}</div>
        </div>
      </div>

      <!-- 右侧图谱 -->
      <div class="graph-panel">
        <div class="graph-header">
          <span>🗺️ 路径图谱</span>
        </div>
        <div id="spGraph" class="graph-canvas"></div>
        <div v-if="loading" class="empty-state">查询中...</div>
        <div v-else-if="noDataFound" class="empty-state">暂无数据</div>
        <div v-else-if="!graph && !loading" class="empty-state">请先查询…</div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'ShortestPath',
  data() {
    return {
      start: '',
      end: '',
      relation: '',
      entityList: [],
      relationList: [],
      metaLoading: false,
      graph: null,
      pathDesc: '',
      pathData: [],
      loading: false,
      noDataFound: false,
      chartInstance: null
    }
  },
  computed: {
    sortedEntityList() {
      return this.smartSort(this.entityList);
    },
    sortedRelationList() {
      return this.smartSort(this.relationList);
    }
  },
  mounted() {
    this.loadMeta()
  },
  methods: {
    smartSort(list) {
      if (!list || list.length === 0) return [];
      const priorityCrops = ['水稻', '小麦', '玉米', '大豆'];
      const priority = [];
      const others = [];
      list.forEach(item => {
        if (priorityCrops.includes(item)) {
          priority.push(item);
        } else {
          others.push(item);
        }
      });
      priority.sort((a, b) => priorityCrops.indexOf(a) - priorityCrops.indexOf(b));
      others.sort((a, b) => a.localeCompare(b, 'zh-CN'));
      return [...priority, ...others];
    },

    async loadMeta() {
      this.metaLoading = true;
      try {
        const [entityRes, relationRes] = await Promise.all([
          axios.get(`${API_BASE}${API_PATHS.PATH_GET_ENTITY_LIST}`),
          axios.get(`${API_BASE}${API_PATHS.PATH_GET_RELATION_LIST}`)
        ]);
        if (entityRes.data.success) this.entityList = entityRes.data.data || [];
        if (relationRes.data.success) this.relationList = relationRes.data.data || [];
      } catch (error) {
        console.error('加载元数据失败:', error);
      } finally {
        this.metaLoading = false;
      }
    },

    async doSearch() {
      if (!this.start || !this.end) {
        this.$message.warning('请选择起点和终点');
        return;
      }
      if (this.start === this.end) {
        this.$message.warning('起点和终点不能相同');
        return;
      }
      this.loading = true;
      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.PATH_FIND_SHORTEST}`, {
          params: { startEntity: this.start, endEntity: this.end, relationType: this.relation || undefined }
        });
        if (response.data.success) {
          this.pathData = response.data.data || [];
          if (!this.pathData.length) {
            this.noDataFound = true;
            this.clearResult();
            return;
          }
          this.noDataFound = false;
          this.buildPathDescription();
          this.$nextTick(() => this.drawPath());
        } else {
          this.noDataFound = true;
          this.clearResult();
        }
      } catch (error) {
        console.error('查询失败:', error);
        this.$message.error('查询失败，请检查网络连接');
        this.clearResult();
      }
      this.loading = false;
    },

    clearResult() {
      this.pathData = [];
      this.pathDesc = '';
      this.graph = null;
    },

    buildPathDescription() {
      if (!this.pathData || this.pathData.length === 0) {
        this.pathDesc = '';
        return;
      }
      let desc = this.start;
      this.pathData.forEach(step => {
        desc += ` → ${step.toEntity}（${step.relation}）`;
      });
      this.pathDesc = desc;
    },

    drawPath() {
      if (!this.pathData || this.pathData.length === 0) return;
      const nodes = [];
      const links = [];
      const nodeSet = new Set();
      nodes.push({ id: this.start, name: this.start });
      nodeSet.add(this.start);
      this.pathData.forEach(step => {
        if (!nodeSet.has(step.toEntity)) {
          nodes.push({ id: step.toEntity, name: step.toEntity });
          nodeSet.add(step.toEntity);
        }
        links.push({ source: step.fromEntity, target: step.toEntity, value: step.relation });
      });
      this.graph = { nodes, links };
      this.drawGraph();
    },

    drawGraph() {
      const dom = document.getElementById('spGraph');
      if (!dom) return;
      if (this.chartInstance) this.chartInstance.dispose();
      this.chartInstance = echarts.init(dom);
      const { nodes, links } = this.graph;
      nodes.forEach(n => { n.itemStyle = { color: '#ff9800' }; n.symbolSize = 50; });
      const option = {
        tooltip: { formatter: p => p.dataType === 'edge' ? `${p.data.source} → ${p.data.target}<br/>${p.data.value}` : p.data.name },
        series: [{
          type: 'graph',
          layout: 'force',
          data: nodes,
          links: links,
          roam: true,
          label: { show: true, position: 'inside', fontSize: 14, fontWeight: 'bold' },
          edgeLabel: { show: true, formatter: '{c}', fontSize: 12 },
          lineStyle: { color: '#2d5a3b', curveness: 0.2, width: 2 },
          force: { repulsion: 800, edgeLength: [120, 200] }
        }]
      };
      this.chartInstance.setOption(option);
      window.addEventListener('resize', this.handleResize);
    },

    handleResize() {
      if (this.chartInstance) this.chartInstance.resize();
    }
  },
  beforeDestroy() {
    if (this.chartInstance) {
      window.removeEventListener('resize', this.handleResize);
      this.chartInstance.dispose();
      this.chartInstance = null;
    }
  }
}
</script>

<style scoped>
.path-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: transparent;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px 24px;
  background: white;
  border-radius: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.header-icon {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.header-text h2 {
  margin: 0 0 4px 0;
  font-size: 20px;
  color: #2d5a3b;
}

.header-text p {
  margin: 0;
  font-size: 13px;
  color: #8892a0;
}

.path-content {
  display: flex;
  gap: 20px;
  flex: 1;
  min-height: 0;
}

.query-panel {
  width: 360px;
  background: white;
  border-radius: 20px;
  padding: 24px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  overflow-y: auto;
}

.field {
  margin-bottom: 20px;
}

.field label {
  display: block;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #5a6e5a;
}

.search-btn {
  width: 100%;
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  border: none;
  border-radius: 12px;
  padding: 12px;
  font-size: 14px;
  font-weight: 500;
}

.search-btn:hover {
  background: linear-gradient(135deg, #1a3a25, #0f2a1a);
}

.path-card {
  margin-top: 24px;
  padding: 16px;
  background: #e8f5e9;
  border-radius: 12px;
}

.path-tit {
  font-weight: 600;
  color: #2d5a3b;
  margin-bottom: 8px;
  font-size: 13px;
}

.path-txt {
  font-size: 13px;
  color: #333;
  word-break: break-all;
}

.graph-panel {
  flex: 1;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.graph-header {
  padding: 16px 20px;
  border-bottom: 1px solid #e8ece8;
  font-size: 14px;
  font-weight: 500;
  color: #2d5a3b;
}

.graph-canvas {
  flex: 1;
  width: 100%;
  min-height: 400px;
}

.empty-state {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  color: #9aae9a;
  font-size: 14px;
}
</style>