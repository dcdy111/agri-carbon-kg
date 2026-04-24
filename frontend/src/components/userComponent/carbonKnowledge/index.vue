<template>
  <div class="carbon-knowledge-container">
    <div class="page-header">
      <div class="header-icon">📘</div>
      <div class="header-text">
        <h2>碳效知识</h2>
        <p>了解农业碳汇、碳排放、碳足迹等专业知识</p>
      </div>
    </div>

    <div class="knowledge-content">
      <!-- 左侧目录 -->
      <div class="left-panel">
        <div class="left-inner">
          <div v-for="category in treeData" :key="category.id">
            <div
              @click="toggleCategory(category)"
              class="cat-item"
              :class="{ active: expandedCategories.includes(category.id) }"
            >
              <span class="arrow">{{ expandedCategories.includes(category.id) ? '▼' : '▶' }}</span>
              <span class="cat-title">{{ category.title }}</span>
            </div>

            <div v-show="expandedCategories.includes(category.id)" class="child-wrap">
              <div
                v-for="item in category.children"
                :key="item.id"
                @click="selectItem(item)"
                class="child-item"
                :class="{ active: selectedId === item.id }"
              >
                <span class="child-dot"></span>
                {{ item.title }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧内容 -->
      <div class="right-panel">
        <div v-if="selectedItem" class="content-wrap">
          <h2 class="term-title">{{ selectedItem.title }}</h2>

          <!-- 通俗解释卡片 -->
          <div class="simple-box">
            <div class="simple-header">
              <span class="simple-icon">💡</span>
              <h4>通俗解释</h4>
            </div>
            <p>{{ getSimpleExplain(selectedItem.title) }}</p>
          </div>

          <!-- 详细内容 -->
          <div v-if="selectedContent" v-html="selectedContent" class="detail-html"></div>

          <!-- 趣味故事 -->
          <div v-if="currentStory" class="story-box">
            <div class="story-header">
              <span class="story-icon">📖</span>
              <h4>{{ currentStory.storyTitle }}</h4>
            </div>
            <p class="story-scene">{{ currentStory.scene }}</p>

            <div class="choice-list">
              <button
                v-for="(choice, idx) in currentStory.choices"
                :key="idx"
                class="choice-btn"
                :disabled="storyResult !== null"
                @click="chooseStory(choice)"
              >
                <span class="choice-label">{{ choice.label }}</span>
                <span class="choice-text">{{ choice.result }}</span>
              </button>
            </div>

            <div v-if="storyResult" class="story-result" :class="storyResult.good ? 'good' : 'warn'">
              <p><strong>结果：</strong>{{ storyResult.result }}</p>
              <p><strong>解释：</strong>{{ storyResult.explain }}</p>
            </div>

            <button v-if="storyResult" class="reset-btn" @click="resetStory">🔄 再玩一次</button>
          </div>
        </div>

        <div v-else class="empty-wrap">
          <div class="empty-icon">📚</div>
          <h3>请从左侧选择碳效知识词条</h3>
          <p>点击分类下的术语可查看详细解释与应用场景，并体验“分支选择”小故事。</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'carbonKnowledge',
  data() {
    return {
      selectedContent: '',
      selectedId: null,
      selectedItem: null,
      expandedCategories: [],
      treeData: [],
      simpleExplainMap: {},
      storyResult: null,
      storyMap: {}
    };
  },
  async mounted() {
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_KNOWLEDGE}`)
      if (!data.tree || !data.tree.length) {
        this.$message.warning('碳效知识树为空，请检查数据库是否已灌库')
        return
      }
      this.treeData = data.tree
      this.expandedCategories = [data.tree[0].id]
      if (data.simpleExplains) {
        this.simpleExplainMap = data.simpleExplains
      }
      if (data.stories) {
        const m = {}
        Object.keys(data.stories).forEach((k) => {
          m[Number(k)] = data.stories[k]
        })
        this.storyMap = m
      }
    } catch (e) {
      console.error(e)
      this.$message.error('碳效知识数据加载失败')
    }
  },
  computed: {
    currentStory() {
      return this.storyMap[this.selectedId] || null;
    }
  },
  methods: {
    toggleCategory(category) {
      const index = this.expandedCategories.indexOf(category.id);
      if (index > -1) {
        this.expandedCategories.splice(index, 1);
      } else {
        this.expandedCategories.push(category.id);
      }
    },
    selectItem(item) {
      this.selectedId = item.id;
      this.selectedItem = item;
      this.storyResult = null;
      this.selectedContent = item.content || `
        <div style="text-align: center; padding: 40px;">
          <p style="color: #9aae9a;">暂无详细内容</p>
        </div>
      `;
    },
    chooseStory(choice) {
      this.storyResult = {
        good: !!choice.good,
        result: choice.feedback,
        explain: choice.explain
      };
    },
    resetStory() {
      this.storyResult = null;
    },
    getSimpleExplain(title) {
      if (this.simpleExplainMap && this.simpleExplainMap[title]) {
        return this.simpleExplainMap[title]
      }
      return '（后端未返回该词条的通俗解释，请查看下方正式说明。）'
    }
  }
};
</script>

<style scoped>
.carbon-knowledge-container {
  height: 100%;
  min-height: calc(100vh - 63px);
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  padding: 20px;
}

/* 页面头部 */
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

/* 内容区 */
.knowledge-content {
  display: flex;
  gap: 20px;
  min-height: calc(100vh - 160px);
}

/* 左侧目录 */
.left-panel {
  width: 300px;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  overflow-y: auto;
  flex-shrink: 0;
}

.left-inner {
  padding: 20px;
}

.cat-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  margin-bottom: 6px;
  background: #f8faf8;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  font-weight: 600;
  color: #333;
}

.cat-item:hover {
  background: #e8f0e8;
}

.cat-item.active {
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  color: white;
}

.arrow {
  font-size: 12px;
}

.cat-title {
  flex: 1;
}

.child-wrap {
  padding-left: 16px;
  margin-bottom: 12px;
}

.child-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  margin-bottom: 4px;
  border-radius: 10px;
  cursor: pointer;
  color: #5a6e5a;
  font-size: 13px;
  transition: all 0.2s;
}

.child-item:hover {
  background: #e8f0e8;
  color: #2d5a3b;
}

.child-item.active {
  background: #2d5a3b;
  color: white;
}

.child-dot {
  width: 6px;
  height: 6px;
  background: #b0c4b0;
  border-radius: 50%;
}

.child-item.active .child-dot {
  background: white;
}

/* 右侧内容 */
.right-panel {
  flex: 1;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  overflow-y: auto;
}

.content-wrap {
  padding: 24px;
}

.term-title {
  margin: 0 0 20px 0;
  font-size: 24px;
  font-weight: 600;
  color: #2d5a3b;
  padding-bottom: 12px;
  border-bottom: 2px solid #e0ece0;
}

/* 通俗解释卡片 */
.simple-box {
  background: linear-gradient(135deg, #f0f7f0, #e8f0e8);
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 24px;
}

.simple-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.simple-icon {
  font-size: 24px;
}

.simple-box h4 {
  margin: 0;
  font-size: 16px;
  color: #2d5a3b;
}

.simple-box p {
  margin: 0;
  line-height: 1.7;
  color: #4a5a4a;
  font-size: 14px;
}

/* 详细内容 */
.detail-html {
  margin-bottom: 24px;
  line-height: 1.8;
  color: #444;
  font-size: 14px;
}

.detail-html :deep(h3) {
  color: #2d5a3b;
  margin: 16px 0 8px;
}

.detail-html :deep(p) {
  margin: 0 0 12px;
}

/* 趣味故事 */
.story-box {
  background: #f8faf8;
  border-radius: 20px;
  padding: 24px;
  margin-top: 16px;
}

.story-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}

.story-icon {
  font-size: 24px;
}

.story-box h4 {
  margin: 0;
  font-size: 18px;
  color: #2d5a3b;
}

.story-scene {
  background: white;
  padding: 16px;
  border-radius: 12px;
  margin: 0 0 20px 0;
  color: #5a6e5a;
  font-size: 14px;
  border-left: 3px solid #2d5a3b;
}

.choice-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 20px;
}

.choice-btn {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: white;
  border: 1px solid #e0ece0;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: left;
}

.choice-btn:hover:enabled {
  border-color: #2d5a3b;
  background: #f0f7f0;
  transform: translateX(4px);
}

.choice-label {
  width: 32px;
  height: 32px;
  background: #e8f0e8;
  color: #2d5a3b;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 14px;
}

.choice-btn:hover .choice-label {
  background: #2d5a3b;
  color: white;
}

.choice-text {
  flex: 1;
  font-size: 13px;
  color: #5a6e5a;
}

.story-result {
  margin-top: 16px;
  padding: 16px;
  border-radius: 12px;
}

.story-result.good {
  background: #e8f7ea;
  border: 1px solid #b9e3be;
}

.story-result.warn {
  background: #fff6e8;
  border: 1px solid #f3d39a;
}

.story-result p {
  margin: 0 0 8px;
  font-size: 14px;
}

.story-result p:last-child {
  margin-bottom: 0;
}

.reset-btn {
  margin-top: 16px;
  padding: 8px 20px;
  background: linear-gradient(135deg, #2d5a3b, #1a3a25);
  color: white;
  border: none;
  border-radius: 30px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.reset-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(45, 90, 59, 0.3);
}

/* 空状态 */
.empty-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  text-align: center;
  padding: 60px;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 20px;
  opacity: 0.5;
}

.empty-wrap h3 {
  margin: 0 0 8px;
  color: #5a7a5a;
  font-size: 18px;
}

.empty-wrap p {
  margin: 0;
  color: #9aae9a;
  font-size: 14px;
}

/* 滚动条 */
.left-panel::-webkit-scrollbar,
.right-panel::-webkit-scrollbar {
  width: 4px;
}

.left-panel::-webkit-scrollbar-track,
.right-panel::-webkit-scrollbar-track {
  background: #e8ece8;
}

.left-panel::-webkit-scrollbar-thumb,
.right-panel::-webkit-scrollbar-thumb {
  background: #b0c4b0;
  border-radius: 4px;
}
</style>