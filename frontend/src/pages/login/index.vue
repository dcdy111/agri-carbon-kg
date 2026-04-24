<template>
  <div class="box" style="margin-bottom: 150px; margin-right: 200px;">
    <form @submit.prevent="login2">
      <!-- 替换原来的 img 为 SVG Logo -->
      <div class="logo-container">
        <svg class="login-logo" viewBox="0 0 200 60" fill="none" xmlns="http://www.w3.org/2000/svg">
          <!-- 背景光晕 -->
          <defs>
            <linearGradient id="logoGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" style="stop-color:#065f46;stop-opacity:1" />
              <stop offset="50%" style="stop-color:#047857;stop-opacity:1" />
              <stop offset="100%" style="stop-color:#10b981;stop-opacity:1" />
            </linearGradient>
            <linearGradient id="iconGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" style="stop-color:#10b981" />
              <stop offset="100%" style="stop-color:#059669" />
            </linearGradient>
            <filter id="glow">
              <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
              <feMerge>
                <feMergeNode in="coloredBlur"/>
                <feMergeNode in="SourceGraphic"/>
              </feMerge>
            </filter>
          </defs>
          
          <!-- 图标部分：叶子 + 碳原子结构 -->
          <g transform="translate(5, 8)">
            <!-- 外圈光环 -->
            <circle cx="22" cy="22" r="20" stroke="url(#iconGrad)" stroke-width="1.5" fill="none" opacity="0.4"/>
            <circle cx="22" cy="22" r="16" stroke="url(#iconGrad)" stroke-width="1" fill="none" opacity="0.3"/>
            
            <!-- 中心碳原子六边形结构 -->
            <polygon points="22,10 29,14 29,22 22,26 15,22 15,14" stroke="#10b981" stroke-width="1.5" fill="rgba(16,185,129,0.15)" />
            
            <!-- 内部电子轨道 -->
            <ellipse cx="22" cy="18" rx="6" ry="3" stroke="#34d399" stroke-width="1" fill="none" transform="rotate(-30,22,18)"/>
            <ellipse cx="22" cy="18" rx="6" ry="3" stroke="#34d399" stroke-width="1" fill="none" transform="rotate(30,22,18)"/>
            
            <!-- 叶子 -->
            <path d="M22 26C18 30 12 32 10 28C8 24 14 22 18 20" stroke="#10b981" stroke-width="1.5" fill="none" stroke-linecap="round"/>
            <path d="M22 26C26 30 32 32 34 28C36 24 30 22 26 20" stroke="#10b981" stroke-width="1.5" fill="none" stroke-linecap="round"/>
            
            <!-- 中心发光点 -->
            <circle cx="22" cy="18" r="2.5" fill="#6ee7b7" filter="url(#glow)"/>
          </g>
          
          <!-- 文字部分：智禾碳枢 - 加深颜色 -->
          <g transform="translate(55, 15)">
            <text x="0" y="22" font-family="'Microsoft YaHei', 'PingFang SC', sans-serif" font-size="26" font-weight="800" fill="#065f46" letter-spacing="4">
              智禾碳枢
            </text>
            <text x="0" y="40" font-family="'Microsoft YaHei', 'PingFang SC', sans-serif" font-size="10" fill="#047857" opacity="0.9" letter-spacing="6">
              AGRI CARBON HUB
            </text>
          </g>
        </svg>
      </div>

      <div class="inputBox">
        <input
          type="text"
          required="required"
          id="account"
          name="account"
          v-model="login.account"
        />
        <span>UserName</span>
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
        <span>Password</span>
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
        <a @click.prevent="navigate_register()">进入注册界面</a>
      </div>
      <input
        type="submit"
        value="Login"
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
      if (!this.login.account) return alert("账号为空！");
      if (!this.login.password) return alert("密码为空！");
      if (!this.login.code) return alert("验证码为空！");

      if (!this.verificationInstance || !this.verificationInstance.code) {
        alert("验证码未加载，请点击验证码区域刷新后重试");
        return;
      }

      if (
        this.login.code.toLowerCase() !==
        this.verificationInstance.code.toLowerCase()
      ) {
        alert("验证码错误！");
        return;
      }

      try {
        const { data: resp } = await axios.post(`${API_BASE}/api/v1/auth/login`, {
          account: this.login.account.trim(),
          password: this.login.password,
        });

        if (resp.code !== 0 || !resp.data || !resp.data.user || !resp.data.user.id) {
          alert(resp.message || "账号或密码错误！");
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

        const serverRole = Number(u.role);
        const role = (serverRole === 0 || serverRole === 2) ? 0 : 1;
        
        sessionStorage.setItem("user_role", role);

        console.log("登录返回的 role =", u.role, "映射后的 =", role);

        if (role === 0) {
          console.log("即将跳转到管理员首页");
          window.location.href = '/#/adminhome';
        } else {
          console.log("即将跳转到用户首页: /userhome/welcome");
          window.location.href = '/#/userhome/welcome';
        }

      } catch (error) {
        console.error("登录错误:", error);
        const msg =
          error.response?.data?.message ||
          (typeof error.response?.data === "string"
            ? error.response.data
            : null);
        alert("登录失败：" + (msg || "服务器连接失败"));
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
  text-align: center;
  margin-bottom: 30px;
  margin-top: 10px;
}

.login-logo {
  width: 200px;
  height: auto;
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