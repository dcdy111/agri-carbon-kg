<template>
  <div class="qa-container">
    <!-- 左侧提问区 -->
    <div class="ask-panel">
      <h3>农知问答</h3>

      <!-- 输入框 -->
      <el-input
        v-model="question"
        type="textarea"
        :rows="4"
        placeholder="请输入农业相关问题，如‘阜阳市太和县适合种什么’"
      />

      <!-- 热门问题 -->
      <div class="hot-tags">
        <span
          v-for="t in hotTags"
          :key="t"
          class="tag"
          @click="question = t"
        >{{ t }}</span>
      </div>

      <el-button type="primary" style="width: 100%; margin-top: 12px" @click="submitQ">提交</el-button>
    </div>

    <!-- 右侧答案+图谱 -->
    <div class="answer-panel">
      <!-- 文字答案 -->
      <div v-if="answer" class="answer-card">
        <div class="answer-txt">{{ answer }}</div>
        <el-button type="text" class="copy-btn" @click="copyAns">复制答案</el-button>
      </div>

      <!-- 图谱 -->
      <div v-if="graph" class="graph-card">
        <div id="qaGraph" style="width: 100%; height: 800px"></div>
      </div>

      <!-- 空态 -->
      <div v-if="!answer && !loading" class="empty">请先提问…</div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'CropsQA',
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
        const response = await axios.get(`${API_BASE}${API_PATHS.QA_TEMPLATES}`);
        if (response.data.success) {
          this.hotTags = response.data.data.map(template => template.example);
        } else {
          // 使用默认问题（基于数据库中存在的实体）
          this.hotTags = [
            '什么是水稻？',
            '小麦有什么特点？',
            '玉米属于什么类别？',
            '大豆是什么？'
          ];
        }
      } catch (error) {
        console.error('加载问题模板失败:', error);
        this.hotTags = ['什么是水稻？', '小麦有什么特点？', '玉米属于什么类别？'];
      }
      this.loading = false;
    },
    /* 提交问题 */
    async submitQ() {
      if (!this.question.trim()) return

      this.loading = true

      try {
        const response = await axios.get(`${API_BASE}${API_PATHS.QA_ASK}`, {
          params: { question: this.question }
        });

        if (response.data.success) {
          this.answer = response.data.answer;

          // 如果有相关实体，构建图谱
          if (response.data.relatedEntities && response.data.relatedEntities.length > 0) {
            this.graph = this.buildGraphFromEntities(response.data.relatedEntities);
            this.$nextTick(() => this.drawGraph());
          }
        } else {
          this.answer = response.data.message || '抱歉，无法回答您的问题。';
          this.graph = null;
        }

      } catch (error) {
        console.error('问答请求失败:', error);
        this.answer = '网络错误，请稍后重试。';
        this.graph = null;
      }

      this.loading = false;
    },

    /* 画图谱（完全复用之前代码） */
    drawGraph() {
      const dom = document.getElementById('qaGraph')
      if (!dom) return
      const myChart = echarts.init(dom)
      const option = {
        backgroundColor: 'transparent',
        tooltip: {
          formatter: p =>
            p.dataType === 'edge'
              ? `${p.data.source} → ${p.data.target}<br/>${p.data.value}`
              : p.data.name
        },
        series: [
          {
            type: 'graph',
            layout: 'force',
            data: this.graph.nodes,
            links: this.graph.links,
            roam: true,
            label: { show: true, position: 'right' },
            lineStyle: { color: 'source', curveness: 0.3 },
            force: { repulsion: 500, edgeLength: [80, 150] }
          }
        ]
      }
      myChart.setOption(option)
      this.$once('hook:beforeDestroy', () => myChart.dispose())
    },

    /* 从相关实体构建图谱 */
    buildGraphFromEntities(entities) {
      if (!entities || entities.length === 0) {
        return null;
      }
      
      const nodeMap = new Map(); // 使用Map防止重复
      const links = [];
      
      // 添加问题实体作为中心节点
      const centerEntity = this.extractEntityFromQuestion();
      if (centerEntity) {
        nodeMap.set(centerEntity, { 
          id: centerEntity, 
          name: centerEntity, 
          symbolSize: 40,
          itemStyle: { color: '#4caf50' }
        });
      }
      
      // 添加相关实体
      entities.forEach(item => {
        const entity = item.entity;
        const relation = item.relation;
        
        if (!entity) return;
        
        // 添加实体节点（避免重复）
        if (!nodeMap.has(entity)) {
          nodeMap.set(entity, { 
            id: entity, 
            name: entity, 
            symbolSize: 25,
            itemStyle: { color: '#2196f3' }
          });
        }
        
        // 如果有中心实体，添加连线
        if (centerEntity) {
          links.push({
            source: centerEntity,
            target: entity,
            value: relation || '相关',
            lineStyle: { width: 2 }
          });
        }
      });
      
      // 转换为数组
      const nodes = Array.from(nodeMap.values());
      
      // 如果没有有效节点，返回null
      if (nodes.length === 0) {
        return null;
      }
      
      return { nodes, links };
    },

    /* 从问题中提取实体 */
    extractEntityFromQuestion() {
      const question = this.question;
      // 扩展实体列表，包含更多可能的农作物和植物名称
      const entities = [
        '水稻', '小麦', '玉米', '大豆', '高粱', '谷子',
        '早籼稻', '冬小麦', '春小麦', '黄玉米', '白玉米',
        'Wheat', 'Soybean', 'corn', 'rice',
        '碳汇', '植物界', '禾本科', '豆科',
        'Alfalfa', 'Banana', 'Lemon', 'Watermelon', 'ginseng'
      ];
      
      for (let entity of entities) {
        if (question.includes(entity)) {
          return entity;
        }
      }
      
      return null;
    },

    /* 复制答案 */
    copyAns() {
      navigator.clipboard.writeText(this.answer)
      this.$message.success('已复制')
    }
  }
}
</script>

<style scoped>
.qa-container {
  display: flex;
  gap: 24px;
  padding: 24px;
  min-height: 100vh;
  background: rgba(255, 255, 255, 1);
}

/* === 左侧提问 === */
.ask-panel {
  width: 380px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}
.ask-panel h3 {
  margin: 0 0 16px;
  font-size: 22px;
  color: #2e7d32;
}
.hot-tags {
  margin-top: 12px;
}
.tag {
  display: inline-block;
  margin: 4px 6px 4px 0;
  padding: 4px 10px;
  background: #e8f5e9;
  color: #2f7c31;
  border-radius: 4px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.2s;
}
.tag:hover {
  background: #c8e6c9;
}

/* === 右侧答案+图谱 === */
.answer-panel {
  flex: 1;
}
.answer-card,
.graph-card {
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  border-radius: 12px;
  padding: 16px 20px;
  margin-bottom: 20px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}
.answer-txt {
  line-height: 1.8;
  color: #333;
}
.copy-btn {
  float: right;
  margin-top: -8px;
}
.empty {
  text-align: center;
  color: #fff;
  opacity: 0.8;
  padding-top: 120px;
  font-size: 18px;
}
</style>