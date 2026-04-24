<template>
  <div class="box">
    <form @submit.prevent="register">
      <h3>注册</h3>
      <div class="inputBox">
        <input
          v-model="account"
          id="account"
          name="account"
          type="text"
          required
        />
        <span id="account-mess">accountMessage</span>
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
        <span id="password-mess"> passwordMessage</span>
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
        <span id="repeatpassword-mess">repeatPasswordMessage </span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          v-model="realname"
          id="realname"
          name="realname"
          type="text"
          required
        />
        <span id="realname-mess">RealName</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input v-model="phone" id="phone" name="phone" type="text" required />
        <span id="phone-mess">PhoneNumber</span>
        <i></i>
      </div>
      <div class="inputBox">
        <input
          v-model="address"
          id="address"
          name="address"
          type="text"
          required
        />
        <span id="address-mess">Address</span>
        <i></i>
      </div>
      <div class="links">
        <a href="#">忘记密码?</a>
        <a @click.prevent="navigator_login()">回到登陆</a>
      </div>
      <input type="submit" value="Register" />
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
      accountMessage: "",
      password: "",
      passwordMessage: "",
      repeatPassword: "",
      repeatPasswordMessage: "",
      realname: "",
      phone: "",
      address: "",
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
          alert(checkResp.message || "检查账号失败");
          return;
        }
        if (!checkResp.data || !checkResp.data.available) {
          alert("账号已存在！");
          return;
        }
      } catch (error) {
        console.error("检查账号错误:", error);
        alert(
          "检查账号时出错: " +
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

      if (this.password !== this.repeatPassword) {
        alert("两次密码不一致！");
        return;
      }

      if (!this.realname) {
        alert("请输入真实姓名！");
        return;
      }
      if (!this.phone) {
        alert("请输入手机号！");
        return;
      }
      if (!this.address) {
        alert("请输入地址！");
        return;
      }

      try {
        const { data: regResp } = await axios.post(
          `${API_BASE}/api/v1/auth/register`,
          {
            account: this.account,
            password: this.password,
            realname: this.realname,
            phone: this.phone,
            address: this.address,
          }
        );
        if (regResp.code === 0) {
          alert("恭喜你，注册成功！");
          this.$router.push("/login");
        } else {
          alert(regResp.message || "注册失败，请重试！");
          this.password = "";
          this.repeatPassword = "";
        }
      } catch (error) {
        console.error("注册请求失败:", error);
        const msg = error.response?.data?.message;
        alert("注册请求失败: " + (msg || error.message || "网络错误"));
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
