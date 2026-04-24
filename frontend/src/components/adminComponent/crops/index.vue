<template>
  <div
    class="container"
    style="padding: 0; overflow-x: hidden; overflow-y: hidden"
  >
    <div class="search" style="line-height: 30px">
      <a style="padding: 10px">@碳汇信息管理</a>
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
            <th>实体名</th>
            <th>属性说明</th>
            <th>实体关系</th>
            <th>关联实体</th>
            <th th:if="${session.user.role==0}">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, index) in filteredList" :key="item.id">
            <th scope="row">{{ index + 1 }}</th>
            <td>{{ item.cname }}</td>
            <td>{{ item.property }}</td>
            <td>{{ item.rship }}</td>
            <td>{{ item.pname }}</td>
            <td>
              <button class="btn btn-sm btn-warning" style="margin-right: 5px;" @click="editItem(item)">修改</button>
              <button class="btn btn-sm btn-danger" @click="deleteItem(item.id)">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="modal-footer">
      <ul class="pagination pagination-sm">
        <!-- 首页 -->
        <li>
          <a th:href="'/crops/list?pageNum=0'">首页</a>
        </li>
        <!-- 上一页 -->
        <li th:if="${items.hasPrevious()}">
          <a
            th:href="'/crops/list?pageNum=' + ${items.previousPageable().getPageNumber()}"
            th:text="上一页"
          ></a>
        </li>
        <!-- 中间页 -->
        <li
          th:each="pageNum:${#numbers.sequence(0, items.getTotalPages() - 1)}"
        >
          <a
            th:href="'/crops/list?pageNum=' + ${pageNum}"
            th:text="${pageNum + 1}"
            th:if="${pageNum ne items.pageable.getPageNumber()}"
          ></a>
          <a
            th:href="'/crops/list?pageNum=' + ${pageNum}"
            th:text="${pageNum + 1}"
            th:if="${pageNum eq items.pageable.getPageNumber()}"
            th:style="'font-weight:bold;background: #6faed9;'"
          ></a>
        </li>
        <!-- 下一页 -->
        <li th:if="${items.hasNext()}">
          <a
            th:href="'/crops/list?pageNum=' + ${items.nextPageable().getPageNumber()}"
            th:text="下一页"
          ></a>
        </li>
        <!-- 尾页 -->
        <li>
          <a th:href="'/crops/list?pageNum=' + ${items.getTotalPages() - 1}"
            >尾页</a
          >
        </li>
        <li>
          <a>总条数:[[${total}]]</a>
        </li>
      </ul>
    </div>
  </div>
</template>

<script>
import "@/assets/css/bootstrap.min.css";
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import { adminAuthHeaders } from '@/utils/adminAuth.js'

export default {
  name: "cropsPages",
  data() {
    return {
      searchKeyword: '',
      kgDomain: 'crops',
      cropsList: []
    };
  },
  async mounted() {
    await this.reload()
  },
  computed: {
    filteredList() {
      if (!this.searchKeyword) return this.cropsList;
      return this.cropsList.filter(item => 
        item.cname.includes(this.searchKeyword) ||
        item.pname.includes(this.searchKeyword) ||
        item.property.includes(this.searchKeyword)
      );
    }
  },
  methods: {
    async reload() {
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.ADMIN_KG_LIST}`, {
          params: { domain: this.kgDomain },
          headers: adminAuthHeaders(),
        })
        this.cropsList = data || []
      } catch (e) {
        alert('加载失败')
      }
    },
    searchData() {},
    async showAddDialog() {
      const cname = prompt('请输入实体名：');
      if (!cname) return;
      const rship = prompt('请输入实体关系：');
      if (!rship) return;
      const pname = prompt('请输入关联实体：');
      if (!pname) return;
      const property = prompt('请输入属性说明：');
      if (!property) return;
      try {
        await axios.post(`${API_BASE}${API_PATHS.ADMIN_KG_FACTS}`, {
          domain: this.kgDomain,
          cname,
          rship,
          pname,
          property,
        }, { headers: adminAuthHeaders() })
        await this.reload()
        alert('添加成功！');
      } catch (e) {
        alert('添加失败')
      }
    },
    async editItem(item) {
      const cname = prompt('请输入实体名：', item.cname);
      if (cname === null) return;
      const rship = prompt('请输入实体关系：', item.rship);
      if (rship === null) return;
      const pname = prompt('请输入关联实体：', item.pname);
      if (pname === null) return;
      const property = prompt('请输入属性说明：', item.property);
      if (property === null) return;
      try {
        await axios.put(`${API_BASE}${API_PATHS.ADMIN_KG_FACTS}/${item.id}`, {
          domain: this.kgDomain,
          cname,
          rship,
          pname,
          property,
        }, { headers: adminAuthHeaders() })
        await this.reload()
        alert('修改成功！');
      } catch (e) {
        alert('修改失败')
      }
    },
    async deleteItem(id) {
      if (!confirm('确定要删除这条记录吗？')) return
      try {
        await axios.delete(`${API_BASE}${API_PATHS.ADMIN_KG_FACTS}/${id}`, { headers: adminAuthHeaders() })
        await this.reload()
        alert('删除成功！');
      } catch (e) {
        alert('删除失败')
      }
    }
  }
};
</script>

<style scoped>
th {
  text-align: center;
}
.container {
  /*background-color: rgba(155, 155, 155, 0.1);*/
}
</style>
