<template>
  <div class="welcome-container">
    <div class="welcome-content">
      <div class="hero-section">
        <h1 class="hero-title">智禾碳枢</h1>
        <p class="hero-subtitle">农田碳效分析与可视化系统</p>
        <div class="hero-stats" v-if="heroStats.length">
          <div class="stat-item" v-for="(s, idx) in heroStats" :key="'hs'+idx">
            <div class="stat-value">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
          </div>
        </div>
        <p v-else-if="statsLoadFailed" class="hero-stats-fail">统计数据暂不可用，请确认已登录后端且数据库已初始化。</p>
      </div>

      <div class="cards-grid">
        <!-- 1. 可视化 -->
        <div class="feature-card" @click="go('/userhome/carbonMap')">
          <div class="card-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
              <rect x="2" y="14" width="4" height="8" rx="1" stroke="currentColor" stroke-width="1.5"/>
              <rect x="9" y="9" width="4" height="13" rx="1" stroke="currentColor" stroke-width="1.5"/>
              <rect x="16" y="4" width="4" height="18" rx="1" stroke="currentColor" stroke-width="1.5"/>
            </svg>
          </div>
          <h3>可视化分析</h3>
          <p>全国碳排放与碳汇实时展示</p>
        </div>

        <!-- 2. 碳知科普（原碳汇分析改为碳知科普） -->
        <div class="feature-card" @click="go('/userhome/carbonKnowledge')">
          <div class="card-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.5"/>
              <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M19.07 4.93l-2.12 2.12M7.05 16.95l-2.12 2.12" stroke="currentColor" stroke-width="1.5"/>
            </svg>
          </div>
          <h3>碳知科普</h3>
          <p>碳汇知识、趣味故事与互动学习</p>
        </div>

        <!-- 3. 碳效计算 -->
        <div class="feature-card" @click="go('/userhome/calculate')">
          <div class="card-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
              <rect x="4" y="4" width="16" height="16" rx="2" stroke="currentColor" stroke-width="1.5"/>
              <path d="M8 8h8M8 12h6M8 16h4" stroke="currentColor" stroke-width="1.5"/>
            </svg>
          </div>
          <h3>碳效计算</h3>
          <p>基于模型的碳排放量智能计算</p>
        </div>

        <!-- 4. AI 智能助手 -->
        <div class="feature-card highlight" @click="go('/agent')">
          <div class="card-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" stroke="currentColor" stroke-width="1.5"/>
              <circle cx="8" cy="10" r="1.5" fill="currentColor"/>
              <circle cx="16" cy="10" r="1.5" fill="currentColor"/>
              <path d="M9 16C9.5 16.5 10.5 17 12 17C13.5 17 14.5 16.5 15 16" stroke="currentColor" stroke-width="1.5"/>
            </svg>
          </div>
          <h3>AI 智能助手</h3>
          <p>对话式碳汇计算与知识问答</p>
          <span class="new-badge">NEW</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "WelcomePage",
  data() {
    return {
      heroStats: [],
      statsLoadFailed: false,
    };
  },
  async mounted() {
    const needRefresh = sessionStorage.getItem('welcome-need-refresh');
    if (needRefresh !== 'false') {
      sessionStorage.setItem('welcome-need-refresh', 'false');
      location.reload(true);
      return;
    }
    sessionStorage.removeItem('welcome-need-refresh');
    try {
      const { data } = await axios.get(`${API_BASE}${API_PATHS.PORTAL_WELCOME_STATS}`);
      if (data.heroStats && data.heroStats.length) {
        this.heroStats = data.heroStats;
      } else {
        this.statsLoadFailed = true;
      }
    } catch (e) {
      this.statsLoadFailed = true;
      console.error(e);
    }
  },
  methods: { go(path) { this.$router.push(path); } }
};
</script>

<style scoped>
.welcome-container {
  min-height: calc(100vh - 0px);
  position: relative;
  background: linear-gradient(135deg, #2f7c32a0 0%, #3da35a96 40%, #89d89296 100%);
  overflow: hidden;
}

/* 背景图片层 */
.welcome-container::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image: url(~@/assets/image/image0.png);
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  opacity: 0.25;
  z-index: 0;
}

.welcome-content {
  position: relative;
  padding: 48px 40px;
  z-index: 1;
}

.hero-section { text-align: center; margin-bottom: 60px; }
.hero-title { font-size: 48px; font-weight: 700; color: #fff; margin-bottom: 16px; text-shadow: 0 2px 8px rgba(0,0,0,0.15); }
.hero-subtitle { font-size: 18px; color: rgba(255,255,255,0.9); margin-bottom: 40px; }
.hero-stats { display: flex; justify-content: center; gap: 48px; background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); border-radius: 40px; padding: 20px 40px; max-width: 600px; margin: 0 auto; }
.stat-item { text-align: center; padding: 0 8px; border-left: 1px solid rgba(255,255,255,0.3); }
.stat-item:first-child { border-left: none; padding-left: 0; }
.stat-value { font-size: 24px; font-weight: 700; color: #ffd93d; margin-bottom: 4px; }
.stat-label { font-size: 12px; color: rgba(255,255,255,0.8); }
.stat-divider { width: 1px; background: rgba(255,255,255,0.3); }
.hero-stats-fail { text-align: center; color: rgba(255,255,255,0.85); font-size: 14px; max-width: 520px; margin: 0 auto; }

.cards-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; max-width: 1200px; margin: 0 auto; }
.feature-card { background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.2); border-radius: 20px; padding: 28px 20px; text-align: center; cursor: pointer; transition: all 0.3s; position: relative; }
.feature-card:hover { transform: translateY(-4px); background: rgba(255,255,255,0.25); border-color: #ffd93d; }
.feature-card.highlight { border-color: #ffd93d; box-shadow: 0 0 20px rgba(255,217,61,0.3); }
.card-icon { width: 64px; height: 64px; margin: 0 auto 20px; background: rgba(255,255,255,0.2); border-radius: 20px; display: flex; align-items: center; justify-content: center; color: #fff; }
.feature-card h3 { font-size: 18px; font-weight: 600; color: #fff; margin-bottom: 8px; }
.feature-card p { font-size: 13px; color: rgba(255,255,255,0.8); margin: 0; }
.new-badge { position: absolute; top: 12px; right: 12px; background: #ffd93d; color: #2d5a3b; font-size: 10px; font-weight: 600; padding: 2px 8px; border-radius: 20px; }

@media (max-width: 1024px) { .cards-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 768px) { .cards-grid { grid-template-columns: 1fr; } .hero-title { font-size: 32px; } }
</style>