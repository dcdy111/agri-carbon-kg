<template>
  <div class="box">
    <form @submit.prevent="login2">
      <div class="logo-container">
        <img class="login-logo" src="@/assets/image/brand-logo.png" alt="智禾碳枢 Logo" />
        <div class="brand-copy">
          <div class="brand-title">智禾碳枢</div>
          <div class="brand-subtitle">Agricultural Carbon Intelligence Platform</div>
        </div>
      </div>

      <div class="inputBox">
        <input
          type="text"
          required="required"
          id="account"
          name="account"
          v-model="login.account"
        />
        <span>账号</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          type="password"
          id="password"
          name="password"
          required="required"
          v-model="login.password"
        />
        <span>密码</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          type="text"
          id="input"
          required="required"
          ref="getValue"
          v-model="login.code"
        />
        <span>验证码</span>
        <i></i>
      </div>
      <div class="links1">
        <canvas
          id="myCanvas"
          ref="captchaCanvas"
          class="captcha-canvas"
          width="112"
          height="40"
          title="看不清，点击更换验证码"
          @click="clickCanvs"
        ></canvas>
        <span class="captcha-hint">看不清，更换验证码</span>
      </div>
      <div class="links">
        <a href="#">忘记密码?</a>
        <a @click.prevent="navigate_register()">用户注册</a>
      </div>
      <input
        type="submit"
        value="登录"
        class="submitBtn"
      />
    </form>
  </div>
</template>

<script>
import Verification from "@/utils/captcha.js";
import axios from "axios";
import { API_BASE } from "@/config/api.js";

export default {
  name: "loginPages",

  data() {
    return {
      verificationInstance: null,
      login: {
        account: "",
        password: "",
        code: "",
      },
    };
  },

  methods: {
    async login2() {
      if (!this.login.account) return alert("请输入账号");
      if (!this.login.password) return alert("请输入密码");
      if (!this.login.code) return alert("请输入验证码");

      if (!this.verificationInstance || !this.verificationInstance.code) {
        alert("验证码未加载，请刷新验证码后重试");
        return;
      }

      if (
        this.login.code.toLowerCase() !==
        this.verificationInstance.code.toLowerCase()
      ) {
        alert("验证码错误");
        return;
      }

      try {
        const { data: resp } = await axios.post(`${API_BASE}/api/v1/auth/login`, {
          account: this.login.account.trim(),
          password: this.login.password,
        });

        if (resp.code !== 0 || !resp.data || !resp.data.user || !resp.data.user.id) {
          alert(resp.message || "账号或密码错误");
          return;
        }

        const d = resp.data;
        const u = d.user;

        alert("登录成功");

        if (d.accessToken) {
          sessionStorage.setItem("access_token", d.accessToken);
        }

        sessionStorage.setItem("user_id", String(u.id));
        sessionStorage.setItem("user_name", u.realname || u.account);
        sessionStorage.setItem("user_account", u.account);

        console.log("即将跳转到用户首页: /userhome/welcome");
        window.location.href = '/#/userhome/welcome';

      } catch (error) {
        console.error("登录错误:", error);
        const msg =
          error.response?.data?.message ||
          (typeof error.response?.data === "string"
            ? error.response.data
            : null);
        alert("登录失败：" + (msg || "服务连接失败"));
      }
    },

    clickCanvs() {
      const el = this.$refs.captchaCanvas;
      if (!el) return;
      if (!this.verificationInstance) {
        this.verificationInstance = new Verification(el);
      }
      this.verificationInstance.init();
    },

    navigate_register() {
      this.$router.push({
        name: "register",
        params: { account: this.login.account },
      });
      console.log(this.login.account);
    },

    navigate_users() {
      this.$router.push({ name: "welcome" });
    },
  },

  mounted() {
    this.$nextTick(() => {
      const el = this.$refs.captchaCanvas;
      if (!el) return;
      this.verificationInstance = new Verification(el);
      this.verificationInstance.init();
    });
  },
};
</script>

<style lang="less">
/* 全局样式，不使用 scoped */
@import "@/assets/css/style1.css";
</style>

<style lang="less" scoped>
/* 组件私有样式 */
.logo-container {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  text-align: center;
  margin-bottom: 30px;
  margin-top: 10px;
}

.login-logo {
  width: 74px;
  height: 74px;
  object-fit: contain;
  flex-shrink: 0;
}

.brand-copy {
  text-align: left;
}

.brand-title {
  color: #0f5d36;
  font-size: 28px;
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

.captcha-canvas {
  display: block;
  flex-shrink: 0;
  width: 112px;
  height: 40px;
  cursor: pointer;
  border: 1px solid #dee2e6;
  border-radius: 4px;
  vertical-align: middle;
}

.captcha-hint {
  color: #333;
  font-style: italic;
  font-size: 12px;
}
</style>
