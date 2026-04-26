<template>
  <div class="relation-container">
    <section class="page-hero">
      <div class="hero-copy">
        <p class="eyebrow">Relation Query</p>
        <h2>关系三元组检索</h2>
        <p>按实体、关系或实体组合检索图谱边，结果同时输出表格与关系图。</p>
      </div>
      <div class="hero-stats">
        <div class="stat-card">
          <span>结果条数</span>
          <strong>{{ tableData.length }}</strong>
        </div>
        <div class="stat-card">
          <span>图谱节点</span>
          <strong>{{ graphNodeCount }}</strong>
        </div>
      </div>
    </section>

    <section class="relation-content">
      <div class="query-panel">
        <div class="panel-head">
          <h3>查询条件</h3>
          <span>支持单实体检索或三元组组合检索</span>
        </div>

        <div class="field-grid">
          <div class="field">
            <label>实体 1</label>
            <el-select v-model="entity1" filterable clearable allow-create default-first-option placeholder="农作物 / 概念" :loading="metaLoading">
              <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
            </el-select>
          </div>

          <div class="field">
            <label>关系</label>
            <el-select v-model="relation" filterable clearable allow-create default-first-option placeholder="关系" :loading="metaLoading">
              <el-option v-for="r in sortedRelationList" :key="r" :label="r" :value="r" />
            </el-select>
          </div>

          <div class="field">
            <label>实体 2</label>
            <el-select v-model="entity2" filterable clearable allow-create default-first-option placeholder="农作物 / 概念" :loading="metaLoading">
              <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
            </el-select>
          </div>
        </div>

        <div class="query-actions">
          <el-button type="primary" class="search-btn" :loading="loading" @click="doSearch">执行关系查询</el-button>
          <div class="quick-actions">
            <button type="button" @click="applyPreset('奶牛', '', '')">奶牛</button>
            <button type="button" @click="applyPreset('水稻', '种植于', '')">水稻 + 种植于</button>
            <button type="button" @click="applyPreset('', '产生', 'CH4')">产生 + CH4</button>
          </div>
        </div>

        <div class="table-card">
          <div class="panel-head compact">
            <h4>关系结果</h4>
            <span>{{ tableData.length ? '已生成关系结果' : '等待查询' }}</span>
          </div>

          <div v-if="tableData.length" class="table-shell">
            <el-table
              :data="tableData"
              size="small"
              stripe
              border
              class="result-table"
              :fit="true"
              :cell-style="{ verticalAlign: 'top' }"
              :header-cell-style="{ background: '#f4f7f2', color: '#49614f', fontWeight: '700' }"
              @row-click="selectRow"
            >
              <el-table-column prop="entity1" label="实体1" min-width="90" />
              <el-table-column prop="relation" label="关系" min-width="90" />
              <el-table-column prop="entity2" label="实体2" min-width="120">
                <template slot-scope="{ row }">
                  <div class="property-cell">{{ row.entity2 }}</div>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div v-if="tableData.length && selectedRow" class="detail-strip">
            <div class="detail-pill">{{ selectedRow.entity1 }} - {{ selectedRow.relation }} - {{ selectedRow.entity2 }}</div>
            <p>当前关系可用于继续查看实体之间的连接路径与上下游关联。</p>
          </div>
          <div v-else class="empty-block">{{ loading ? '查询中...' : '暂无关系结果' }}</div>
        </div>
      </div>

      <div class="graph-panel">
        <div class="panel-head">
          <h3>关系图谱</h3>
          <span>拖拽、缩放、悬停查看关系</span>
        </div>
        <div id="rqGraph" class="graph-canvas"></div>
        <div v-if="!loading && (!graph || !graph.nodes || graph.nodes.length === 0)" class="empty-overlay">
          请先执行查询以生成关系图
        </div>
      </div>
    </section>
  </div>
</template>

<script>
import * as echarts from 'echarts';
import axios from 'axios';
import { API_BASE, API_PATHS } from '@/config/api.js';

export default {
  name: 'RelationQuery',
  data() {
    return {
      entity1: '',
      relation: '',
      entity2: '',
      entityList: [],
      relationList: [],
      graph: null,
      tableData: [],
      selectedRow: null,
      loading: false,
      metaLoading: false,
      chartInstance: null
    };
  },
  computed: {
    sortedEntityList() {
      return this.smartSort(this.entityList, 'entity');
    },
    sortedRelationList() {
      return this.smartSort(this.relationList, 'relation');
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
    applyPreset(entity1, relation, entity2) {
      this.entity1 = entity1;
      this.relation = relation;
      this.entity2 = entity2;
      this.doSearch();
    },
    async loadMeta() {
      this.metaLoading = true;
      try {
        const [entityResponse, relationResponse] = await Promise.all([
          axios.get(`${API_BASE}${API_PATHS.RELATION_GET_ENTITY_LIST}`),
          axios.get(`${API_BASE}${API_PATHS.RELATION_GET_RELATION_LIST}`)
        ]);
        if (entityResponse.data.success) this.entityList = entityResponse.data.data || [];
        if (relationResponse.data.success) this.relationList = relationResponse.data.data || [];
      } catch (error) {
        console.error('加载元数据失败:', error);
      } finally {
        this.metaLoading = false;
      }
    },
    async doSearch() {
      if (this.loading) return;
      if (!this.entity1 && !this.relation && !this.entity2) {
        this.$message.warning('请至少填写一项查询条件');
        return;
      }
      this.loading = true;
      try {
        let response;
        if (this.entity1 && !this.relation && !this.entity2) {
          response = await axios.get(`${API_BASE}${API_PATHS.RELATION_SEARCH_BY_ENTITY}`, {
            params: { entity: this.entity1 }
          });
        } else {
          response = await axios.get(`${API_BASE}${API_PATHS.RELATION_SEARCH_BY_RELATION}`, {
            params: {
              entity1: this.entity1 || undefined,
              relation: this.relation || undefined,
              entity2: this.entity2 || undefined
            }
          });
        }
        if (response.data.success) {
          const records = response.data.data || [];
          this.tableData = records;
          this.selectedRow = records[0] || null;
          if (records.length === 0) {
            this.graph = null;
          } else {
            this.graph = this.buildGraphFromData(records);
            this.$nextTick(() => this.drawGraph());
          }
        } else {
          this.$message.error(response.data.message || '查询失败');
          this.tableData = [];
          this.selectedRow = null;
          this.graph = null;
        }
      } catch (error) {
        console.error('查询失败:', error);
        this.$message.error('查询失败，请检查网络连接');
        this.tableData = [];
        this.selectedRow = null;
        this.graph = null;
      } finally {
        this.loading = false;
      }
    },
    selectRow(row) {
      this.selectedRow = row;
    },
    buildGraphFromData(data) {
      const nodeMap = new Map();
      const links = [];
      data.forEach(item => {
        const { entity1, relation, entity2 } = item;
        if (!nodeMap.has(entity1)) nodeMap.set(entity1, { id: entity1, name: entity1, symbolSize: 44 });
        if (!nodeMap.has(entity2)) nodeMap.set(entity2, { id: entity2, name: entity2, symbolSize: 36 });
        links.push({ source: entity1, target: entity2, value: relation });
      });
      return { nodes: Array.from(nodeMap.values()), links };
    },
    drawGraph() {
      const dom = document.getElementById('rqGraph');
      if (!dom) return;
      if (!this.graph || !this.graph.nodes || this.graph.nodes.length === 0) {
        if (this.chartInstance) this.chartInstance.clear();
        return;
      }
      if (this.chartInstance) this.chartInstance.clear();
      else {
        this.chartInstance = echarts.init(dom);
        window.addEventListener('resize', this.handleResize);
      }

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
          label: { show: true, position: 'right', fontSize: 12, color: '#203426' },
          lineStyle: { color: '#96ab97', curveness: 0.18, width: 2 },
          force: { repulsion: 680, edgeLength: [100, 200] },
          itemStyle: { color: '#2d5a3b', borderColor: '#fff', borderWidth: 2, shadowBlur: 18, shadowColor: 'rgba(34,66,43,0.16)' }
        }]
      };
      this.chartInstance.setOption(option, true);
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
.relation-container {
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

.relation-content {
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

.table-card {
  margin-top: 18px;
  padding-top: 18px;
  border-top: 1px solid rgba(35, 68, 43, 0.08);
  min-height: 0;
}

.table-shell {
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  border: 1px solid rgba(47, 77, 55, 0.08);
  border-radius: 16px;
  background: linear-gradient(180deg, #fcfdfb 0%, #f7faf6 100%);
}

.property-cell {
  color: #35503e;
  line-height: 1.7;
  white-space: normal;
  word-break: break-word;
  padding: 2px 0;
}

.result-table :deep(.el-table__body td) {
  padding: 12px 0;
}

.result-table :deep(.cell) {
  white-space: normal;
  word-break: break-word;
  line-height: 1.7;
}

.result-table :deep(.el-table__body-wrapper) {
  overflow-x: hidden;
  overflow-y: auto;
}

.detail-strip {
  margin-top: 14px;
  padding: 14px 16px;
  border-radius: 16px;
  background: linear-gradient(180deg, #f4f8f2 0%, #edf5eb 100%);
  border: 1px solid rgba(40, 79, 52, 0.08);
}

.detail-pill {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  padding: 6px 12px;
  background: #ffffff;
  color: #244432;
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 10px;
}

.detail-strip p {
  margin: 0;
  color: #35503e;
  line-height: 1.8;
  font-size: 13px;
  white-space: normal;
  word-break: break-word;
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
  min-height: 220px;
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
  .relation-content {
    grid-template-columns: 1fr;
    display: grid;
  }

  .hero-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    display: grid;
  }
}
</style>
