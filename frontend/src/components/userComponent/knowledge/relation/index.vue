<template>
  <div class="relation-container">
    <div class="page-header">
      <div class="header-icon">🔗</div>
      <div class="header-text">
        <h2>关系查询</h2>
        <p>查询农作物与概念之间的关联关系</p>
      </div>
    </div>

    <div class="relation-content">
      <!-- 左侧查询 -->
      <div class="query-panel">
        <div class="field">
          <label>实体 1（选填）</label>
          <el-select v-model="entity1" filterable clearable allow-create default-first-option placeholder="农作物/概念" :loading="metaLoading">
            <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
          </el-select>
        </div>

        <div class="field">
          <label>关系（选填）</label>
          <el-select v-model="relation" filterable clearable allow-create default-first-option placeholder="关系" :loading="metaLoading">
            <el-option v-for="r in sortedRelationList" :key="r" :label="r" :value="r" />
          </el-select>
        </div>

        <div class="field">
          <label>实体 2（选填）</label>
          <el-select v-model="entity2" filterable clearable allow-create default-first-option placeholder="农作物/概念" :loading="metaLoading">
            <el-option v-for="e in sortedEntityList" :key="e" :label="e" :value="e" />
          </el-select>
        </div>

        <el-button type="primary" class="search-btn" :loading="loading" @click="doSearch">
          搜索
        </el-button>

        <!-- 关系列表 -->
        <div v-if="tableData.length" class="table-card">
          <div class="table-tit">📋 关系列表</div>
          <el-table :data="tableData" size="small" stripe>
            <el-table-column prop="entity1" label="实体1" width="100" />
            <el-table-column prop="relation" label="关系" width="100" />
            <el-table-column prop="entity2" label="实体2" width="100" />
          </el-table>
        </div>
      </div>

      <!-- 右侧图谱 -->
      <div class="graph-panel">
        <div class="graph-header">
          <span>🔍 关系图谱</span>
        </div>
        <div id="rqGraph" class="graph-canvas"></div>
        <div v-if="loading" class="empty-state">查询中...</div>
        <div v-else-if="graph && graph.nodes && graph.nodes.length === 0" class="empty-state">暂无匹配数据</div>
        <div v-else-if="!graph" class="empty-state">请先查询…</div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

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
      loading: false,
      metaLoading: false,
      chartInstance: null
    }
  },
  computed: {
    sortedEntityList() {
      return this.smartSort(this.entityList, 'entity');
    },
    sortedRelationList() {
      return this.smartSort(this.relationList, 'relation');
    }
  },
  mounted() {
    this.loadMeta()
  },
  methods: {
    smartSort(list, type) {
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
      if (this.loading) return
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
          if (records.length === 0) {
            this.graph = null;
            this.$message.info('未查询到符合条件的结果');
          } else {
            this.graph = this.buildGraphFromData(records);
            this.$nextTick(() => this.drawGraph());
          }
        } else {
          this.$message.error(response.data.message || '查询失败');
          this.tableData = [];
          this.graph = null;
        }
      } catch (error) {
        console.error('查询失败:', error);
        this.$message.error('查询失败，请检查网络连接');
        this.tableData = [];
        this.graph = null;
      } finally {
        this.loading = false;
      }
    },

    buildGraphFromData(data) {
      const nodeMap = new Map();
      const links = [];
      data.forEach(item => {
        const { entity1, relation, entity2 } = item;
        if (!nodeMap.has(entity1)) nodeMap.set(entity1, { id: entity1, name: entity1 });
        if (!nodeMap.has(entity2)) nodeMap.set(entity2, { id: entity2, name: entity2 });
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
      if (this.chartInstance) {
        this.chartInstance.clear();
      } else {
        this.chartInstance = echarts.init(dom);
        window.addEventListener('resize', this.handleResize);
      }
      const option = {
        tooltip: { formatter: p => p.dataType === 'edge' ? `${p.data.source} → ${p.data.target}<br/>${p.data.value}` : p.data.name },
        series: [{
          type: 'graph',
          layout: 'force',
          data: this.graph.nodes,
          links: this.graph.links,
          roam: true,
          label: { show: true, position: 'right', fontSize: 12 },
          lineStyle: { color: '#b0c4b0', curveness: 0.3, width: 2 },
          force: { repulsion: 600, edgeLength: [100, 200] },
          itemStyle: { color: '#2d5a3b', borderColor: '#fff', borderWidth: 2 }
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
}
</script>

<style scoped>
.relation-container {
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

.relation-content {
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

.table-card {
  margin-top: 24px;
}

.table-tit {
  font-weight: 600;
  color: #2d5a3b;
  margin-bottom: 12px;
  font-size: 14px;
}

.graph-panel {
  flex: 1;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  overflow: hidden;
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