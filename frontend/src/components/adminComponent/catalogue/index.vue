<template>
  <div
    class="container"
    style="padding: 0; overflow-x: hidden; overflow-y: hidden"
  >
    <div class="search" style="line-height: 30px">
      <a style="padding: 10px">@农作物目录管理</a>
      <button
        style="float: right"
        class="btn btn-success"
        @click="showAddDialog"
        >添加</button
      >
      <div
        class="input-group col-md-12"
        style="float: right; width: 350px; padding-right: 50px"
      >
        <div class="input-group-btn">
          <input
            class="form-control"
            type="text"
            v-model="searchKeyword"
            placeholder="请输入关键字"
            @keyup.enter="searchData"
          />
          <button class="btn btn-primary" type="button" @click="searchData">
            查询
          </button>
        </div>
      </div>
    </div>
    <div class="width:100%" style="text-align: center">
      <table class="table table-bordered">
        <thead>
          <tr>
            <th>#</th>
            <th>名称</th>
            <th>链接</th>
            <th>父节点ID</th>
            <th th:if="${session.user.role==0}">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, index) in filteredList" :key="item.id">
            <th scope="row">{{ index + 1 }}</th>
            <td>{{ item.title }}</td>
            <td style="max-width: 200px; overflow-x: hidden">{{ item.url }}</td>
            <td>{{ item.pid }}</td>
            <td>
              <button class="btn btn-sm btn-warning" style="margin-right: 5px;" @click="editItem(item)">修改</button>
              <button class="btn btn-sm btn-danger" @click="deleteItem(item.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
import '@/assets/css/global-table.css'   // 全局表格样式
import "@/assets/css/bootstrap.min.css"
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import { adminAuthHeaders } from '@/utils/adminAuth.js'

export default {
  name:'cataloguePages',
  data() {
    return {
      searchKeyword: '',
      catalogueList: []
    };
  },
  async mounted() {
    await this.reload()
  },
  computed: {
    filteredList() {
      if (!this.searchKeyword) return this.catalogueList;
      return this.catalogueList.filter(item => 
        item.title.includes(this.searchKeyword) ||
        item.url.includes(this.searchKeyword)
      );
    }
  },
  methods: {
    async reload() {
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.ADMIN_CATALOGUE_LIST}`, { headers: adminAuthHeaders() })
        this.catalogueList = data || []
      } catch (e) {
        alert('加载失败：请使用管理员账号登录并确认后端已启动')
      }
    },
    searchData() {},
    async showAddDialog() {
      const title = prompt('请输入名称：');
      if (!title) return;
      const url = prompt('请输入链接：');
      if (!url) return;
      const pid = prompt('请输入父节点ID：');
      if (!pid) return;
      try {
        await axios.post(`${API_BASE}${API_PATHS.ADMIN_CATALOGUE}`, {
          pid: parseInt(pid, 10),
          title,
          url,
          sortOrder: 0,
        }, { headers: adminAuthHeaders() })
        await this.reload()
        alert('添加成功！');
      } catch (e) {
        alert('添加失败')
      }
    },
    async editItem(item) {
      const title = prompt('请输入名称：', item.title);
      if (title === null) return;
      const url = prompt('请输入链接：', item.url);
      if (url === null) return;
      const pid = prompt('请输入父节点ID：', String(item.pid));
      if (pid === null) return;
      try {
        await axios.put(`${API_BASE}${API_PATHS.ADMIN_CATALOGUE}/${item.id}`, {
          pid: parseInt(pid, 10),
          title,
          url,
          sortOrder: 0,
        }, { headers: adminAuthHeaders() })
        await this.reload()
        alert('修改成功！');
      } catch (e) {
        alert('修改失败')
      }
    },
    async deleteItem(id) {
      if (!confirm('确定要删除这条目录吗？')) return
      try {
        await axios.delete(`${API_BASE}${API_PATHS.ADMIN_CATALOGUE}/${id}`, { headers: adminAuthHeaders() })
        await this.reload()
        alert('删除成功！');
      } catch (e) {
        alert('删除失败')
      }
    }
  }
};
</script>

<style>
</style>