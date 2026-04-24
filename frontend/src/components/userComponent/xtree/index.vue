<template>
  <div style="overflow-x: hidden; overflow-y: hidden; height: 100vh;" class="bod">
    <div style="width: 25%; border-right: 1px solid #eee; float: left; height: 900px; overflow-y: auto; background: #f8f8f8;">
      <div style="padding: 20px;">
        <h3 style="margin: 0 0 20px 0; color: #2c5f2d; font-size: 18px;">农业目录</h3>
        <div v-for="category in treeData" :key="category.id">
          <div 
            @click="toggleCategory(category)"
            style="padding: 10px; margin-bottom: 5px; background: white; border-radius: 4px; cursor: pointer; font-weight: bold; color: #333;"
            :style="{ background: expandedCategories.includes(category.id) ? '#e8f5e9' : 'white' }"
          >
            <span style="margin-right: 8px;">{{ expandedCategories.includes(category.id) ? '▼' : '▶' }}</span>
            {{ category.title }}
          </div>
          <div v-show="expandedCategories.includes(category.id)" style="padding-left: 20px;">
            <div 
              v-for="item in category.children" 
              :key="item.id"
              @click="selectItem(item)"
              style="padding: 8px 10px; margin-bottom: 3px; background: white; border-radius: 4px; cursor: pointer; color: #666;"
              :style="{ background: selectedId === item.id ? '#97bf0d' : 'white', color: selectedId === item.id ? 'white' : '#666' }"
            >
              📄 {{ item.title }}
            </div>
          </div>
        </div>
      </div>
    </div>
    <div style="width: 74%; float: left; padding: 20px; overflow-y: auto; height: 900px; background: #fff;">
      <div v-if="selectedContent" v-html="selectedContent" style="background: white; padding: 20px;"></div>
      <div v-else style="text-align: center; padding: 200px 0; color: #999;">
        <h3 style="color: #999;">请从左侧选择查看内容</h3>
        <p>点击左侧目录树中的作物名称查看详细信息</p>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export default {
  name: 'xtree',
  data() {
    return {
      treeData: [],
      selectedContent: "",
      selectedId: null,
      expandedCategories: []
    };
  },
  async mounted() {
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CATALOGUE_TREE}`)
      if (!data.tree || !data.tree.length) {
        this.$message.warning('目录树为空，请检查后端是否已灌库')
        return
      }
      this.treeData = data.tree
      this.expandedCategories = [data.tree[0].id]
    } catch (e) {
      console.error(e)
      this.$message.error('目录数据加载失败')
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
      if (item.content) {
        this.selectedContent = item.content;
      } else {
        this.selectedContent = `
          <div style="text-align: center; padding: 50px;">
            <h3>${item.title}</h3>
            <p style="color: #999;">暂无详细内容</p>
          </div>
        `;
      }
    }
  }
};
</script>

<style lang="less" scoped>
.bod {
  font-family: 'Microsoft YaHei', Arial, sans-serif;
}
</style>
