<template>
  <div class="carbon-map-container">
    <!-- 悬浮返回首页按钮
    <div class="back-btn" @click="backToHome">
      <svg class="icon" viewBox="0 0 32 32">
        <path d="M20 8L12 16 20 24" stroke="white" stroke-width="3" fill="none" stroke-linecap="round" />
      </svg>
      返回首页
    </div> -->

    <div class="head">
      <h1><a style="color: white ;font-size: medium;">中国各省农作物碳排放可视化</a></h1>
      <div class="time" id="showTime">{{ currentTime }}</div>
    </div>

    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall" style="height: 3.2rem">
            <div class="alltitle">西南地区农田生态系统的碳排放(万吨)</div>
            <div class="allnav" id="echart1"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall" style="height: 3.2rem">
            <div class="alltitle">西南地区化肥使用的碳排放(万吨)</div>
            <div class="allnav" id="echart2"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall" style="height: 3.2rem">
            <div style="height: 100%; width: 100%">
              <div class="sy" id="fb1"></div>
              <div class="sy" id="fb2"></div>
              <div class="sy" id="fb3"></div>
            </div>
            <div class="boxfoot"></div>
          </div>
        </li>
        <li>
          <div class="bar">
            <div class="barbox">
              <ul class="clearfix">
                <li class="pulll_left counter">{{ summary.totalEmission2019WanTon }}</li>
                <li class="pulll_left counter">{{ summary.intensityKgPerHa }}</li>
              </ul>
            </div>
            <div class="barbox2">
              <ul class="clearfix">
                <li class="pulll_left">2019年农作物碳排放总量(万吨)</li>
                <li class="pulll_left">2019年农作物碳排放强度(千克/公顷)</li>
              </ul>
            </div>
          </div>
          <div class="map">
            <div class="map1">
              <img src="@/assets/chinaMap/picture/lbx.png" />
            </div>
            <div class="map2">
              <img src="@/assets/chinaMap/picture/jt.png" />
            </div>
            <div class="map3">
              <img src="@/assets/chinaMap/picture/map.png" />
            </div>
            <div class="map4" id="map_1"></div>
          </div>
        </li>
        <li>
          <div class="boxall" style="height: 3.4rem">
            <div class="alltitle">西南地区碳排放强度(吨/公顷)</div>
            <div class="allnav" id="echart4"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall" style="height: 3.2rem">
            <div class="alltitle">西南地区农药使用的碳排放(万吨)</div>
            <div class="allnav" id="echart5"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall" style="height: 3rem">
            <div class="alltitle">西南地区农业灌溉产生的碳排放(万吨)</div>
            <div class="allnav" id="echart6"></div>
            <div class="boxfoot"></div>
          </div>
        </li>
      </ul>
    </div>

    <div class="back"></div>
  </div>
</template>

<script>
import "@/assets/css/comon0.css";
import "@/assets/js/initRem.js";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "carbonMap",
  data() {
    return {
      currentTime: "",
      summary: {
        totalEmission2019WanTon: "—",
        intensityKgPerHa: "—",
      },
    };
  },

  methods: {
    getCurrentTime() {
      setInterval(() => {
        const dt = new Date();
        const y = dt.getFullYear();
        const mt = dt.getMonth() + 1;
        const day = dt.getDate();
        const h = dt.getHours();
        const m = dt.getMinutes();
        const s = dt.getSeconds();
        this.currentTime = `${y}/${this.AppendZero(mt)}/${this.AppendZero(
          day
        )} ${this.AppendZero(h)}:${this.AppendZero(m)}:${this.AppendZero(s)}`;
      }, 1000);
    },
    AppendZero(obj) {
      if (obj < 10) return "0" + obj;
      else return obj;
    },
    backToHome() {
      this.$router.push('/userhome/welcome');
    }
  },
  async mounted() {
    this.getCurrentTime();
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_MAP}`);
      window.__PORTAL_CARBON_MAP__ = data;
      if (data.summary) {
        this.summary = {
          totalEmission2019WanTon: data.summary.totalEmission2019WanTon,
          intensityKgPerHa: data.summary.intensityKgPerHa,
        };
      }
      const { initCarbonMapCharts } = await import("@/assets/js/js.js");
      await this.$nextTick();
      if (typeof initCarbonMapCharts === "function") initCarbonMapCharts();
    } catch (e) {
      console.error(e);
      this.$message.error("碳排放可视化数据加载失败");
      window.__PORTAL_CARBON_MAP__ = {};
    }
  },
};
</script>

<style scoped>
html {
  font-size: 16px;
}

/* ===== 悬浮返回按钮 ===== */
.back-btn {
  position: fixed;
  top: 20px;
  left: 20px;

  display: flex;
  align-items: center;
  gap: 8px;

  background: linear-gradient(135deg, #3a80d6ff, #4982a2ff);
  padding: 10px 16px;
  border-radius: 14px;

  color: white;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;

  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
  transition: 0.2s ease;
  z-index: 9999;
}

.back-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 14px rgba(0, 0, 0, 0.3);
  background: linear-gradient(135deg, #3a80d6ff, #4982a2ff);
}

/* Carbon Icon 样式 */
.back-btn .icon {
  width: 18px;
  height: 18px;
}

/* 墨绿色背景 */
.carbon-map-container {
  background: #1a3a25;
}
</style>
