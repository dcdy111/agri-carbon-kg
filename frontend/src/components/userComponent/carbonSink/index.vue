<template>
  <div class="carbon-sink-container">
    <div class="head">
      <h1>{{ pageTitle }}</h1>
      <div class="time" id="showTime">{{ currentTime }}</div>
    </div>

    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall chart-panel" style="height: 2.65rem">
            <div class="panel-head panel-head-stack">
              <div class="alltitle alltitle-compact">西南四省市粮食生产碳排放</div>
              <div class="panel-note">固定对照 1997 与 2020，口径统一为粮食生产碳排放</div>
            </div>
            <div class="boxnav" id="sinkEmissionChart"></div>
          </div>
          <div class="boxall chart-panel" style="height: 5.35rem">
            <div class="panel-head">
              <div class="alltitle">西南主要农作物产量</div>
              <div class="year-stepper">
                <button class="step-btn" :disabled="!canShiftYear(cropYears, selectedCropYear, -1)" @click="shiftYear('crop', cropYears, -1)">‹</button>
                <span class="step-label">{{ selectedCropYear }}</span>
                <button class="step-btn" :disabled="!canShiftYear(cropYears, selectedCropYear, 1)" @click="shiftYear('crop', cropYears, 1)">›</button>
              </div>
            </div>
            <div class="panel-note-inline">以分年切换方式查看西南四省市主要粮食与经济作物产量对比</div>
            <div class="boxnav boxnav-tall" id="sinkCropChart"></div>
          </div>
        </li>
        <li>
          <div class="boxall summary-box" style="height: 2.65rem">
            <div class="summary-grid">
              <div class="summary-card">
                <span class="summary-label">{{ summary.latestEmissionYear }}年西南粮食生产碳排放</span>
                <strong>{{ summary.latestEmissionWanTon }}</strong>
                <small>万吨</small>
              </div>
              <div class="summary-card">
                <span class="summary-label">{{ summary.latestCropYear }}年推荐作物总产量</span>
                <strong>{{ summary.latestCropYieldWanTon }}</strong>
                <small>万吨</small>
              </div>
              <div class="summary-card">
                <span class="summary-label">{{ summary.latestAreaYear }}年播种面积基础</span>
                <strong>{{ summary.latestAreaKha }}</strong>
                <small>千公顷</small>
              </div>
              <div class="summary-card">
                <span class="summary-label">{{ summary.bestEfficiencyYear }}年最低单位产值化肥投入</span>
                <strong>{{ summary.bestEfficiencyRegion }}</strong>
                <small>{{ summary.bestEfficiencyRatio }} 万吨/亿元</small>
              </div>
            </div>
          </div>
          <div class="boxall map-panel" style="height: 3.55rem">
            <div class="panel-head panel-head-stack">
              <div class="alltitle">西南区域双时点版图</div>
              <div class="map-note">左侧 1997，右侧 2020，突出西南区域对照并支持悬停查看数据</div>
            </div>
            <div class="boxnav map-compare-nav">
              <div class="map-mini-panel">
                <div class="mini-label">1997</div>
                <div class="map-nav" id="southwestMap1997"></div>
              </div>
              <div class="map-mini-panel">
                <div class="mini-label">2020</div>
                <div class="map-nav" id="southwestMap2020"></div>
              </div>
            </div>
          </div>
          <div class="boxall chart-panel" style="height: 2.95rem">
            <div class="panel-head">
              <div class="alltitle">西南单位农业产值化肥投入代理对比</div>
              <div class="year-stepper">
                <button class="step-btn" :disabled="!canShiftYear(efficiencyYears, selectedEfficiencyYear, -1)" @click="shiftYear('efficiency', efficiencyYears, -1)">‹</button>
                <span class="step-label">{{ selectedEfficiencyYear }}</span>
                <button class="step-btn" :disabled="!canShiftYear(efficiencyYears, selectedEfficiencyYear, 1)" @click="shiftYear('efficiency', efficiencyYears, 1)">›</button>
              </div>
            </div>
            <div class="panel-note-inline">用农业产值与化肥投入的关系近似观察区域碳效差异</div>
            <div class="boxnav" id="sinkEfficiencyChart"></div>
          </div>
        </li>
        <li>
          <div class="boxall chart-panel" style="height: 3.05rem">
            <div class="panel-head">
              <div class="alltitle">西南主要农作物播种面积</div>
              <div class="year-stepper">
                <button class="step-btn" :disabled="!canShiftYear(areaYears, selectedAreaYear, -1)" @click="shiftYear('area', areaYears, -1)">‹</button>
                <span class="step-label">{{ selectedAreaYear }}</span>
                <button class="step-btn" :disabled="!canShiftYear(areaYears, selectedAreaYear, 1)" @click="shiftYear('area', areaYears, 1)">›</button>
              </div>
            </div>
            <div class="panel-note-inline">按年份切换播种面积结构，辅助解释产量与排放差异</div>
            <div class="boxnav" id="sinkAreaChart"></div>
          </div>
          <div class="boxall chart-panel" style="height: 2.7rem">
            <div class="panel-head panel-head-stack">
              <div class="alltitle alltitle-compact">西南四省市排放来源对比</div>
              <div class="panel-note">每个省展示 1997 与 2020 两根堆叠柱，直接比较排放来源结构变化</div>
            </div>
            <div class="boxnav" id="sinkStructureChart"></div>
          </div>
          <div class="boxall chart-panel" style="height: 2.9rem">
            <div class="panel-head">
              <div class="alltitle">西南畜产品产量补充对比</div>
              <div class="year-stepper">
                <button class="step-btn" :disabled="!canShiftYear(livestockYears, selectedLivestockYear, -1)" @click="shiftYear('livestock', livestockYears, -1)">‹</button>
                <span class="step-label">{{ selectedLivestockYear }}</span>
                <button class="step-btn" :disabled="!canShiftYear(livestockYears, selectedLivestockYear, 1)" @click="shiftYear('livestock', livestockYears, 1)">›</button>
              </div>
            </div>
            <div class="panel-note-inline">作为区域农业基础补充信息，不直接用于粮食生产碳排放核算</div>
            <div class="boxnav" id="sinkLivestockChart"></div>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<script>
import "@/assets/css/comon2.css";
import "@/assets/js/initRem.js";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "carbonSink",
  data() {
    return {
      currentTime: "",
      timer: null,
      payload: null,
      selectedEmissionYear: 2020,
      selectedCropYear: 2024,
      selectedAreaYear: 2023,
      selectedEfficiencyYear: 2024,
      selectedLivestockYear: 2024,
    };
  },
  computed: {
    pageTitle() {
      return this.payload?.pageTitle || "西南农业系统碳汇基础与碳效可视化";
    },
    summary() {
      return this.payload?.summary || {};
    },
    emissionYears() {
      return this.payload?.emissionYears || [1997, 2020];
    },
    cropYears() {
      return this.payload?.cropYears || [];
    },
    areaYears() {
      return this.payload?.areaYears || [];
    },
    efficiencyYears() {
      return this.payload?.efficiencyYears || [];
    },
    livestockYears() {
      return this.payload?.livestockYears || [];
    },
  },
  methods: {
    startTimer() {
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
    clearTimer() {
      clearInterval(this.timer);
    },
    pad(value) {
      return value < 10 ? `0${value}` : value;
    },
    async renderCharts() {
      if (!this.payload) return;
      window.__PORTAL_CARBON_SINK__ = {
        ...this.payload,
        state: {
          selectedEmissionYear: this.selectedEmissionYear,
          selectedCropYear: this.selectedCropYear,
          selectedAreaYear: this.selectedAreaYear,
          selectedEfficiencyYear: this.selectedEfficiencyYear,
          selectedLivestockYear: this.selectedLivestockYear,
        },
      };
      const { initCarbonSinkCharts } = await import("@/assets/js/js2.js");
      await this.$nextTick();
      initCarbonSinkCharts();
    },
    updateYear(type, year) {
      if (type === "emission") this.selectedEmissionYear = year;
      if (type === "crop") this.selectedCropYear = year;
      if (type === "area") this.selectedAreaYear = year;
      if (type === "efficiency") this.selectedEfficiencyYear = year;
      if (type === "livestock") this.selectedLivestockYear = year;
      this.renderCharts();
    },
    canShiftYear(years, currentYear, delta) {
      const index = years.indexOf(currentYear);
      const nextIndex = index + delta;
      return index !== -1 && nextIndex >= 0 && nextIndex < years.length;
    },
    shiftYear(type, years, delta) {
      const index = years.indexOf(
        type === "crop"
          ? this.selectedCropYear
          : type === "area"
            ? this.selectedAreaYear
            : type === "efficiency"
              ? this.selectedEfficiencyYear
              : this.selectedLivestockYear
      );
      if (index === -1) return;
      const nextIndex = index + delta;
      if (nextIndex < 0 || nextIndex >= years.length) return;
      this.updateYear(type, years[nextIndex]);
    },
    async loadPayload() {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_SINK}`);
      this.payload = data;
      this.selectedEmissionYear = data?.emissionYears?.[data.emissionYears.length - 1] || 2020;
      this.selectedCropYear = data?.cropYears?.[data.cropYears.length - 1] || 2024;
      this.selectedAreaYear = data?.areaYears?.[data.areaYears.length - 1] || 2023;
      this.selectedEfficiencyYear = data?.efficiencyYears?.[data.efficiencyYears.length - 1] || 2024;
      this.selectedLivestockYear = data?.livestockYears?.[data.livestockYears.length - 1] || 2024;
      await this.renderCharts();
    },
  },
  async mounted() {
    this.startTimer();
    try {
      await this.loadPayload();
    } catch (e) {
      console.error(e);
      this.$message.error("碳汇可视化数据加载失败");
    }
  },
  beforeDestroy() {
    this.clearTimer();
  },
};
</script>

<style lang="less" scoped>
html {
  font-size: 16px;
}

.carbon-sink-container {
  background: #1a3a25;
  min-height: 100vh;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.12rem;
  min-height: 0.72rem;
}

.panel-head-stack {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  justify-content: flex-start;
  gap: 0.02rem;
}

:deep(.alltitle) {
  flex: 1;
  min-width: 0;
  line-height: 1.28;
  white-space: nowrap;
  word-break: keep-all;
  overflow: visible;
  text-overflow: clip;
  padding-right: 0.08rem;
}

:deep(.alltitle-compact) {
  font-size: 0.18rem;
}

.panel-note,
.map-note {
  flex: 0 0 3rem;
  max-width: 3rem;
  min-width: 2.4rem;
  text-align: right;
  color: rgba(255, 255, 255, 0.62);
  font-size: 0.12rem;
  line-height: 1.45;
}

.panel-note-inline {
  margin: -0.06rem 0 0.06rem;
  color: rgba(255, 255, 255, 0.58);
  font-size: 0.11rem;
  line-height: 1.4;
}

.chart-panel {
  display: flex;
  flex-direction: column;
}

.chart-panel :deep(.boxnav) {
  flex: 1;
  min-height: 0;
  height: auto;
}

.panel-head-stack .panel-note,
.panel-head-stack .map-note {
  flex: none;
  max-width: 100%;
  min-width: 0;
  text-align: right;
  font-size: 0.11rem;
}

.year-stepper {
  display: inline-flex;
  align-items: center;
  gap: 0.06rem;
  flex-shrink: 0;
}

.step-btn {
  width: 0.3rem;
  height: 0.3rem;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(10, 28, 48, 0.55);
  color: rgba(255, 255, 255, 0.78);
  cursor: pointer;
  transition: 0.2s ease;
  line-height: 1;
}

.step-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.step-label {
  min-width: 0.62rem;
  padding: 0.04rem 0.12rem;
  border-radius: 999px;
  background: rgba(135, 245, 198, 0.18);
  border: 1px solid rgba(135, 245, 198, 0.28);
  color: #95ffd2;
  font-size: 0.13rem;
  text-align: center;
}

.summary-box {
  padding-top: 0.14rem;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.12rem;
  height: 100%;
}

.summary-card {
  padding: 0.14rem 0.16rem;
  border-radius: 0.12rem;
  background: linear-gradient(135deg, rgba(9, 33, 54, 0.86), rgba(11, 73, 104, 0.46));
  border: 1px solid rgba(116, 203, 255, 0.14);
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.04rem;
}

.summary-label {
  color: rgba(255, 255, 255, 0.66);
  font-size: 0.14rem;
}

.summary-card strong {
  color: #fff;
  font-size: 0.3rem;
  line-height: 1.1;
}

.summary-card small {
  color: #86f6cf;
  font-size: 0.13rem;
}

.map-panel {
  position: relative;
}

.map-note {
  margin-left: auto;
}

.boxnav {
  height: calc(100% - 0.82rem) !important;
}

.map-nav,
.boxnav-tall {
  height: calc(100% - 0.82rem) !important;
}

.map-compare-nav {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.12rem;
  height: calc(100% - 0.82rem) !important;
}

.map-mini-panel {
  position: relative;
  min-width: 0;
  border: 1px solid rgba(116, 203, 255, 0.12);
  background: linear-gradient(180deg, rgba(9, 33, 54, 0.28), rgba(11, 73, 104, 0.08));
}

.mini-label {
  position: absolute;
  top: 0.08rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 5;
  padding: 0.03rem 0.12rem;
  border-radius: 999px;
  background: rgba(7, 28, 46, 0.76);
  border: 1px solid rgba(116, 203, 255, 0.18);
  color: rgba(255, 255, 255, 0.8);
  font-size: 0.12rem;
}

@media (max-width: 1600px) {
  :deep(.alltitle) {
    font-size: 0.18rem;
  }

  .panel-note,
  .map-note {
    flex-basis: 2.5rem;
    max-width: 2.5rem;
    min-width: 2rem;
    font-size: 0.11rem;
  }
}
</style>
