<template>
  <div
    class="container"
    style="padding: 0; overflow-x: hidden; overflow-y: hidden"
  >
    <hr />
    <div class="search" style="line-height: 30px">
      <a style="padding: 10px">@用户管理</a>
      <button style="float: right" class="btn btn-success" @click="showAddDialog"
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
            <th>账号</th>
            <th>姓名</th>
            <!--            <th>证件号码</th>-->
            <th>年龄</th>
            <!-- <th>性别</th> -->
            <th>手机号</th>
            <th>地址</th>
            <!--  <th>角色</th>
            <th>状态</th> -->
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, index) in filteredList" :key="item.id">
            <th scope="row">{{ index + 1 }}</th>
            <td>{{ item.account }}</td>
            <td>{{ item.realname }}</td>
            <td>{{ item.age }}</td>
            <td>{{ item.phone }}</td>
            <td>{{ item.address }}</td>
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
          <a th:href="'/user/list?pageNum=0'">首页</a>
        </li>
        <!-- 上一页 -->
        <li th:if="${items.hasPrevious()}">
          <a
            th:href="'/user/list?pageNum=' + ${items.previousPageable().getPageNumber()}"
            th:text="上一页"
          ></a>
        </li>
        <!-- 中间页 -->
        <li
          th:each="pageNum:${#numbers.sequence(0, items.getTotalPages() - 1)}"
        >
          <a
            th:href="'/user/list?pageNum=' + ${pageNum}"
            th:text="${pageNum + 1}"
            th:if="${pageNum ne items.pageable.getPageNumber()}"
          ></a>
          <a
            th:href="'/user/list?pageNum=' + ${pageNum}"
            th:text="${pageNum + 1}"
            th:if="${pageNum eq items.pageable.getPageNumber()}"
            th:style="'font-weight:bold;background: #6faed9;'"
          ></a>
        </li>
        <!-- 下一页 -->
        <li th:if="${items.hasNext()}">
          <a
            th:href="'/user/list?pageNum=' + ${items.nextPageable().getPageNumber()}"
            th:text="下一页"
          ></a>
        </li>
        <!-- 尾页 -->
        <li>
          <a th:href="'/user/list?pageNum=' + ${items.getTotalPages() - 1}"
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
  name: "userListPages",
  data() {
    return {
      searchKeyword: '',
      userList: []
    };
  },
  async mounted() {
    await this.reload()
  },
  computed: {
    filteredList() {
      if (!this.searchKeyword) return this.userList;
      return this.userList.filter(item => 
        item.account.includes(this.searchKeyword) ||
        item.realname.includes(this.searchKeyword) ||
        item.phone.includes(this.searchKeyword)
      );
    }
  },
  methods: {
    async reload() {
      try {
        const { data } = await axios.get(`${API_BASE}${API_PATHS.ADMIN_USERS_LIST}`, { headers: adminAuthHeaders() })
        this.userList = data || []
      } catch (e) {
        alert('加载失败')
      }
    },
    searchData() {},
    async showAddDialog() {
      const account = prompt('请输入账号：');
      if (!account) return;
      const password = prompt('请输入密码：');
      if (!password) return;
      const realname = prompt('请输入姓名：');
      if (!realname) return;
      const age = prompt('请输入年龄：');
      if (!age) return;
      const phone = prompt('请输入手机号：');
      if (!phone) return;
      const address = prompt('请输入地址：');
      if (!address) return;
      const role = prompt('角色 USER/ADMIN（默认USER）：') || 'USER'
      try {
        await axios.post(`${API_BASE}${API_PATHS.ADMIN_USERS}`, {
          account,
          password,
          realname,
          age: parseInt(age, 10),
          phone,
          address,
          role: role.toUpperCase(),
        }, { headers: adminAuthHeaders() })
        await this.reload()
        alert('添加成功！');
      } catch (e) {
        alert('添加失败（账号可能已存在）')
      }
    },
    async editItem(item) {
      const realname = prompt('请输入姓名：', item.realname);
      if (realname === null) return;
      const age = prompt('请输入年龄：', String(item.age || ''));
      if (age === null) return;
      const phone = prompt('请输入手机号：', item.phone);
      if (phone === null) return;
      const address = prompt('请输入地址：', item.address);
      if (address === null) return;
      const role = prompt('角色 USER/ADMIN/GOV（留空不改）：')
      const status = prompt('状态 ACTIVE/DISABLED（留空不改）：')
      const body = {
        realname,
        age: parseInt(age, 10),
        phone,
        address,
      }
      if (role) body.role = role.toUpperCase()
      if (status) body.status = status.toUpperCase()
      try {
        await axios.put(`${API_BASE}${API_PATHS.ADMIN_USERS}/${item.id}`, body, { headers: adminAuthHeaders() })
        await this.reload()
        alert('修改成功！');
      } catch (e) {
        alert('修改失败')
      }
    },
    async deleteItem(id) {
      if (!confirm('确定要删除该用户吗？')) return
      try {
        await axios.delete(`${API_BASE}${API_PATHS.ADMIN_USERS}/${id}`, { headers: adminAuthHeaders() })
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