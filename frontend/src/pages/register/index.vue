<template>
  <div class="box">
    <form @submit.prevent="register">
      <div class="logo-container">
        <img class="register-logo" src="@/assets/image/brand-logo.png" alt="智禾碳枢 Logo" />
        <div class="brand-copy">
          <div class="brand-title">智禾碳枢</div>
          <div class="brand-subtitle">Agricultural Carbon Intelligence Platform</div>
        </div>
      </div>
      <h3>用户注册</h3>
      <div class="inputBox">
        <input
          v-model="account"
          id="account"
          name="account"
          type="text"
          required
        />
        <span id="account-mess">账号</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          v-model="password"
          id="password"
          name="password"
          type="password"
          required
        />
        <span id="password-mess">密码</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          v-model="repeatPassword"
          id="repeatpassword"
          name="repeatpassword"
          type="password"
          required
        />
        <span id="repeatpassword-mess">确认密码</span>
        <i></i>
      </div>
      <div class="links">
        <a href="#">忘记密码?</a>
        <a @click.prevent="navigator_login()">返回登录</a>
      </div>
      <input type="submit" value="提交注册" />
    </form>
  </div>
</template>

<script>
import axios from "axios";
import { API_BASE } from "@/config/api.js";

export default {
  name: "registerPages",
  data() {
    return {
      account: "",
      password: "",
      repeatPassword: "",
    };
  },
  methods: {
    async register() {
      if (this.account === "") {
        alert("请输入账号！");
        return;
      }

      var reg_username = /^\w{4,10}$/;
      if (!reg_username.test(this.account)) {
        alert("账号格式不正确！需要4-10位字母、数字或下划线");
        return;
      }

      try {
        const { data: checkResp } = await axios.get(
          `${API_BASE}/api/v1/users/check`,
          { params: { account: this.account } }
        );
        if (checkResp.code !== 0) {
          alert(checkResp.message || "账号校验失败");
          return;
        }
        if (!checkResp.data || !checkResp.data.available) {
          alert("账号已存在！");
          return;
        }
      } catch (error) {
        console.error("检查账号错误:", error);
        alert(
          "账号校验异常：" +
            (error.response?.data?.message || error.message || "网络错误")
        );
        return;
      }

      if (this.password === "") {
        alert("请输入密码！");
        return;
      }

      var reg_password = /^\w{6,12}$/;
      if (!reg_password.test(this.password)) {
        alert("密码格式不正确！需要6-12位字母、数字或下划线");
        return;
      }

      if (!this.repeatPassword) {
        alert("请输入确认密码！");
        return;
      }

      if (this.password !== this.repeatPassword) {
        alert("两次密码不一致！");
        return;
      }

      try {
        const { data: regResp } = await axios.post(
          `${API_BASE}/api/v1/auth/register`,
          {
            account: this.account,
            password: this.password,
          }
        );
        if (regResp.code === 0) {
          alert("注册成功");
          this.$router.push("/login");
        } else {
          alert(regResp.message || "注册失败，请重试");
          this.password = "";
          this.repeatPassword = "";
        }
      } catch (error) {
        console.error("注册请求失败:", error);
        const msg = error.response?.data?.message;
        alert("注册请求失败：" + (msg || error.message || "网络错误"));
      }
    },
    navigator_login() {
      this.$router.push("/login");
    },
  },
};
</script>

<style>
/* 全局样式，不使用 scoped */
@import "@/assets/css/style1.css";
</style>

<style scoped>
.logo-container {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin: 4px 0 22px;
}

.register-logo {
  width: 68px;
  height: 68px;
  object-fit: contain;
  flex-shrink: 0;
}

.brand-copy {
  text-align: left;
}

.brand-title {
  color: #0f5d36;
  font-size: 26px;
  line-height: 1.1;
  font-weight: 800;
  letter-spacing: 1px;
}

.brand-subtitle {
  margin-top: 8px;
  color: #3e8a4a;
  font-size: 11px;
  line-height: 1.4;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

h3 {
  margin-bottom: 6px;
}
</style>
