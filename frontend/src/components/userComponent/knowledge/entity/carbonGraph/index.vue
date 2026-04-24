<template>
  <div class="kg-container">

    <!-- 搜索栏 -->
    <div class="kg-search-box">
      <span class="kg-title">@碳汇查询</span>

      <el-input
        v-model="keyword"
        placeholder="请输入节点关键字（稻田/水稻/小麦/玉米/大豆）"
        class="kg-input"
        clearable
        @keyup.enter.native="search"
      >
        <template slot="append">
          <el-button type="primary" @click="search">查询</el-button>
        </template>
      </el-input>
    </div>

    <div class="kg-body">

      <!-- 表格区 -->
      <div class="kg-table-area">

        <el-table
          v-if="searched"
          :data="result"
          border
          stripe
          style="width: 100%"
        >
          <el-table-column label="实体1" prop="entity1" width="120" show-overflow-tooltip />
          <el-table-column label="关系" prop="relation" width="100" show-overflow-tooltip />
          <el-table-column label="实体2" prop="entity2" width="120" show-overflow-tooltip />

          <el-table-column
            label="说明"
            prop="description"
            min-width="260"
            show-overflow-tooltip
          />
        </el-table>

        <div v-if="result.length === 0 && searched" class="empty-tip">
          暂无数据
        </div>
      </div>

      <!-- 图谱区 -->
      <div class="kg-chart-area">
        <div id="carbonGraphChart" v-show="showChart" style="width: 100%; height: 800px"></div>

        <div v-show="!showChart" class="no-chart">
          请先输入关键字查询...
        </div>
      </div>

    </div>

  </div>
</template>

<script>
import * as echarts from "echarts";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "carbonGraph",

  data() {
    return {
      keyword: "",
      searched: false,
      showChart: false,
      result: [],
      chart: null,
      categories: [
        { name: "碳汇", itemStyle: { color: "#4CAF50" } },
        { name: "农作物", itemStyle: { color: "#2196F3" } },
        { name: "属性", itemStyle: { color: "#FF9800" } }
      ]
    };
  },

  methods: {
    async search() {
      if (!this.keyword.trim()) {
        this.$message.warning("请输入查询关键字");
        return;
      }

      this.searched = true;
      const searchKey = this.keyword.trim();

      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.CARBON_LIST_BY_KEYWORD}`, {
          params: { keyword: searchKey }
        });

        if (!response.data || response.data.length === 0) {
          this.$message.error("无数据，请尝试：稻田 / 水稻 / 小麦 / 玉米 / 大豆");
          this.result = [];
          this.showChart = false;
          return;
        }

        // 转换后端数据格式
        this.result = response.data.map(item => ({
          entity1: item.cname,
          relation: item.rship,
          entity2: item.pname,
          description: item.property
        }));
        
        this.showChart = true;
        this.$nextTick(() => this.renderGraph(searchKey, response.data));
        
      } catch (error) {
        console.error("查询失败:", error);
        this.$message.error("查询失败，请检查网络连接");
        this.result = [];
        this.showChart = false;
      }
    },

    renderGraph(key, data) {
      const dom = document.getElementById("carbonGraphChart");
      if (!dom) return;

      if (this.chart) this.chart.dispose();
      this.chart = echarts.init(dom);

      // 从后端数据构建图谱数据
      const nodes = [];
      const links = [];
      const nodeMap = new Map();

      // 添加中心节点
      nodes.push({
        id: key,
        name: key,
        category: 0,
        symbolSize: 50,
        x: 0,
        y: 0
      });
      nodeMap.set(key, 0);

      data.forEach((item, index) => {
        const nodeId = `node_${index}`;
        
        // 添加节点
        nodes.push({
          id: nodeId,
          name: item.cname,
          category: 1,
          symbolSize: 30
        });
        
        // 添加连接
        links.push({
          source: item.pname === key ? key : `parent_${item.pname}`,
          target: nodeId,
          value: item.rship
        });
        
        // 如果父节点不存在，创建它
        if (item.pname !== key && !nodeMap.has(item.pname)) {
          nodes.push({
            id: `parent_${item.pname}`,
            name: item.pname,
            category: 1,
            symbolSize: 35
          });
          nodeMap.set(item.pname, nodes.length - 1);
        }
      });

      this.chart.setOption({
        title: {
          text: `${key} - 碳汇关系图谱`,
          left: "center",
          top: 10,
        },

        tooltip: {
          formatter(p) {
            return p.dataType === "edge"
              ? `${p.data.source} → ${p.data.target}<br>${p.data.value}`
              : p.data.name;
          },
        },

        legend: [
          {
            data: this.categories.map((c) => c.name),
            orient: "vertical",
            left: "left",
            top: "middle",
          },
        ],

        series: [
          {
            type: "graph",
            layout: "force",
            data: nodes,
            links: links,
            categories: this.categories,
            roam: true,
            label: { show: true, position: "right" },
            lineStyle: { color: "source", curveness: 0.3 },
            force: { repulsion: 500, edgeLength: [100, 200] },
          },
        ],
      });
    },
  },

  beforeDestroy() {
    if (this.chart) this.chart.dispose();
  },
};
</script>

<style scoped>
/* 依旧使用统一样式 */
.kg-container {
  padding: 20px;
  background: #f8f9fa;
}

.kg-search-box {
  width: 55%;
  margin: 0 auto 25px auto;
}

.kg-title {
  display: block;
  margin-bottom: 10px;
  color: #2e7d32;
  font-weight: bold;
  font-size: 18px;
}

.kg-input {
  width: 100%;
}

.kg-body {
  display: flex;
  justify-content: space-between;
}

.kg-table-area {
  width: 48%;
}

.kg-chart-area {
  width: 48%;
  text-align: center;
}

.empty-tip,
.no-chart {
  padding: 120px 0;
  color: #999;
  text-align: center;
}
</style>
