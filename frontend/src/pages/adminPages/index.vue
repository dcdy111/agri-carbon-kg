<template>
  <div class="admin-layout">

    <!-- ⭐ 管理员导航栏 ⭐ -->
    <div class="top-nav">
      <div class="left">
        <img class="system-logo" src="@/assets/image/logo1.png" alt="logo" />
        <span class="system-text">碳索绿径 - 管理后台</span>
      </div>

      <div class="right">
        <router-link to="/adminhome/catalogue">农业目录管理</router-link>
        <router-link to="/adminhome/carbon">碳汇数据管理</router-link>
        <router-link to="/adminhome/knowledge">农作物分类管理</router-link>
        <router-link to="/adminhome/crops">农作物知识管理</router-link>
        <router-link to="/adminhome/user">用户管理</router-link>
        <a @click="logout">退出</a>
      </div>
    </div>

    <main class="main-container">
      <router-view :key="$route.fullPath" />
    </main>
  </div>
</template>

<script>
export default {
  name: "adminPages",
  methods: {
    logout() {
      // 清除所有用户登录信息
      sessionStorage.removeItem("user_id");       // 最关键：路由守卫判断的字段
      sessionStorage.removeItem("user_role");
      sessionStorage.removeItem("token");
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("username");
      // 跳转到登录页
      this.$router.replace("/login").catch(() => {
        window.location.href = "/#/login";
      });
    }
  }
};
</script>

<style scoped>
/* 顶部导航整体 */
.top-nav {
  width: 100%;
  height: 63px;              /* 稍微拉高，让字号更协调 */
  background: rgba(57, 191, 86, 1);
  color: #fefdf0ff;

  display: flex;
  align-items: center;
  justify-content: space-between;

  padding: 0 30px;
  position: fixed;
  top: 0;
  left: 0;
  z-index: 100;

  font-size: 20px !important;     /* 字体增大 */
  line-height: 24px !important;   /* 行高随之调大 */
  font-weight: 600 !important;
}

.left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.system-logo {
  height: 44px;
}

.system-text {
  font-size: 22px;
  font-weight: 600;
}

.top-nav a {
  color: #fff;
  margin-left: 18px;
  padding: 6px 12px;
  border-radius: 14px;
  text-decoration: none;
  transition: 0.15s;
  cursor: pointer;
}

.top-nav a.router-link-active,
.top-nav a:hover {
  background: rgba(44, 126, 75, 0.85);
}

.main-container {
  padding-top: 63px;
}

.main-container.full {
  padding-top: 0;
}
</style>