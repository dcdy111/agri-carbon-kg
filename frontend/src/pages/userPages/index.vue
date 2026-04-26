<template>
  <div class="user-layout">
    <!-- 左侧边栏导航 -->
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="logo-area">
        <div class="logo-icon">
          <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
            <path d="M16 2L4 10L16 18L28 10L16 2Z" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <path d="M4 16L16 24L28 16" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <path d="M4 22L16 30L28 22" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <circle cx="16" cy="10" r="2" fill="#ffffff" opacity="0.8"/>
          </svg>
        </div>
        <span class="logo-text" v-if="!sidebarCollapsed">智禾碳枢</span>
        <button class="collapse-btn" @click="toggleSidebar">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M15 18L9 12L15 6" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </button>
      </div>

      <div class="user-card" v-if="!sidebarCollapsed">
        <div class="user-avatar">
          <svg width="40" height="40" viewBox="0 0 40 40" fill="none">
            <circle cx="20" cy="20" r="20" fill="rgba(255,255,255,0.15)"/>
            <circle cx="20" cy="14" r="5" stroke="#ffffff" stroke-width="1.5" fill="none"/>
            <path d="M8 30C8 25.5 12 23 20 23C28 23 32 25.5 32 30" stroke="#ffffff" stroke-width="1.5" fill="none"/>
          </svg>
        </div>
        <div class="user-info">
          <div class="user-name">{{ userCard.displayName }}</div>
          <div class="user-plan">{{ userCard.tierLabel }}</div>
          <div class="user-plan-hint">{{ userPlanHint }}</div>
          <div class="user-quota" v-if="userCard.quotaLimit > 0">
            <div class="quota-bar">
              <div class="quota-fill" :style="{ width: quotaUsedPercent + '%' }"></div>
            </div>
            <span>剩余 {{ quotaRemaining }}/{{ userCard.quotaLimit }} 次（今日问答）</span>
          </div>
          <div class="user-quota user-quota-tokens" v-if="userCard.llmTokensLeft != null">
            <span class="token-hint">模型调用额度约 {{ llmTokensHint }}</span>
          </div>
        </div>
      </div>

      <div class="user-card-mini" v-if="sidebarCollapsed">
        <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
          <circle cx="16" cy="16" r="16" fill="rgba(255,255,255,0.15)"/>
          <circle cx="16" cy="11" r="4" stroke="#ffffff" stroke-width="1.5" fill="none"/>
          <path d="M6 24C6 20.5 10 18.5 16 18.5C22 18.5 26 20.5 26 24" stroke="#ffffff" stroke-width="1.5" fill="none"/>
        </svg>
      </div>

      <nav class="nav-menu">
        <div :class="['nav-item', { active: activeMenu === 'welcome' }]" @click="navigateTo('/userhome/welcome')">
          <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M3 9L12 3L21 9V20H3V9Z" stroke="currentColor" stroke-width="1.5"/><path d="M9 20V12H15V20" stroke="currentColor" stroke-width="1.5"/></svg></div>
          <span class="nav-text" v-if="!sidebarCollapsed">首页</span>
        </div>

        <div class="nav-group">
          <div class="nav-group-header" @click="toggleGroup('visual')">
            <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><rect x="2" y="14" width="4" height="8" rx="1" stroke="currentColor" stroke-width="1.5"/><rect x="9" y="9" width="4" height="13" rx="1" stroke="currentColor" stroke-width="1.5"/><rect x="16" y="4" width="4" height="18" rx="1" stroke="currentColor" stroke-width="1.5"/></svg></div>
            <span class="nav-text" v-if="!sidebarCollapsed">可视化分析</span>
            <svg v-if="!sidebarCollapsed" class="group-arrow" width="14" height="14" viewBox="0 0 24 24" fill="none" :style="{ transform: expandedGroups.visual ? 'rotate(180deg)' : 'rotate(0deg)' }"><path d="M6 9L12 15L18 9" stroke="currentColor" stroke-width="1.5"/></svg>
          </div>
          <div class="nav-group-items" v-show="expandedGroups.visual">
            <div :class="['nav-subitem', 'nav-subitem-simple', { active: isRouteActive('/userhome/carbonMap') }]" @click="navigateTo('/userhome/carbonMap')"><span class="sub-dot"></span><span>全国碳排放可视化</span></div>
            <div :class="['nav-subitem', 'nav-subitem-simple', { active: isRouteActive('/userhome/carbonSink') }]" @click="navigateTo('/userhome/carbonSink')"><span class="sub-dot"></span><span>西南地区碳汇可视化</span></div>
          </div>
        </div>

        <div class="nav-group">
          <div class="nav-group-header" @click="toggleGroup('compute')">
            <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><rect x="4" y="4" width="16" height="16" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M8 8H16" stroke="currentColor" stroke-width="1.5"/><path d="M8 12H14" stroke="currentColor" stroke-width="1.5"/><path d="M8 16H12" stroke="currentColor" stroke-width="1.5"/></svg></div>
            <span class="nav-text" v-if="!sidebarCollapsed">碳效分析</span>
            <svg v-if="!sidebarCollapsed" class="group-arrow" width="14" height="14" viewBox="0 0 24 24" fill="none" :style="{ transform: expandedGroups.compute ? 'rotate(180deg)' : 'rotate(0deg)' }"><path d="M6 9L12 15L18 9" stroke="currentColor" stroke-width="1.5"/></svg>
          </div>
          <div class="nav-group-items" v-show="expandedGroups.compute">
            <div :class="['nav-subitem', 'nav-subitem-simple', { active: isRouteActive('/userhome/calculate') }]" @click="navigateTo('/userhome/calculate')"><span class="sub-dot"></span><span>农田碳效算子</span></div>
            <div :class="['nav-subitem', 'nav-subitem-simple', { active: isRouteActive('/userhome/carbonTrade') }]" @click="navigateTo('/userhome/carbonTrade')"><span class="sub-dot"></span><span>碳交易</span></div>
          </div>
        </div>

        <div class="nav-group">
          <div class="nav-group-header" @click="toggleGroup('knowledge')">
            <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.5"/><path d="M12 2L12 5" stroke="currentColor"/><path d="M12 19L12 22" stroke="currentColor"/><path d="M2 12L5 12" stroke="currentColor"/><path d="M19 12L22 12" stroke="currentColor"/><path d="M4.929 4.929L7.05 7.05" stroke="currentColor"/><path d="M16.95 16.95L19.071 19.071" stroke="currentColor"/><path d="M19.071 4.929L16.95 7.05" stroke="currentColor"/><path d="M7.05 16.95L4.929 19.071" stroke="currentColor"/></svg></div>
            <span class="nav-text" v-if="!sidebarCollapsed">知识服务</span>
            <svg v-if="!sidebarCollapsed" class="group-arrow" width="14" height="14" viewBox="0 0 24 24" fill="none" :style="{ transform: expandedGroups.knowledge ? 'rotate(180deg)' : 'rotate(0deg)' }"><path d="M6 9L12 15L18 9" stroke="currentColor" stroke-width="1.5"/></svg>
          </div>
          <div class="nav-group-items" v-show="expandedGroups.knowledge">
            <div class="group-section-label">图谱检索</div>
            <div :class="['nav-subitem', { active: isRouteActive('/userhome/knowledge/entity') }]" @click="navigateTo('/userhome/knowledge/entity')">
              <span class="sub-badge">E</span>
              <div class="sub-copy">
                <span>实体查询</span>
                <small>分类、知识、碳汇</small>
              </div>
            </div>
            <div :class="['nav-subitem', { active: isRouteActive('/userhome/knowledge/relation') }]" @click="navigateTo('/userhome/knowledge/relation')">
              <span class="sub-badge">R</span>
              <div class="sub-copy">
                <span>关系查询</span>
                <small>三元组检索</small>
              </div>
            </div>
            <div :class="['nav-subitem', { active: isRouteActive('/userhome/knowledge/path') }]" @click="navigateTo('/userhome/knowledge/path')">
              <span class="sub-badge">P</span>
              <div class="sub-copy">
                <span>最短路径查询</span>
                <small>链路发现</small>
              </div>
            </div>
            <div class="group-section-label">延展内容</div>
            <div :class="['nav-subitem', { active: isRouteActive('/userhome/carbonKnowledge') }]" @click="navigateTo('/userhome/carbonKnowledge')">
              <span class="sub-badge">K</span>
              <div class="sub-copy">
                <span>碳知百科</span>
                <small>专题内容浏览</small>
              </div>
            </div>
          </div>
        </div>

        <div :class="['nav-item', 'highlight', { active: activeMenu === 'agent' }]" @click="navigateTo('/agent')">
          <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" stroke="currentColor" stroke-width="1.5"/><circle cx="8" cy="10" r="1.5" fill="currentColor"/><circle cx="16" cy="10" r="1.5" fill="currentColor"/><path d="M9 16C9.5 16.5 10.5 17 12 17C13.5 17 14.5 16.5 15 16" stroke="currentColor" stroke-width="1.5"/></svg></div>
          <span class="nav-text" v-if="!sidebarCollapsed">AI 智能助手</span>
          <span class="badge" v-if="!sidebarCollapsed">New</span>
        </div>
      </nav>

      <div class="footer-nav">
        <div class="nav-item" @click="logout">
          <div class="nav-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M9 21H5V3H9" stroke="currentColor" stroke-width="1.5"/><path d="M15 9L19 12L15 15" stroke="currentColor" stroke-width="1.5"/><path d="M19 12H9" stroke="currentColor" stroke-width="1.5"/></svg></div>
          <span class="nav-text" v-if="!sidebarCollapsed">退出登录</span>
        </div>
      </div>
    </aside>

    <main class="main-content">
      <router-view :key="$route.path"></router-view>
    </main>
  </div>
</template>

<script>
import "@/assets/css/bootstrap.min.css";
import "@/assets/css/index.css";
import "@/assets/css/indextext.less";
import axios from "axios";
import { API_BASE, API_PATHS } from "@/config/api.js";

export default {
  name: "usersPages",
  data() {
    return {
      sidebarCollapsed: false,
      activeMenu: 'welcome',
      activeGroup: null,
      expandedGroups: { visual: true, compute: false, knowledge: false },
      user_role: Number(sessionStorage.getItem("user_role")) || 1,
      userCard: {
        displayName: "加载中…",
        tierLabel: "",
        quotaLimit: 0,
        quotaUsed: 0,
        llmTokensLeft: null,
        tierKey: "FREE",
      },
    };
  },
  computed: {
    quotaRemaining() {
      const lim = this.userCard.quotaLimit || 0;
      const used = this.userCard.quotaUsed || 0;
      return Math.max(0, lim - used);
    },
    quotaUsedPercent() {
      const lim = this.userCard.quotaLimit || 0;
      if (lim <= 0) return 0;
      return Math.min(100, ((this.userCard.quotaUsed || 0) / lim) * 100);
    },
    llmTokensHint() {
      const n = this.userCard.llmTokensLeft;
      if (n == null) return "—";
      if (n >= 10000) return `${Math.round(n / 10000)} 万`;
      return String(n);
    },
    userPlanHint() {
      const tier = (this.userCard.tierKey || "FREE").toUpperCase();
      const m = {
        FREE: "基础试用与项目初筛",
        PRO: "增强问答与知识检索",
        ENTERPRISE: "企业咨询与项目支持",
        ENT: "企业咨询与项目支持",
        GOV: "区域咨询与合作支持",
      };
      return m[tier] || "农业碳资产服务";
    },
  },
  mounted() {
    this.updateUserRole();
    this.checkActiveRoute();
    this.fetchUserMe();
  },
  watch: { '$route'() { this.checkActiveRoute(); } },
  methods: {
    updateUserRole() { const role = Number(sessionStorage.getItem("user_role")); if (role !== this.user_role) this.user_role = role; },
    mapTierLabel(tier) {
      const m = { FREE: "免费版", PRO: "专业版", ENTERPRISE: "企业合作方案", ENT: "企业合作方案", GOV: "政务合作方案" };
      return (tier && m[tier]) || tier || "会员";
    },
    async fetchUserMe() {
      const token = sessionStorage.getItem("access_token");
      const fallbackName =
        sessionStorage.getItem("user_name") ||
        sessionStorage.getItem("user_account") ||
        "用户";
      if (!token) {
        this.userCard = {
          displayName: fallbackName,
          tierLabel: this.mapTierLabel("FREE"),
          quotaLimit: 0,
          quotaUsed: 0,
          llmTokensLeft: null,
          tierKey: "FREE",
        };
        return;
      }
      try {
        const { data: resp } = await axios.get(`${API_BASE}${API_PATHS.USER_ME}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (resp.code !== 0 || !resp.data) {
          this.userCard = {
            displayName: fallbackName,
            tierLabel: this.mapTierLabel("FREE"),
            quotaLimit: 0,
            quotaUsed: 0,
            llmTokensLeft: null,
            tierKey: "FREE",
          };
          return;
        }
        const d = resp.data;
        const q = d.quota || {};
        this.userCard = {
          displayName: (d.realname && d.realname.trim()) || d.account || fallbackName,
          tierLabel: this.mapTierLabel(d.tier),
          quotaLimit: Number(q.dailyReportLimit) || 0,
          quotaUsed: Number(q.dailyReportUsed) || 0,
          llmTokensLeft: q.llmTokensLeft != null ? Number(q.llmTokensLeft) : null,
          tierKey: d.tier || "FREE",
        };
      } catch (_) {
        this.userCard = {
          displayName: fallbackName,
          tierLabel: this.mapTierLabel("FREE"),
          quotaLimit: 0,
          quotaUsed: 0,
          llmTokensLeft: null,
          tierKey: "FREE",
        };
      }
    },
    checkActiveRoute() {
      const path = this.$route.path;
      if (path.includes('/agent')) this.activeMenu = 'agent';
      else if (path.includes('/welcome')) this.activeMenu = 'welcome';
      else this.activeMenu = null;

      if (path.includes('/userhome/knowledge/') || path.includes('/userhome/carbonKnowledge')) {
        this.expandedGroups.knowledge = true;
      }
      if (path.includes('/userhome/carbonMap') || path.includes('/userhome/carbonSink')) {
        this.expandedGroups.visual = true;
      }
      if (path.includes('/userhome/calculate') || path.includes('/userhome/carbonTrade')) {
        this.expandedGroups.compute = true;
      }
    },
    isRouteActive(path) { return this.$route.path === path; },
    toggleSidebar() { this.sidebarCollapsed = !this.sidebarCollapsed; },
    toggleGroup(group) { this.expandedGroups[group] = !this.expandedGroups[group]; this.activeGroup = this.expandedGroups[group] ? group : null; },
    navigateTo(path) { this.$router.push(path); },
    logout() {
      sessionStorage.removeItem("user_id"); sessionStorage.removeItem("user_role"); sessionStorage.removeItem("token");
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("username"); sessionStorage.removeItem("welcome-need-refresh");
      sessionStorage.removeItem("carbonSink-need-refresh"); sessionStorage.removeItem("carbonMap-need-refresh");
      sessionStorage.removeItem("xtree-need-refresh");
      this.$router.replace("/login").catch(() => { window.location.href = "/#/login"; });
    }
  }
};
</script>

<style scoped>
.user-layout {
  display: flex;
  min-height: 100vh;
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
}

.sidebar {
  width: 280px;
  background: linear-gradient(180deg, #2d5a3b 0%, #1a3a25 100%);
  display: flex;
  flex-direction: column;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  z-index: 100;
  overflow-y: auto;
  box-shadow: 2px 0 12px rgba(0, 0, 0, 0.1);
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
}

.sidebar.collapsed {
  width: 80px;
}

.logo-area {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.15);
}

.logo-text {
  font-size: 18px;
  line-height: 1;
  font-weight: 600;
  color: #ffffff;
  letter-spacing: 1px;
}

.collapse-btn {
  background: rgba(255, 255, 255, 0.15);
  border: none;
  border-radius: 8px;
  color: #ffffff;
  cursor: pointer;
  padding: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.collapse-btn:hover {
  background: rgba(255, 255, 255, 0.25);
}

.user-card {
  margin: 16px;
  padding: 12px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  display: flex;
  gap: 12px;
}

.user-info {
  flex: 1;
}

.user-name {
  color: #ffffff;
  font-size: 14px;
  line-height: 1.3;
  font-weight: 600;
  margin-bottom: 4px;
}

.user-plan {
  color: #ffd93d;
  font-size: 11px;
  line-height: 1.2;
  margin-bottom: 4px;
}

.user-plan-hint {
  font-size: 10px;
  line-height: 1.35;
  color: rgba(255, 255, 255, 0.62);
  margin-bottom: 8px;
}

.user-quota {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.7);
}

.user-quota-tokens {
  margin-top: 6px;
}

.token-hint {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.55);
  line-height: 1.4;
}

.quota-bar {
  height: 3px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 2px;
  margin-bottom: 6px;
  overflow: hidden;
}

.quota-fill {
  height: 100%;
  background: #ffd93d;
  border-radius: 2px;
}

.user-card-mini {
  margin: 16px;
  padding: 12px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  display: flex;
  justify-content: center;
}

.nav-menu {
  flex: 1;
  padding: 8px 12px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 16px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  color: rgba(255, 255, 255, 0.85);
  margin-bottom: 4px;
  min-height: 48px;
}

.nav-item .nav-text {
  font-size: 14px;
  line-height: 1.25;
  font-weight: 600;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.15);
  color: #ffffff;
}

.nav-item.active {
  background: rgba(255, 255, 255, 0.2);
  color: #ffffff;
  border-left: 2px solid #ffd93d;
}

.nav-item.highlight {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.badge {
  background: #ffd93d;
  color: #1a3a25;
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 20px;
  font-weight: 600;
  margin-left: auto;
}

.nav-group {
  margin-bottom: 4px;
}

.nav-group-header {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 16px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  color: rgba(255, 255, 255, 0.85);
  min-height: 48px;
}

.nav-group-header .nav-text {
  font-size: 14px;
  line-height: 1.25;
  font-weight: 600;
}

.nav-group-header:hover {
  background: rgba(255, 255, 255, 0.15);
  color: #ffffff;
}

.group-arrow {
  margin-left: auto;
  transition: transform 0.2s;
  color: rgba(255, 255, 255, 0.6);
}

.nav-group-items {
  padding: 8px 0 4px 46px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.group-section-label {
  font-size: 11px;
  line-height: 1.2;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.38);
  padding: 4px 12px 0;
}

.nav-subitem {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  min-height: 44px;
  border-radius: 12px;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.78);
  transition: all 0.2s ease;
  border: 1px solid transparent;
}

.nav-subitem-simple {
  gap: 8px;
}

.nav-subitem-simple span:last-child {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.25;
}

.sub-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.52);
  flex-shrink: 0;
}

.nav-subitem.active .sub-dot {
  background: #ffd93d;
}

.nav-subitem:hover {
  color: #ffffff;
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.1);
}

.nav-subitem.active {
  background: linear-gradient(135deg, rgba(255, 217, 61, 0.18), rgba(255, 255, 255, 0.1));
  border-color: rgba(255, 217, 61, 0.38);
  color: #ffffff;
  box-shadow: 0 8px 18px rgba(7, 18, 11, 0.18);
}

.sub-badge {
  width: 24px;
  height: 24px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: #1a3a25;
  background: rgba(255, 255, 255, 0.85);
  flex-shrink: 0;
}

.nav-subitem.active .sub-badge {
  background: #ffd93d;
}

.sub-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.sub-copy span {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.25;
}

.sub-copy small {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.56);
  line-height: 1.25;
}

.nav-subitem.active .sub-copy small {
  color: rgba(255, 255, 255, 0.76);
}

.footer-nav {
  padding: 16px 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  margin-top: auto;
}

.main-content {
  flex: 1;
  margin-left: 280px;
  background: transparent;
  min-height: 100vh;
  transition: margin-left 0.3s ease;
}

.sidebar.collapsed + .main-content {
  margin-left: 80px;
}

.sidebar::-webkit-scrollbar {
  width: 4px;
}

.sidebar::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.1);
}

.sidebar::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.3);
  border-radius: 4px;
}

@media (max-width: 960px) {
  .sidebar {
    width: 76px;
  }

  .logo-area {
    justify-content: center;
    padding: 18px 10px;
  }

  .logo-text,
  .user-card,
  .nav-text,
  .badge,
  .group-arrow,
  .footer-nav .nav-text {
    display: none !important;
  }

  .collapse-btn {
    display: none;
  }

  .user-card-mini {
    display: flex;
    margin: 12px 10px;
    padding: 10px;
  }

  .nav-menu {
    padding: 8px 10px;
  }

  .nav-item,
  .nav-group-header {
    justify-content: center;
    padding: 12px 10px;
    gap: 0;
  }

  .nav-group-items {
    display: none !important;
  }

  .footer-nav {
    padding: 14px 10px;
  }

  .main-content {
    margin-left: 76px;
  }

  .sidebar.collapsed + .main-content {
    margin-left: 76px;
  }
}
</style>
