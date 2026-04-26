<template>
  <div class="carbon-sink-container">
    <div class="head">
      <h1>{{ pageTitle }}</h1>
      <div class="time" id="showTime">{{ currentTime }}</div>
    </div>

    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall" style="height: 2.65rem">
            <div class="panel-head">
              <div class="alltitle">西南四省市粮食生产碳排放对比</div>
              <div class="year-switch">
                <button
                  v-for="year in emissionYears"
                  :key="'emission-' + year"
                  :class="['year-pill', { active: selectedEmissionYear === year }]"
                  @click="updateYear('emission', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
            <div class="boxnav" id="sinkEmissionChart"></div>
          </div>
          <div class="boxall" style="height: 5.35rem">
            <div class="panel-head">
              <div class="alltitle">西南主要农作物产量</div>
              <div class="year-switch">
                <button
                  v-for="year in cropYears"
                  :key="'crop-' + year"
                  :class="['year-pill', { active: selectedCropYear === year }]"
                  @click="updateYear('crop', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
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
            <div class="panel-head">
              <div class="alltitle">西南区域放大版图</div>
              <div class="map-note">按 {{ selectedEmissionYear }} 年粮食生产碳排放着色，悬停查看省份数据</div>
            </div>
            <div class="boxnav map-nav" id="southwestMap"></div>
          </div>
          <div class="boxall" style="height: 2.95rem">
            <div class="panel-head">
              <div class="alltitle">单位农业产值化肥投入代理图</div>
              <div class="year-switch">
                <button
                  v-for="year in efficiencyYears"
                  :key="'eff-' + year"
                  :class="['year-pill', { active: selectedEfficiencyYear === year }]"
                  @click="updateYear('efficiency', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
            <div class="boxnav" id="sinkEfficiencyChart"></div>
          </div>
        </li>
        <li>
          <div class="boxall" style="height: 3.05rem">
            <div class="panel-head">
              <div class="alltitle">西南主要农作物播种面积</div>
              <div class="year-switch">
                <button
                  v-for="year in areaYears"
                  :key="'area-' + year"
                  :class="['year-pill', { active: selectedAreaYear === year }]"
                  @click="updateYear('area', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
            <div class="boxnav" id="sinkAreaChart"></div>
          </div>
          <div class="boxall" style="height: 2.7rem">
            <div class="panel-head">
              <div class="alltitle">西南四省市排放来源结构</div>
              <div class="year-switch">
                <button
                  v-for="year in emissionYears"
                  :key="'structure-' + year"
                  :class="['year-pill', { active: selectedEmissionYear === year }]"
                  @click="updateYear('emission', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
            <div class="boxnav" id="sinkStructureChart"></div>
          </div>
          <div class="boxall" style="height: 2.9rem">
            <div class="panel-head">
              <div class="alltitle">西南畜产品产量补充视图</div>
              <div class="year-switch">
                <button
                  v-for="year in livestockYears"
                  :key="'live-' + year"
                  :class="['year-pill', { active: selectedLivestockYear === year }]"
                  @click="updateYear('livestock', year)"
                >
                  {{ year }}
                </button>
              </div>
            </div>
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
  display: block;
  min-height: 0.72rem;
}

.year-switch {
  display: flex;
  gap: 0.06rem;
  flex-wrap: wrap;
  justify-content: flex-start;
  margin-top: 0.05rem;
}

.year-pill {
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(10, 28, 48, 0.55);
  color: rgba(255, 255, 255, 0.72);
  padding: 0.03rem 0.12rem;
  border-radius: 999px;
  font-size: 0.13rem;
  cursor: pointer;
  transition: 0.2s ease;
}

.year-pill.active {
  background: #87f5c6;
  color: #0b2337;
  border-color: transparent;
  box-shadow: 0 0 16px rgba(135, 245, 198, 0.24);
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
  color: rgba(255, 255, 255, 0.62);
  font-size: 0.13rem;
}

.boxnav {
  height: calc(100% - 0.82rem) !important;
}

.map-nav,
.boxnav-tall {
  height: calc(100% - 0.82rem) !important;
}
</style>
