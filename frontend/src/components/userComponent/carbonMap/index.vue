<template>
  <div class="carbon-map-container">
    <div class="head">
      <h1><a style="color: white">{{ pageTitle }}</a></h1>
      <div class="time" id="showTime">{{ currentTime }}</div>
    </div>

    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="alltitle">全国粮食生产碳排放长期趋势（1997-2020）</div>
            <div class="panel-note-inline">展示全国粮食生产碳排放总量与年度增速</div>
            <div class="allnav" id="echart1"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="panel-head panel-head-stack">
              <div class="alltitle alltitle-compact">全国粮食生产相关投入与产出变化指数（以2016年为基期）</div>
              <div class="panel-note">将 2016 年统一记为 100，用于观察粮食生产相关投入与产出变化节奏</div>
            </div>
            <div class="allnav" id="echart2"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="alltitle">FAOSTAT Farm gate 温室气体构成（{{ farmGateYear }}）</div>
            <div class="panel-note-inline">用于提供全国农业温室气体构成参考，不等同于粮食生产碳排放口径</div>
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
                <li class="pulll_left counter">{{ latestEmission }}</li>
                <li class="pulll_left counter">{{ growthSince1997 }}</li>
              </ul>
            </div>
            <div class="barbox2">
              <ul class="clearfix">
                <li class="pulll_left">{{ latestYear }}年全国粮食生产碳排放总量(万吨)</li>
                <li class="pulll_left">较1997年累计增长(%)</li>
              </ul>
            </div>
          </div>
          <div class="map">
            <div class="map-toolbar">
              <span class="toolbar-title">省级碳排放双时点地图</span>
              <span class="toolbar-badge">1997 vs 2020</span>
            </div>
            <div class="map-subtitle">口径为粮食生产碳排放，不代表全部农业系统总碳排放</div>
            <div class="map-compare">
              <div class="map-pane">
                <div class="pane-label">1997 基期分布</div>
                <div class="map4 compare-map" id="map_1997"></div>
              </div>
              <div class="map-pane">
                <div class="pane-label">2020 当前分布</div>
                <div class="map4 compare-map" id="map_2020"></div>
              </div>
            </div>
            <div class="map-caption">左右对照全国省级粮食生产碳排放分布（万吨），悬停查看省份数据</div>
          </div>
        </li>
        <li>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="alltitle">全国粮食生产相关投入强度代理指标</div>
            <div class="panel-note-inline">反映单位粮食产出对应的化肥、灌溉与农膜投入强度</div>
            <div class="allnav" id="echart4"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="alltitle">2020年高排放省份排放来源结构</div>
            <div class="panel-note-inline">比较高排放省份在农资、土地、秸秆与水稻过程中的来源差异</div>
            <div class="allnav" id="echart5"></div>
            <div class="boxfoot"></div>
          </div>
          <div class="boxall chart-panel" style="height: 3.2rem">
            <div class="alltitle">2020年全国高排放省份 TOP10</div>
            <div class="panel-note-inline">默认强调头部省份，悬停可查看具体数值</div>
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
      timer: null,
      payload: null,
    };
  },
  computed: {
    pageTitle() {
      return this.payload?.pageTitle || "全国粮食生产碳排放可视化";
    },
    mapYears() {
      return this.payload?.mapYears || [1997, 2020];
    },
    latestYear() {
      return this.payload?.summary?.latestYear || "—";
    },
    latestEmission() {
      return this.payload?.summary?.latestEmissionWanTon ?? "—";
    },
    growthSince1997() {
      return this.payload?.summary?.growthSince1997Pct ?? "—";
    },
    farmGateYear() {
      return this.payload?.summary?.latestFarmGateYear || "—";
    },
  },
  methods: {
    startClock() {
      this.timer = setInterval(() => {
        const dt = new Date();
        const y = dt.getFullYear();
        const mt = dt.getMonth() + 1;
        const day = dt.getDate();
        const h = dt.getHours();
        const m = dt.getMinutes();
        const s = dt.getSeconds();
        this.currentTime = `${y}/${this.pad(mt)}/${this.pad(day)} ${this.pad(h)}:${this.pad(m)}:${this.pad(s)}`;
      }, 1000);
    },
    stopClock() {
      clearInterval(this.timer);
    },
    pad(value) {
      return value < 10 ? `0${value}` : value;
    },
    async renderCharts() {
      if (!this.payload) return;
      window.__PORTAL_CARBON_MAP__ = {
        ...this.payload,
      };
      const { initCarbonMapCharts } = await import("@/assets/js/js.js");
      await this.$nextTick();
      initCarbonMapCharts();
    },
    async loadPayload() {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_MAP}`);
      this.payload = data;
      await this.renderCharts();
    },
  },
  async mounted() {
    this.startClock();
    try {
      await this.loadPayload();
    } catch (e) {
      console.error(e);
      this.$message.error("碳排放可视化数据加载失败");
    }
  },
  beforeDestroy() {
    this.stopClock();
  },
};
</script>

<style scoped>
html {
  font-size: 16px;
}

.carbon-map-container {
  background: #1a3a25;
  min-height: 100vh;
}

.panel-note-inline {
  margin: 0.02rem 0 0.06rem;
  color: rgba(255, 255, 255, 0.58);
  font-size: 0.11rem;
  line-height: 1.4;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.12rem;
}

.panel-head-stack {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.04rem;
}

.alltitle-compact {
  line-height: 1.25;
}

.panel-note {
  color: rgba(201, 226, 255, 0.72);
  font-size: 0.12rem;
  line-height: 1.35;
}

.chart-panel {
  display: flex;
  flex-direction: column;
}

.chart-panel :deep(.allnav) {
  flex: 1;
  min-height: 0;
  height: auto;
}

.map {
  position: relative;
  height: 7.2rem;
  z-index: 9;
  border: 1px solid rgba(84, 196, 255, 0.12);
  background:
    radial-gradient(circle at 50% 46%, rgba(56, 145, 255, 0.12), transparent 42%),
    linear-gradient(180deg, rgba(7, 31, 53, 0.58), rgba(7, 31, 53, 0.18));
  overflow: hidden;
}

.map::before {
  content: "";
  position: absolute;
  inset: 0.2rem;
  border: 1px dashed rgba(112, 199, 255, 0.12);
  pointer-events: none;
}

.map-toolbar {
  position: absolute;
  top: 0.12rem;
  left: 0.2rem;
  right: 0.2rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  z-index: 8;
}

.toolbar-title {
  color: rgba(255, 255, 255, 0.78);
  font-size: 0.17rem;
  letter-spacing: 0.02rem;
}

.toolbar-badge {
  padding: 0.04rem 0.14rem;
  border-radius: 999px;
  border: 1px solid rgba(123, 230, 255, 0.28);
  background: rgba(7, 31, 53, 0.78);
  color: #8feeff;
  font-size: 0.14rem;
}

.map-subtitle {
  position: absolute;
  top: 0.56rem;
  left: 0.2rem;
  z-index: 8;
  color: rgba(255, 255, 255, 0.55);
  font-size: 0.12rem;
}

.map-compare {
  position: absolute;
  inset: 0.92rem 0.18rem 0.58rem;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.14rem;
  z-index: 4;
}

.map-pane {
  position: relative;
  min-width: 0;
  border: 1px solid rgba(112, 199, 255, 0.12);
  background: linear-gradient(180deg, rgba(5, 20, 35, 0.32), rgba(5, 20, 35, 0.14));
}

.pane-label {
  position: absolute;
  top: 0.08rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 6;
  padding: 0.04rem 0.14rem;
  border-radius: 999px;
  background: rgba(6, 23, 43, 0.76);
  border: 1px solid rgba(112, 199, 255, 0.18);
  color: rgba(255, 255, 255, 0.78);
  font-size: 0.13rem;
}

.map-caption {
  position: absolute;
  left: 50%;
  bottom: 0.18rem;
  transform: translateX(-50%);
  z-index: 8;
  padding: 0.06rem 0.16rem;
  border-radius: 999px;
  background: rgba(9, 28, 51, 0.7);
  border: 1px solid rgba(112, 199, 255, 0.22);
  color: rgba(255, 255, 255, 0.76);
  font-size: 0.14rem;
  letter-spacing: 0.01rem;
}

:deep(.map4) {
  width: 100%;
  height: 100%;
  left: 0;
  top: 0;
  margin-top: 0;
}

:deep(.compare-map) {
  height: 100%;
}
</style>
