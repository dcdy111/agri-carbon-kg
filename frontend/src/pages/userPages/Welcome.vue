<template>
  <div class="welcome-container">
    <div class="welcome-overlay"></div>

    <div class="welcome-shell">
      <section class="hero-panel">
        <div class="hero-main">
          <div class="hero-brand">
            <img class="hero-logo" src="@/assets/image/brand-logo.png" alt="智禾碳枢 Logo" />
            <div class="hero-brand-copy">
              <div class="hero-brand-title">智禾碳枢</div>
              <div class="hero-brand-subcopy">Agricultural Carbon Intelligence Platform</div>
            </div>
          </div>
          <div class="hero-badge">农业碳汇知识图谱与智能分析平台</div>
          <h1 class="hero-title">农业碳汇知识图谱与智能分析平台</h1>
          <p class="hero-subtitle">面向农业碳汇核算、图谱检索、智能问答与可视化分析的一体化工作台</p>

          <div class="hero-actions">
            <button class="hero-btn primary" @click="go('/userhome/carbonMap')">进入碳排放分析</button>
            <button class="hero-btn ghost" @click="go('/agent')">进入智能问答</button>
          </div>

          <div class="hero-visual">
            <div class="hero-visual-card">
              <div class="hero-visual-title">能力覆盖</div>
              <div class="ability-chart">
                <div class="ability-item" v-for="(item, idx) in abilityChart" :key="'ability-' + idx">
                  <div class="ability-bar-wrap">
                    <div class="ability-bar" :style="{ height: item.height }"></div>
                  </div>
                  <div class="ability-name">{{ item.label }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="hero-side">
          <div class="side-block">
            <div class="side-label">运行统计</div>
            <div class="runtime-grid" v-if="heroStats.length">
              <div class="runtime-card" v-for="(item, idx) in heroStats" :key="'runtime-' + idx">
                <div class="runtime-value">{{ item.value }}</div>
                <div class="runtime-name">{{ item.label }}</div>
              </div>
            </div>
            <div v-else class="runtime-fallback">
              <div class="runtime-card runtime-card-fallback" v-for="(item, idx) in fallbackStats" :key="'fallback-' + idx">
                <div class="runtime-value">{{ item.value }}</div>
                <div class="runtime-name">{{ item.label }}</div>
              </div>
            </div>
          </div>

          <div class="side-block">
            <div class="side-label">平台资产</div>
            <div class="asset-grid">
              <div class="asset-card" v-for="(item, idx) in projectStats" :key="'asset-' + idx">
                <div class="asset-value">{{ item.value }}</div>
                <div class="asset-name">{{ item.label }}</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="bottom-panel">
        <div class="panel-head">
          <div>
            <div class="panel-label">核心入口</div>
            <h2 class="panel-title">核心能力入口</h2>
          </div>
        </div>

        <div class="feature-grid">
          <div class="feature-card" v-for="(item, idx) in featureCards" :key="'feature-' + idx" @click="go(item.route)">
            <div class="feature-top">
              <div class="feature-icon" v-html="item.icon"></div>
              <span class="feature-tag">{{ item.tag }}</span>
            </div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.desc }}</p>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

const iconBar = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <rect x="3" y="13" width="4" height="8" rx="1" stroke="currentColor" stroke-width="1.6"/>
    <rect x="10" y="8" width="4" height="13" rx="1" stroke="currentColor" stroke-width="1.6"/>
    <rect x="17" y="4" width="4" height="17" rx="1" stroke="currentColor" stroke-width="1.6"/>
  </svg>
`;

const iconLeaf = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <path d="M19 4C13 4 6 7 6 15C6 18.31 8.69 21 12 21C20 21 20 13 20 7C20 5.9 19.1 5 18 5Z" stroke="currentColor" stroke-width="1.6"/>
    <path d="M8 16C10 14 13 12 18 10" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
  </svg>
`;

const iconDoc = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <rect x="5" y="3" width="14" height="18" rx="2" stroke="currentColor" stroke-width="1.6"/>
    <path d="M9 8H15M9 12H15M9 16H13" stroke="currentColor" stroke-width="1.6"/>
  </svg>
`;

const iconSun = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.6"/>
    <path d="M12 2V5M12 19V22M2 12H5M19 12H22M4.93 4.93L7.05 7.05M16.95 16.95L19.07 19.07M19.07 4.93L16.95 7.05M7.05 16.95L4.93 19.07" stroke="currentColor" stroke-width="1.6"/>
  </svg>
`;

const iconGraph = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <circle cx="6" cy="6" r="2.3" stroke="currentColor" stroke-width="1.6"/>
    <circle cx="18" cy="6" r="2.3" stroke="currentColor" stroke-width="1.6"/>
    <circle cx="12" cy="18" r="2.3" stroke="currentColor" stroke-width="1.6"/>
    <path d="M7.8 7.2L10.2 15M16.2 7.2L13.8 15M8.2 6H15.8" stroke="currentColor" stroke-width="1.6"/>
  </svg>
`;

const iconChat = `
  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
    <path d="M12 3C7.03 3 3 6.58 3 11C3 13.27 4.06 15.31 5.78 16.77L5 21L9.2 18.82C10.08 18.94 11.02 19 12 19C16.97 19 21 15.42 21 11C21 6.58 16.97 3 12 3Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>
    <circle cx="9" cy="11" r="1.1" fill="currentColor"/>
    <circle cx="12" cy="11" r="1.1" fill="currentColor"/>
    <circle cx="15" cy="11" r="1.1" fill="currentColor"/>
  </svg>
`;

export default {
  name: "WelcomePage",
  data() {
    return {
      heroStats: [],
      fallbackStats: [
        { value: "8", label: "农田测算记录" },
        { value: "140", label: "知识图谱事实" },
        { value: "4", label: "碳效知识词条" },
      ],
      projectStats: [
        { value: "6", label: "知识专题模块" },
        { value: "50", label: "知识专题内容" },
        { value: "143", label: "图谱实体目录" },
        { value: "172", label: "关系与链路" },
      ],
      abilityChart: [
        { label: "可视化", height: "88%" },
        { label: "计算", height: "72%" },
        { label: "图谱", height: "82%" },
        { label: "问答", height: "64%" },
      ],
      featureCards: [
        {
          title: "全国碳排放可视化",
          desc: "全国尺度联动展示",
          route: "/userhome/carbonMap",
          tag: "Visual",
          icon: iconBar,
        },
        {
          title: "西南地区碳汇可视化",
          desc: "区域碳汇专题展示",
          route: "/userhome/carbonSink",
          tag: "Region",
          icon: iconLeaf,
        },
        {
          title: "农田碳效算子",
          desc: "种植环节参数测算",
          route: "/userhome/calculate",
          tag: "Compute",
          icon: iconDoc,
        },
        {
          title: "碳交易估算",
          desc: "减排收益快速估算",
          route: "/userhome/carbonTrade",
          tag: "Estimate",
          icon: iconSun,
        },
        {
          title: "知识图谱检索",
          desc: "实体关系路径查询",
          route: "/userhome/knowledge/entity",
          tag: "Graph",
          icon: iconGraph,
        },
        {
          title: "AI 智能助手",
          desc: "问答与结果解释入口",
          route: "/agent",
          tag: "Agent",
          icon: iconChat,
        },
      ],
    };
  },
  async mounted() {
    const needRefresh = sessionStorage.getItem("welcome-need-refresh");
    if (needRefresh !== "false") {
      sessionStorage.setItem("welcome-need-refresh", "false");
      location.reload(true);
      return;
    }
    sessionStorage.removeItem("welcome-need-refresh");
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_WELCOME_STATS}`);
      if (data.heroStats && data.heroStats.length) {
        this.heroStats = data.heroStats;
      }
    } catch (e) {
      console.error(e);
    }
  },
  methods: {
    go(path) {
      this.$router.push(path);
    },
  },
};
</script>

<style scoped>
.welcome-container {
  position: relative;
  min-height: 100vh;
  height: 100vh;
  overflow: hidden;
  background:
    radial-gradient(circle at top left, rgba(198, 238, 194, 0.26), transparent 32%),
    linear-gradient(135deg, #2f6f36 0%, #3e8a4a 45%, #68b872 100%);
}

.welcome-container::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image: url(~@/assets/image/image0.png);
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  opacity: 0.34;
  transform: scale(1.02);
}

.welcome-overlay {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(29, 68, 35, 0.32) 0%, rgba(29, 68, 35, 0.54) 100%),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02), rgba(255, 255, 255, 0));
  backdrop-filter: blur(2px);
}

.welcome-shell {
  position: relative;
  z-index: 1;
  height: 100%;
  padding: 24px 28px 24px 28px;
  display: grid;
  grid-template-rows: minmax(0, 56%) minmax(0, 44%);
  gap: 12px;
  box-sizing: border-box;
}

.hero-panel,
.bottom-panel {
  min-width: 0;
  background: rgba(255, 255, 255, 0.11);
  border: 1px solid rgba(255, 255, 255, 0.16);
  backdrop-filter: blur(16px);
  box-shadow: 0 18px 48px rgba(11, 29, 16, 0.12);
}

.hero-panel {
  border-radius: 28px;
  padding: 16px;
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(360px, 0.95fr);
  gap: 14px;
  min-height: 0;
  overflow: hidden;
}

.hero-main,
.hero-side,
.side-block,
.feature-card,
.runtime-card,
.asset-card {
  min-width: 0;
}

.hero-main {
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  padding: 10px 8px 6px;
  min-height: 0;
}

.hero-brand {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
}

.hero-logo {
  width: 86px;
  height: 86px;
  object-fit: contain;
  flex-shrink: 0;
  filter: drop-shadow(0 12px 28px rgba(14, 39, 17, 0.2));
}

.hero-brand-copy {
  min-width: 0;
}

.hero-brand-title {
  color: #ffffff;
  font-size: 34px;
  line-height: 1.05;
  font-weight: 800;
  margin: 0;
}

.hero-brand-subcopy {
  margin-top: 8px;
  color: rgba(255, 255, 255, 0.78);
  font-size: 12px;
  line-height: 1.4;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.hero-badge,
.panel-label,
.side-label,
.feature-tag {
  width: fit-content;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  font-weight: 700;
}

.hero-badge {
  padding: 7px 12px;
  background: rgba(255, 255, 255, 0.14);
  color: rgba(255, 255, 255, 0.9);
  font-size: 12px;
  margin-bottom: 14px;
}

.hero-title {
  margin: 0 0 8px;
  color: #ffffff;
  font-size: 52px;
  line-height: 1;
  font-weight: 700;
  text-shadow: 0 8px 24px rgba(18, 39, 23, 0.18);
}

.hero-subtitle {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.96);
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 16px;
}

.hero-visual {
  margin-top: 18px;
  display: block;
  min-height: 0;
}

.hero-visual-card {
  min-height: 0;
  padding: 12px 14px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  overflow: hidden;
}

.hero-visual-title {
  color: rgba(255, 255, 255, 0.94);
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 8px;
}

.ability-chart {
  height: 60px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  align-items: flex-end;
}

.ability-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.ability-bar-wrap {
  width: 100%;
  height: 46px;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.05);
  padding: 0 6px;
}

.ability-bar {
  width: 100%;
  border-radius: 10px 10px 4px 4px;
  background: linear-gradient(180deg, rgba(255, 214, 79, 0.92), rgba(255, 214, 79, 0.38));
  box-shadow: 0 8px 18px rgba(255, 214, 79, 0.18);
}

.ability-name {
  color: rgba(248, 252, 247, 0.82);
  font-size: 10px;
  font-weight: 600;
}

.hero-btn {
  height: 46px;
  min-width: 160px;
  padding: 0 18px;
  border-radius: 14px;
  border: 1px solid transparent;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}

.hero-btn:hover {
  transform: translateY(-1px);
}

.hero-btn.primary {
  background: #ffd64f;
  color: #21442a;
  box-shadow: 0 10px 24px rgba(255, 214, 79, 0.26);
}

.hero-btn.ghost {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
  border-color: rgba(255, 255, 255, 0.2);
}

.hero-side {
  height: 100%;
  display: grid;
  grid-template-rows: minmax(0, 0.9fr) minmax(0, 1.1fr);
  gap: 8px;
  min-height: 0;
}

.side-block {
  border-radius: 22px;
  padding: 10px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  overflow: hidden;
  min-height: 0;
}

.side-label,
.panel-label {
  color: #ffd64f;
  font-size: 11px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  margin-bottom: 10px;
}

.runtime-grid,
.asset-grid {
  height: calc(100% - 18px);
  display: grid;
  gap: 6px;
}

.runtime-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.runtime-fallback {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.asset-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-content: stretch;
}

.runtime-card,
.asset-card {
  border-radius: 18px;
  padding: 10px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.14);
}

.runtime-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.runtime-card-fallback {
  min-height: 0;
}

.runtime-value,
.asset-value {
  color: #ffffff;
  font-size: 24px;
  line-height: 1.05;
  font-weight: 700;
  margin-bottom: 4px;
}

.runtime-name,
.asset-name {
  color: rgba(255, 255, 255, 0.95);
  font-size: 11px;
  font-weight: 700;
}

.bottom-panel {
  border-radius: 28px;
  padding: 12px 16px 14px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
}

.panel-head {
  display: flex;
  align-items: flex-end;
  justify-content: flex-start;
  gap: 16px;
  margin-bottom: 8px;
  flex-shrink: 0;
}

.panel-title {
  margin: 8px 0 0;
  color: #ffffff;
  font-size: 18px;
  line-height: 1.15;
  font-weight: 700;
}

.feature-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.feature-card {
  border-radius: 22px;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.09);
  border: 1px solid rgba(255, 255, 255, 0.14);
  cursor: pointer;
  transition: transform 0.2s ease, background 0.2s ease, border-color 0.2s ease;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  align-items: flex-start;
  min-height: 0;
  overflow: hidden;
}

.feature-card:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.12);
  border-color: rgba(255, 214, 79, 0.42);
}

.feature-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
}

.feature-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  background: rgba(255, 255, 255, 0.12);
}

.feature-tag {
  height: 24px;
  padding: 0 9px;
  background: rgba(255, 214, 79, 0.16);
  border: 1px solid rgba(255, 214, 79, 0.24);
  color: #ffe68b;
  font-size: 10px;
}

.feature-card h3 {
  margin: 0 0 6px;
  color: #ffffff;
  font-size: 13px;
  line-height: 1.25;
  width: 100%;
  text-align: left;
}

.feature-card p {
  margin: 0;
  color: rgba(250, 253, 249, 0.84);
  font-size: 10px;
  line-height: 1.3;
  width: 100%;
  text-align: left;
}

@media (max-width: 1680px) {
  .hero-title {
    font-size: 56px;
  }

  .hero-visual {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 1280px) {
  .welcome-container {
    height: auto;
    min-height: 100vh;
    overflow: auto;
  }

  .welcome-shell {
    height: auto;
    grid-template-rows: auto auto;
  }

  .hero-panel {
    grid-template-columns: 1fr;
  }

  .hero-side {
    grid-template-rows: auto auto;
  }

  .runtime-grid,
  .runtime-fallback,
  .asset-grid,
  .feature-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .feature-grid {
    grid-template-rows: auto;
  }
}

@media (max-width: 900px) {
  .welcome-shell {
    padding: 16px;
    gap: 14px;
  }

  .hero-panel,
  .bottom-panel {
    border-radius: 22px;
    padding: 18px;
  }

  .hero-title {
    font-size: 40px;
  }

  .hero-subtitle {
    font-size: 18px;
  }

  .panel-head {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-visual,
  .runtime-grid,
  .runtime-fallback,
  .asset-grid,
  .feature-grid {
    grid-template-columns: 1fr;
  }

  .feature-grid {
    grid-template-rows: auto;
  }
}
</style>
