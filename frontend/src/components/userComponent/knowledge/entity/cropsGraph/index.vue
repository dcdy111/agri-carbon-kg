<template>
  <div class="kg-panel-page">
    <section class="query-strip">
      <div class="query-copy">
        <p class="eyebrow">Classification Query</p>
        <h3>农作物生物学分类检索</h3>
        <p>输入作物名称，查看分类事实、分类说明和图谱结构。</p>
      </div>

      <div class="query-form">
        <el-input
          v-model="keyword"
          placeholder="请输入作物名称，如 水稻 / 小麦 / 玉米 / 大豆"
          class="kg-input"
          clearable
          @keyup.enter.native="search"
        >
          <template slot="append">
            <el-button type="primary" @click="search">查询</el-button>
          </template>
        </el-input>
        <div class="quick-tags">
          <button v-for="item in quickKeywords" :key="item" type="button" @click="fillKeyword(item)">{{ item }}</button>
        </div>
      </div>
    </section>

    <section class="result-strip">
      <div class="result-meta">
        <span>分类事实 {{ searchResults.length }} 条</span>
        <strong>{{ searched ? '已执行查询' : '等待查询' }}</strong>
      </div>
      <div class="result-meta">
        <span>图谱状态</span>
        <strong>{{ showChart ? '已生成' : '未生成' }}</strong>
      </div>
    </section>

    <section class="kg-body">
      <div class="kg-table-area">
        <div class="panel-head">
          <h4>结构化结果</h4>
          <span>查看结构化分类结果与说明信息</span>
        </div>

        <div v-if="searched && searchResults.length" class="table-shell">
          <el-table
            :data="searchResults"
            border
            stripe
            class="result-table"
            style="width: 100%"
            :fit="true"
            :cell-style="{ verticalAlign: 'top' }"
            :header-cell-style="{ background: '#f4f7f2', color: '#49614f', fontWeight: '700' }"
            @row-click="selectRow"
          >
            <el-table-column label="实体1" prop="cname" min-width="88" />
            <el-table-column label="关系" prop="rship" min-width="72" />
            <el-table-column label="实体2" prop="pname" min-width="92" />
            <el-table-column label="说明" prop="property" min-width="220">
              <template slot-scope="{ row }">
                <div class="property-cell">{{ row.property }}</div>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-if="searched && selectedRow" class="detail-strip">
          <div class="detail-pill">{{ selectedRow.cname }} - {{ selectedRow.rship }} - {{ selectedRow.pname }}</div>
          <p>{{ selectedRow.property }}</p>
        </div>

        <div v-if="searched && !searchResults.length" class="empty-tip">
          暂无匹配结果，请尝试更换作物名称。
        </div>
        <div v-if="!searched" class="empty-tip">
          先在上方输入作物名称，再查看分类数据。
        </div>
      </div>

      <div class="kg-chart-area">
        <div class="panel-head">
          <h4>分类图谱</h4>
          <span>节点颜色区分类别与归属</span>
        </div>
        <div id="classificationGraphChart" v-show="showChart" class="chart-host"></div>
        <div v-show="!showChart" class="no-chart">查询后自动生成图谱</div>
      </div>
    </section>
  </div>
</template>

<script>
import * as echarts from "echarts";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "classificationGraph",
  data() {
    return {
      keyword: "",
      searched: false,
      showChart: false,
      searchResults: [],
      selectedRow: null,
      chart: null,
      quickKeywords: ["水稻", "小麦", "玉米", "大豆"],
      categories: [
        { name: "中心作物", itemStyle: { color: "#1f5c38" } },
        { name: "分类节点", itemStyle: { color: "#4d8b63" } },
        { name: "关联概念", itemStyle: { color: "#d4a53c" } }
      ]
    };
  },
  methods: {
    normalizeRows(payload) {
      if (Array.isArray(payload)) return payload;
      if (Array.isArray(payload?.data)) return payload.data;
      if (Array.isArray(payload?.records)) return payload.records;
      return [];
    },
    fillKeyword(item) {
      this.keyword = item;
      this.search();
    },
    async search() {
      if (!this.keyword.trim()) {
        this.$message.warning("查询条件不能为空");
        return;
      }

      this.searched = true;
      const searchKey = this.keyword.trim();

      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.CROPS_LIST_BY_KEYWORD}`, {
          params: { keyword: searchKey }
        });
        const rows = this.normalizeRows(response.data);

        if (!rows.length) {
          this.$message.error(`查无相关信息，请尝试：${this.quickKeywords.join(" / ")}`);
          this.searchResults = [];
          this.selectedRow = null;
          this.showChart = false;
          return;
        }

        this.searchResults = rows.map(item => ({
          cname: item.cname,
          rship: item.rship,
          pname: item.pname,
          property: item.property
        }));
        this.selectedRow = this.searchResults[0] || null;

        this.showChart = true;
        this.$nextTick(() => this.renderGraph(searchKey, rows));
      } catch (error) {
        console.error("查询失败:", error);
        this.$message.error("查询失败，请检查网络连接");
        this.searchResults = [];
        this.selectedRow = null;
        this.showChart = false;
      }
    },
    selectRow(row) {
      this.selectedRow = row;
    },

    renderGraph(key, data) {
      const dom = document.getElementById("classificationGraphChart");
      if (!dom) return;

      if (this.chart) this.chart.dispose();
      this.chart = echarts.init(dom);

      const nodes = [];
      const links = [];
      const nodeMap = new Map();

      nodes.push({
        id: key,
        name: key,
        category: 0,
        symbolSize: 56
      });
      nodeMap.set(key, true);

      data.forEach((item, index) => {
        const childId = `node_${index}`;
        nodes.push({
          id: childId,
          name: item.cname,
          category: 1,
          symbolSize: 32
        });

        if (item.pname !== key && !nodeMap.has(item.pname)) {
          nodes.push({
            id: `parent_${item.pname}`,
            name: item.pname,
            category: 2,
            symbolSize: 36
          });
          nodeMap.set(item.pname, true);
        }

        links.push({
          source: item.pname === key ? key : `parent_${item.pname}`,
          target: childId,
          value: item.rship
        });
      });

      this.chart.setOption({
        backgroundColor: "transparent",
        tooltip: {
          formatter(p) {
            return p.dataType === "edge"
              ? `${p.data.source} → ${p.data.target}<br>${p.data.value}`
              : p.data.name;
          }
        },
        legend: [{
          data: this.categories.map(c => c.name),
          top: 8,
          right: 12,
          textStyle: { color: "#47614e", fontSize: 12 }
        }],
        series: [{
          type: "graph",
          layout: "force",
          data: nodes,
          links,
          categories: this.categories,
          roam: true,
          label: { show: true, position: "right", color: "#1f3324", fontSize: 12 },
          lineStyle: { color: "source", curveness: 0.18, width: 2 },
          force: { repulsion: 520, edgeLength: [90, 180] }
        }]
      });
    }
  },
  beforeDestroy() {
    if (this.chart) this.chart.dispose();
  }
};
</script>

<style scoped>
.kg-panel-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
  padding: 22px;
  background: linear-gradient(180deg, #f7faf7 0%, #eef4ee 100%);
}

.query-strip,
.result-strip,
.kg-table-area,
.kg-chart-area {
  background: #ffffff;
  border: 1px solid rgba(35, 68, 43, 0.08);
  border-radius: 20px;
  box-shadow: 0 16px 32px rgba(29, 49, 34, 0.06);
}

.query-strip {
  display: grid;
  grid-template-columns: minmax(0, 320px) minmax(0, 1fr);
  gap: 18px;
  padding: 20px;
}

.eyebrow {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #607564;
  font-weight: 700;
}

.query-copy h3,
.panel-head h4 {
  margin: 0;
  color: #1b3424;
}

.query-copy p {
  margin: 10px 0 0;
  color: #6c7d70;
  line-height: 1.7;
  font-size: 13px;
}

.query-form {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
}

.quick-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-tags button {
  border: 1px solid rgba(32, 69, 47, 0.1);
  background: #f4f8f4;
  color: #2b4d35;
  border-radius: 999px;
  padding: 7px 12px;
  font-size: 12px;
}

.result-strip {
  display: flex;
  gap: 12px;
  padding: 14px 18px;
}

.result-meta {
  flex: 1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #5f7263;
  font-size: 13px;
}

.result-meta strong {
  color: #183122;
}

.kg-body {
  display: grid;
  grid-template-columns: minmax(0, 1.24fr) minmax(360px, 0.92fr);
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.kg-table-area,
.kg-chart-area {
  padding: 18px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 14px;
}

.panel-head span {
  font-size: 12px;
  color: #718274;
}

.table-shell {
  flex: 1;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  border: 1px solid rgba(47, 77, 55, 0.08);
  border-radius: 16px;
  background: linear-gradient(180deg, #fcfdfb 0%, #f7faf6 100%);
}

.result-table {
  min-width: 0;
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

.chart-host {
  flex: 1;
  min-height: 520px;
  width: 100%;
}

.empty-tip,
.no-chart {
  flex: 1;
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8b998d;
  text-align: center;
}

@media (max-width: 1100px) {
  .query-strip,
  .kg-body {
    grid-template-columns: 1fr;
  }

  .result-strip,
  .panel-head {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
