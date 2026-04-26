<template>
  <div class="path-container">
    <section class="page-hero">
      <div class="hero-copy">
        <p class="eyebrow">Path Query</p>
        <h2>最短路径发现</h2>
        <p>在图谱中查找两个实体之间的最短连接路径，查看它们之间的关联链路。</p>
      </div>
      <div class="hero-stats">
        <div class="stat-card">
          <span>路径长度</span>
          <strong>{{ pathData.length }}</strong>
        </div>
        <div class="stat-card">
          <span>节点数量</span>
          <strong>{{ graphNodeCount }}</strong>
        </div>
      </div>
    </section>

    <section class="path-content">
      <div class="query-panel">
        <div class="panel-head">
          <h3>查询条件</h3>
          <span>输入起点、终点，可选限制关系类型</span>
        </div>

        <div class="field-grid">
          <div class="field">
            <label>起点</label>
            <el-select v-model="start" filterable clearable allow-create default-first-option placeholder="请选择或输入实体" :loading="metaLoading">
              <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
            </el-select>
          </div>

          <div class="field">
            <label>终点</label>
            <el-select v-model="end" filterable clearable allow-create default-first-option placeholder="请选择或输入实体" :loading="metaLoading">
              <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
            </el-select>
          </div>

          <div class="field">
            <label>关系过滤</label>
            <el-select v-model="relation" filterable clearable allow-create default-first-option placeholder="留空表示不限" :loading="metaLoading">
              <el-option v-for="r in sortedRelationList" :key="r" :label="r" :value="r" />
            </el-select>
          </div>
        </div>

        <div class="query-actions">
          <el-button type="primary" class="search-btn" :loading="loading" @click="doSearch">执行路径查询</el-button>
          <div class="quick-actions">
            <button type="button" @click="applyPreset('水稻', '稻田', '')">水稻 → 稻田</button>
            <button type="button" @click="applyPreset('奶牛', 'CH4', '')">奶牛 → CH4</button>
            <button type="button" @click="applyPreset('玉米', '谷物类', '')">玉米 → 谷物类</button>
          </div>
        </div>

        <div class="path-card">
          <div class="panel-head compact">
            <h4>路径说明</h4>
            <span>{{ pathData.length ? '已生成最短路径' : '等待查询' }}</span>
          </div>
          <div v-if="pathDesc" class="path-txt">{{ pathDesc }}</div>
          <div v-else class="empty-block">{{ loading ? '查询中...' : '暂无路径结果' }}</div>
        </div>
      </div>

      <div class="graph-panel">
        <div class="panel-head">
          <h3>路径图谱</h3>
          <span>高亮展示从起点到终点的最短链路</span>
        </div>
        <div id="spGraph" class="graph-canvas"></div>
        <div v-if="!loading && !graph" class="empty-overlay">请先查询路径</div>
      </div>
    </section>
  </div>
</template>

<script>
import * as echarts from 'echarts';
import axios from 'axios';
import { API_BASE, API_PATHS } from '@/config/api.js';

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
    };
  },
  computed: {
    sortedEntityList() {
      return this.smartSort(this.entityList);
    },
    sortedRelationList() {
      return this.smartSort(this.relationList);
    },
    graphNodeCount() {
      return this.graph && this.graph.nodes ? this.graph.nodes.length : 0;
    }
  },
  mounted() {
    this.loadMeta();
  },
  methods: {
    smartSort(list) {
      if (!list || list.length === 0) return [];
      const priorityCrops = ['水稻', '小麦', '玉米', '大豆'];
      const priority = [];
      const others = [];
      list.forEach(item => {
        if (priorityCrops.includes(item)) priority.push(item);
        else others.push(item);
      });
      priority.sort((a, b) => priorityCrops.indexOf(a) - priorityCrops.indexOf(b));
      others.sort((a, b) => a.localeCompare(b, 'zh-CN'));
      return [...priority, ...others];
    },
    applyPreset(start, end, relation) {
      this.start = start;
      this.end = end;
      this.relation = relation;
      this.doSearch();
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
      } finally {
        this.loading = false;
      }
    },
    clearResult() {
      this.pathData = [];
      this.pathDesc = '';
      this.graph = null;
      if (this.chartInstance) this.chartInstance.clear();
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
      nodes.push({ id: this.start, name: this.start, symbolSize: 46, itemStyle: { color: '#2d5a3b' } });
      nodeSet.add(this.start);
      this.pathData.forEach(step => {
        if (!nodeSet.has(step.toEntity)) {
          nodes.push({ id: step.toEntity, name: step.toEntity, symbolSize: 38, itemStyle: { color: '#d39a36' } });
          nodeSet.add(step.toEntity);
        }
        links.push({ source: step.fromEntity, target: step.toEntity, value: step.relation });
      });
      this.graph = { nodes, links };
      this.drawGraph();
    },
    drawGraph() {
      const dom = document.getElementById('spGraph');
      if (!dom || !this.graph) return;
      if (this.chartInstance) this.chartInstance.dispose();
      this.chartInstance = echarts.init(dom);
      const option = {
        backgroundColor: 'transparent',
        tooltip: {
          formatter: p => p.dataType === 'edge'
            ? `${p.data.source} → ${p.data.target}<br/>${p.data.value}`
            : p.data.name
        },
        series: [{
          type: 'graph',
          layout: 'force',
          data: this.graph.nodes,
          links: this.graph.links,
          roam: true,
          draggable: true,
          label: { show: true, position: 'inside', fontSize: 13, fontWeight: 'bold', color: '#fff' },
          edgeLabel: { show: true, formatter: '{c}', fontSize: 12, color: '#425747', backgroundColor: 'rgba(255,255,255,0.88)', padding: [4, 8], borderRadius: 999 },
          lineStyle: { color: '#2d5a3b', curveness: 0.16, width: 2.5 },
          force: { repulsion: 860, edgeLength: [130, 220] }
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
};
</script>

<style scoped>
.path-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 24px;
  background: linear-gradient(180deg, #f7faf7 0%, #eef4ee 100%);
}

.page-hero,
.query-panel,
.graph-panel {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(35, 68, 43, 0.08);
  border-radius: 22px;
  box-shadow: 0 18px 36px rgba(29, 49, 34, 0.06);
}

.page-hero {
  padding: 20px 24px;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.eyebrow {
  margin: 0 0 8px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #607564;
}

.hero-copy h2 {
  margin: 0;
  font-size: 28px;
  color: #173121;
}

.hero-copy p {
  margin: 10px 0 0;
  font-size: 13px;
  color: #6b7c6f;
  line-height: 1.7;
}

.hero-stats {
  display: flex;
  gap: 12px;
}

.stat-card {
  min-width: 120px;
  padding: 14px 16px;
  border-radius: 16px;
  background: #f3f7f3;
  border: 1px solid rgba(32, 69, 47, 0.08);
}

.stat-card span {
  display: block;
  font-size: 12px;
  color: #708173;
  margin-bottom: 6px;
}

.stat-card strong {
  font-size: 24px;
  color: #173121;
}

.path-content {
  display: grid;
  grid-template-columns: 400px minmax(0, 1fr);
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.query-panel,
.graph-panel {
  padding: 18px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 14px;
}

.panel-head h3,
.panel-head h4 {
  margin: 0;
  color: #173121;
}

.panel-head span {
  font-size: 12px;
  color: #718274;
}

.panel-head.compact {
  margin-bottom: 12px;
}

.field-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}

.field label {
  display: block;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #46624d;
}

.query-actions {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.search-btn {
  width: 100%;
  border: none;
  border-radius: 14px;
  padding: 13px;
  background: linear-gradient(135deg, #224833, #2e5c3d);
}

.quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-actions button {
  border: 1px solid rgba(32, 69, 47, 0.08);
  background: #f4f8f4;
  color: #2b4d35;
  border-radius: 999px;
  padding: 7px 12px;
  font-size: 12px;
}

.path-card {
  margin-top: 18px;
  padding-top: 18px;
  border-top: 1px solid rgba(35, 68, 43, 0.08);
}

.path-txt {
  padding: 14px 16px;
  border-radius: 16px;
  background: #f4f8f4;
  color: #223928;
  font-size: 13px;
  line-height: 1.8;
  word-break: break-all;
}

.graph-panel {
  position: relative;
}

.graph-canvas {
  flex: 1;
  min-height: 540px;
  width: 100%;
}

.empty-block,
.empty-overlay {
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  color: #879688;
}

.empty-block {
  min-height: 180px;
  border-radius: 16px;
  background: #f6faf6;
  border: 1px dashed rgba(32, 69, 47, 0.1);
}

.empty-overlay {
  position: absolute;
  inset: 72px 18px 18px;
  pointer-events: none;
}

@media (max-width: 1180px) {
  .page-hero,
  .path-content {
    grid-template-columns: 1fr;
    display: grid;
  }

  .hero-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    display: grid;
  }
}
</style>
