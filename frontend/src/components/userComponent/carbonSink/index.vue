<template>
  <div class="carbon-sink-container">
    <!-- 悬浮返回首页按钮
    <div class="back-btn" @click="backToHome">
      <svg class="icon" viewBox="0 0 32 32">
        <path d="M20 8L12 16 20 24" stroke="white" stroke-width="3" fill="none" stroke-linecap="round" />
      </svg>
      返回首页
    </div> -->

    <div class="head">
      <h1>2019年西南地区碳汇可视化</h1>
      <div class="time" id="showTime">{{currentTime}}</div>
    </div>

    <div class="mainbox">
      <ul class="clearfix">
        <li>
          <div class="boxall" style="height: calc(58% - 0.15rem)">
            <div class="alltitle">常见农作物碳吸收率</div>
            <div class="boxnav" id="echarts4"></div>
          </div>
          <div class="boxall" style="height: calc(42% - 0.15rem)">
            <div class="alltitle">常见农作物经济产量(单位:万吨)</div>
            <div class="boxnav" id="echarts3"></div>
          </div>
        </li>
        <li>
          <div class="boxall" style="height: calc(20% - 0.15rem)">
            <ul class="row h100 clearfix">
              <li class="col-6">
                <div class="sqzs h100">
                  <p>2019年西南地区总碳汇量</p>
                  <h1><span>{{ summary.totalSinkWanTon }}</span>万吨</h1>
                </div>
              </li>
              <li class="col-6">
                <ul class="row h100 clearfix">
                  <li class="col-4">
                    <div class="tit01">重庆碳汇占比</div>
                    <div class="piebox" id="pe01"></div>
                  </li>
                  <li class="col-4">
                    <div class="tit01">四川碳汇占比</div>
                    <div class="piebox" id="pe02"></div>
                  </li>
                  <li class="col-4">
                    <div class="tit01">贵州碳汇占比</div>
                    <div class="piebox" id="pe03"></div>
                  </li>
                </ul>
              </li>
            </ul>
          </div>
          <div class="boxall" style="height: calc(38% - 0.15rem)">
            <div class="alltitle">西南地区碳吸收及碳汇量。(单位:万吨)</div>
            <div class="boxnav" id="echarts1"></div>
          </div>
          <div class="boxall" style="height: calc(42% - 0.15rem)">
            <div class="alltitle">常见农作物经济系数</div>
            <div class="boxnav" id="echarts2"></div>
          </div>
        </li>
        <li>
          <div class="boxall" style="height: calc(33.333% - 0.15rem)">
            <div class="alltitle">
              西南地区碳排放强度、碳吸收强度。(单位:千克/公顷)
            </div>
            <div class="boxnav" id="echarts5"></div>
          </div>
          <div class="boxall" style="height: calc(33.333% - 0.15rem)">
            <div class="alltitle">常见农作物生物产量(单位:万吨)</div>
            <div class="boxnav" id="">
              <table border="0" cellspacing="0">
                <tbody>
                  <tr>
                    <th v-for="(c, i) in bioTable.columns" :key="'h'+i">{{ c }}</th>
                  </tr>
                  <tr v-for="(row, ri) in bioTable.rows" :key="'r'+ri">
                    <th>{{ row[0] }}</th>
                    <td v-for="(cell, ci) in row.slice(1)" :key="'c'+ri+'-'+ci">{{ cell }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
          <div class="boxall" style="height: calc(33.333% - 0.15rem)">
            <div class="alltitle">西南地区碳汇强度(单位:千克/公顷)</div>
            <div
              class="boxnav"
              id="echarts6"
              style="height: calc(100% - 0.3rem)"
            ></div>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<script>
import "@/assets/css/comon2.css";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "carbonSink",

  data() {
    return {
      currentTime: "",
      timer: null,
      summary: { totalSinkWanTon: "—" },
      bioTable: {
        columns: [],
        rows: [],
      },
    };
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

        this.currentTime = `${y}/${this.appendZero(mt)}/${this.appendZero(
          day
        )} ${this.appendZero(h)}:${this.appendZero(m)}:${this.appendZero(s)}`;
      }, 1000);
    },
    clearTimer() {
      clearInterval(this.timer);
    },
    appendZero(obj) {
      if (obj < 10) return "0" + "" + obj;
      else return obj;
    },
    backToHome() {
      this.$router.push('/userhome/welcome');
    }
  },

  async mounted() {
    this.startTimer();
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_CARBON_SINK}`);
      window.__PORTAL_CARBON_SINK__ = data;
      if (data.summary) {
        this.summary = { totalSinkWanTon: data.summary.totalSinkWanTon };
      }
      if (data.bioYieldTable) {
        this.bioTable = data.bioYieldTable;
      }
      const { initCarbonSinkCharts } = await import("@/assets/js/js2.js");
      await this.$nextTick();
      if (typeof initCarbonSinkCharts === "function") initCarbonSinkCharts();
    } catch (e) {
      console.error(e);
      this.$message.error("碳汇可视化数据加载失败");
      window.__PORTAL_CARBON_SINK__ = {};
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
.carbon-sink-container {
  background: #1a3a25;
}
</style>
