<template>
  <div class="trade-page">
    <section class="hero-shell">
      <div class="hero-copy">
        <div class="hero-kicker">农业碳资产服务</div>
        <h1>农业碳资产开发与收益测算服务</h1>
        <p class="hero-lead">
          提供项目识别、收益测算、规则参考与智能问答能力，服务农业碳资产开发研判。
        </p>
        <div class="hero-actions">
          <button class="solid-btn" @click="scrollToSection('estimateSection')">进入收益测算</button>
          <button class="ghost-btn" @click="openOverviewTab('membership')">查看使用额度</button>
          <button class="ghost-btn" @click="scrollToSection('flowSection')">查看参与路径</button>
        </div>
        <div class="hero-note">
          当前为平台开放阶段，基础功能面向注册用户开放。
        </div>
      </div>

      <aside class="hero-side">
        <div class="plan-panel">
          <div class="account-pill">
            <span>当前账号</span>
            <strong>{{ currentMembership.displayName }}</strong>
          </div>
          <div class="panel-label">当前使用额度</div>
          <div class="panel-title">{{ activePlan.label }}</div>
          <div class="panel-subtitle">{{ currentMembership.tierHint }}</div>
          <div class="stage-note">当前阶段：基础能力开放</div>
          <div class="panel-meta">
            <div>
              <span class="meta-name">今日问答额度</span>
              <strong>{{ quotaRemaining }} / {{ userQuota.limit }}</strong>
            </div>
            <div>
              <span class="meta-name">模型调用额度</span>
              <strong>{{ llmTokensHint }}</strong>
            </div>
          </div>
          <div class="panel-tags">
            <span v-for="item in activePlan.highlights.slice(0, 3)" :key="item">{{ item }}</span>
          </div>
          <div class="panel-tip">{{ activePlan.description }}</div>
          <button class="mini-btn" @click="openOverviewTab('membership')">
            查看额度说明
          </button>
        </div>

        <div class="market-mini-grid">
          <article v-for="metric in marketMetrics" :key="metric.key" class="mini-metric">
            <span class="metric-label">{{ metric.label }}</span>
            <strong>{{ metric.value }}</strong>
            <small>{{ metric.note }}</small>
          </article>
        </div>
      </aside>
    </section>

    <section ref="overviewSection" class="section-shell tab-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">核心信息</span>
          <h2>{{ activeOverviewTabLabel }}</h2>
        </div>
      </div>

      <div class="tab-nav">
        <button
          v-for="tab in overviewTabs"
          :key="tab.key"
          :class="['tab-chip', { active: activeOverviewTab === tab.key }]"
          @click="activeOverviewTab = tab.key"
        >
          {{ tab.label }}
        </button>
      </div>

      <div v-if="activeOverviewTab === 'audience'" class="audience-grid">
        <article v-for="role in audienceRoles" :key="role.key" class="audience-card">
          <div class="audience-head">
            <div class="role-code">{{ role.code }}</div>
            <div>
              <h3>{{ role.title }}</h3>
              <span>{{ role.tag }}</span>
            </div>
          </div>
          <ul>
            <li v-for="item in role.points" :key="item">{{ item }}</li>
          </ul>
          <div class="audience-foot">{{ role.action }}</div>
        </article>
      </div>

      <div v-else-if="activeOverviewTab === 'capability'" class="capability-grid">
        <article v-for="capability in capabilityCards" :key="capability.key" class="capability-card">
          <div class="capability-index">{{ capability.index }}</div>
          <h3>{{ capability.title }}</h3>
          <p>{{ capability.description }}</p>
          <div class="capability-output">{{ capability.output }}</div>
        </article>
      </div>

      <div v-else-if="activeOverviewTab === 'project'" class="project-grid">
        <article
          v-for="project in projectCatalog"
          :key="project.key"
          :class="['project-card', { active: project.key === form.measureType }]"
        >
          <div class="project-head">
            <div>
              <span class="project-badge">{{ project.badge }}</span>
              <h3>{{ project.name }}</h3>
            </div>
            <span :class="['support-tag', project.calcSupported ? 'support-on' : 'support-off']">
              {{ project.calcSupported ? '在线测算支持' : '项目识别参考' }}
            </span>
          </div>
          <p>{{ project.summary }}</p>
          <div class="project-meta">
            <div>
              <span>适用对象</span>
              <strong>{{ project.target }}</strong>
            </div>
            <div>
              <span>规则定位</span>
              <strong>{{ project.ruleLabel }}</strong>
            </div>
          </div>
          <div class="project-lines">
            <div><span>输入参数</span><strong>{{ project.inputs.join(' / ') }}</strong></div>
            <div><span>输出结果</span><strong>{{ project.outputs.join(' / ') }}</strong></div>
          </div>
        </article>
      </div>

      <div v-else class="membership-stack">
        <div class="experience-banner">
          当前为平台开放阶段，基础功能面向注册用户开放。
        </div>
        <div class="plan-grid compact-plan-grid">
          <article
            v-for="plan in membershipPlans"
            :key="plan.role"
            :class="['plan-card', { active: isPlanActive(plan.role) }]"
          >
            <div class="plan-top">
              <div>
                <span class="plan-chip">{{ plan.badge }}</span>
                <h3>{{ plan.label }}</h3>
              </div>
              <span class="plan-price">{{ plan.price }}</span>
            </div>
            <div class="plan-quota">
              <div><span>每日问答</span><strong>{{ plan.dailyReports }}</strong></div>
              <div><span>模型调用额度</span><strong>{{ plan.llmTokens }}</strong></div>
            </div>
            <ul class="plan-points compact-points">
              <li v-for="item in plan.highlights" :key="item">{{ item }}</li>
            </ul>
          </article>
        </div>

      </div>
    </section>

    <section ref="estimateSection" class="section-shell estimate-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">测算规则</span>
          <h2>收益测算</h2>
        </div>
      </div>

      <div class="estimate-grid">
        <article class="form-panel">
          <div class="panel-header">
            <h3>项目参数输入</h3>
            <span>当前在线支持 {{ calcSupportedCount }} 类种植场景</span>
          </div>

          <label>措施类型</label>
          <select v-model="form.measureType">
            <option
              v-for="project in calcProjectOptions"
              :key="project.key"
              :value="project.key"
            >
              {{ project.name }}
            </option>
          </select>

          <div class="two-col">
            <div>
              <label>面积（亩）</label>
              <input v-model.number="form.areaMu" type="number" min="0" placeholder="例如：500" />
            </div>
            <div>
              <label>实施年限（年）</label>
              <input v-model.number="form.years" type="number" min="1" placeholder="例如：3" />
            </div>
          </div>

          <div class="two-col">
            <div>
              <label>碳价参考（元/吨CO₂e）</label>
              <input v-model.number="form.carbonPrice" type="number" min="0" placeholder="例如：70.76" />
            </div>
            <div>
              <label>参与方式</label>
              <select v-model="form.participantMode">
                <option value="aggregate">聚合项目</option>
                <option value="enterprise">企业项目</option>
                <option value="regional">区域试点</option>
              </select>
            </div>
          </div>

          <div class="measure-summary">
            <div class="summary-line">
              <span>当前场景</span>
              <strong>{{ selectedProject.scene }}</strong>
            </div>
            <div class="summary-line">
              <span>适用对象</span>
              <strong>{{ selectedProject.target }}</strong>
            </div>
            <div class="summary-line">
              <span>规则说明</span>
              <strong>{{ selectedProject.ruleLabel }}</strong>
            </div>
          </div>

          <button class="solid-btn wide" :disabled="calculating" @click="calculate">
            {{ calculating ? '正在生成测算结果...' : '生成测算结果' }}
          </button>
        </article>

        <article class="result-panel">
          <div class="panel-header">
            <h3>测算结果</h3>
            <span>{{ result ? result.ruleType : '等待输入' }}</span>
          </div>

          <template v-if="result">
            <div class="result-hero">
              <div>
                <span>预计减排 / 增汇量</span>
                <strong>{{ formatNumber(result.totalCO2e) }} 吨 CO₂e</strong>
              </div>
              <div>
                <span>可交易碳量参考</span>
                <strong>{{ formatNumber(result.tradeable) }} 吨 CO₂e</strong>
              </div>
              <div>
                <span>中性收益估算</span>
                <strong>{{ formatCurrency(result.revenue) }}</strong>
              </div>
            </div>

            <div class="scenario-list">
              <article v-for="scenario in result.scenarios" :key="scenario.key" class="scenario-card">
                <div class="scenario-head">
                  <h4>{{ scenario.label }}</h4>
                  <span>x{{ formatMultiplier(scenario.multiplier) }}</span>
                </div>
                <div class="scenario-main">{{ formatCurrency(scenario.revenue) }}</div>
                <div class="scenario-sub">{{ formatNumber(scenario.tradeable) }} 吨 CO₂e 可转化</div>
              </article>
            </div>

            <div class="result-block">
              <h4>主要影响因素</h4>
              <ul>
                <li v-for="item in influenceFactors" :key="item">{{ item }}</li>
              </ul>
            </div>

            <div class="result-block">
              <h4>系统提示</h4>
              <ul>
                <li v-for="item in result.assumptions" :key="item">{{ item }}</li>
              </ul>
            </div>
          </template>

          <div v-else class="result-empty">
            <div class="empty-code">01</div>
            <h4>项目初步测算</h4>
            <p>
              输入面积、年限与碳价后，系统按参考测算规则生成收益区间结果。
            </p>
          </div>
        </article>
      </div>
    </section>

    <section class="section-shell compact-market-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">补充参考</span>
          <h2>市场参考</h2>
        </div>
        <button class="collapse-btn" @click="marketExpanded = !marketExpanded">
          {{ marketExpanded ? '收起' : '展开详情' }}
        </button>
      </div>

      <div class="market-strip">
        <button
          v-for="metric in marketMetrics"
          :key="metric.key"
          :class="['market-pill', { active: activeMarketTab === metric.key }]"
          @click="activeMarketTab = metric.key"
        >
          <span class="market-pill-label">{{ metric.label }}</span>
          <strong>{{ metric.value }}</strong>
        </button>
      </div>

      <article v-if="marketExpanded" class="market-focus-card">
        <div class="metric-top">
          <span class="metric-tag">{{ activeMarketMetric.tag }}</span>
          <a :href="activeMarketMetric.url" target="_blank" rel="noopener noreferrer">来源</a>
        </div>
        <div class="market-focus-main">
          <div>
            <div class="metric-value">{{ activeMarketMetric.value }}</div>
            <div class="metric-name">{{ activeMarketMetric.label }}</div>
          </div>
          <div class="market-focus-side">
            <div class="metric-note">{{ activeMarketMetric.note }}</div>
            <div class="metric-date">{{ activeMarketMetric.date }}</div>
          </div>
        </div>
      </article>
    </section>

    <section ref="flowSection" class="section-shell closing-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">补充信息</span>
          <h2>{{ activeClosingTab === 'flow' ? '参与路径' : '数据来源' }}</h2>
        </div>
      </div>

      <div class="closing-topbar">
        <div class="tab-nav compact-tab-nav">
          <button
            :class="['tab-chip', { active: activeClosingTab === 'flow' }]"
            @click="activeClosingTab = 'flow'"
          >
            参与路径
          </button>
          <button
            :class="['tab-chip', { active: activeClosingTab === 'source' }]"
            @click="activeClosingTab = 'source'"
          >
            数据来源
          </button>
        </div>
        <button v-if="activeClosingTab === 'flow'" class="collapse-btn" @click="flowExpanded = !flowExpanded">
          {{ flowExpanded ? '收起' : `展开其余 ${hiddenFlowCount} 步` }}
        </button>
      </div>

      <div class="action-rail">
        <button class="action-pill solid" @click="scrollToSection('estimateSection')">进入测算</button>
          <button class="action-pill" @click="openOverviewTab('membership')">查看额度</button>
        <a class="action-pill link" href="https://www.cets.org.cn/" target="_blank" rel="noopener noreferrer">
          访问 CETS
        </a>
      </div>

      <div v-if="activeClosingTab === 'flow'">
        <div class="flow-timeline">
          <article v-for="step in visibleFlowSteps" :key="step.index" class="flow-item">
            <div class="flow-rail">
              <div class="flow-index">{{ step.index }}</div>
              <div class="flow-line"></div>
            </div>
            <div class="flow-card">
              <div class="flow-card-head">
                <h3>{{ step.title }}</h3>
                <span class="flow-brief">{{ step.support }}</span>
              </div>
              <p>{{ step.description }}</p>
            </div>
          </article>
        </div>

        <div v-if="!flowExpanded && hiddenFlowCount > 0" class="flow-fold-note">
          其余 {{ hiddenFlowCount }} 步已折叠显示。
        </div>
      </div>

      <div v-else class="source-panel compact-source-panel">
        <div class="panel-header">
          <h3>数据来源与口径说明</h3>
          <span>优先使用官方公开数据</span>
        </div>
        <div class="source-list accordion-list">
          <article
            v-for="(source, index) in sourceLinks"
            :key="source.title"
            :class="['source-item', 'accordion-item', { open: openSourceIndex === index }]"
          >
            <button class="source-toggle" @click="toggleSource(index)">
              <div>
                <strong>{{ source.title }}</strong>
                <span>{{ source.date }}</span>
              </div>
              <em>{{ openSourceIndex === index ? '收起' : '展开' }}</em>
            </button>
            <div v-if="openSourceIndex === index" class="source-detail">
              <p>{{ source.note }}</p>
              <a :href="source.url" target="_blank" rel="noopener noreferrer" class="text-link">
                访问原始来源
              </a>
            </div>
          </article>
        </div>
      </div>
    </section>

  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import {
  buildUserMembershipViewModel,
  formatQuotaTokenHint,
  normalizeRole
} from '@/utils/membership.js'

const PROJECT_CATALOG = [
  {
    key: 'straw_return',
    badge: 'P01',
    name: '秸秆还田',
    scene: '种植业固碳与土壤质量提升场景',
    target: '农户 / 合作社 / 种植基地',
    summary: '适用于土壤有机质提升、地力改良和低碳耕作场景，可作为种植端项目初步筛选入口。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['增汇量参考', '收益区间'],
    ruleLabel: '参考测算规则',
    calcSupported: true,
    multipliers: [0.82, 1.0, 1.18]
  },
  {
    key: 'reduced_fertilizer',
    badge: 'P02',
    name: '减量施肥',
    scene: '投入优化与氧化亚氮减排场景',
    target: '农户 / 农技人员 / 合作社',
    summary: '适用于资源投入优化与减排收益联动分析，用于评估施肥优化带来的减排潜力。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['减排量参考', '收益区间'],
    ruleLabel: '参考测算规则',
    calcSupported: true,
    multipliers: [0.8, 1.0, 1.15]
  },
  {
    key: 'conservation_tillage',
    badge: 'P03',
    name: '保护性耕作',
    scene: '少免耕与土壤碳汇提升场景',
    target: '合作社 / 规模经营主体 / 企业',
    summary: '适用于“土壤碳汇 + 长周期管理”场景，适合以区间方式评估潜在收益。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['增汇量参考', '收益区间'],
    ruleLabel: '参考测算规则',
    calcSupported: true,
    multipliers: [0.84, 1.0, 1.2]
  },
  {
    key: 'water_management',
    badge: 'P04',
    name: '节水灌溉优化',
    scene: '水稻甲烷减排与水资源管理场景',
    target: '水稻种植主体 / 合作社 / 区域试点',
    summary: '适用于农业减排、方法学适配和聚合开发场景，可直观看到灌溉优化带来的减排潜力。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['减排量参考', '收益区间'],
    ruleLabel: '参考测算规则',
    calcSupported: true,
    multipliers: [0.78, 1.0, 1.22]
  },
  {
    key: 'manure_biogas',
    badge: 'P05',
    name: '规模化猪场粪污沼气回收利用工程',
    scene: '养殖工程减排项目',
    target: '养殖企业 / 园区 / 政务试点',
    summary: '该类场景已有农业相关方法学公开发布，更适合进入企业或区域项目开发流程，不建议直接按面积粗略估算。',
    inputs: ['养殖规模', '运行周期', '工程边界'],
    outputs: ['项目匹配建议', '开发路径说明'],
    ruleLabel: '官方方法学已发布',
    calcSupported: false
  },
  {
    key: 'agri_waste',
    badge: 'P06',
    name: '农业废弃物集中处理工程',
    scene: '农业废弃物工程减排项目',
    target: '企业 / 园区 / 政务采购场景',
    summary: '适用于项目识别、档案整理和后续企业或区域协作场景，可支撑集中化项目管理。',
    inputs: ['处理规模', '项目边界', '运行周期'],
    outputs: ['项目匹配建议', '开发路径说明'],
    ruleLabel: '官方方法学已发布',
    calcSupported: false
  }
]

const MEMBERSHIP_PLANS = [
  {
    role: 'USER',
    badge: '当前开放',
    label: '普通用户',
    price: '当前免费开放',
    dailyReports: '不限次',
    llmTokens: '不限次',
    description: '当前比赛演示阶段，普通用户可直接使用平台全部核心能力，无次数限制。',
    recommendedFor: '适合注册后直接体验全部功能',
    highlights: ['收益测算免费开放', '智能问答免费开放', '知识检索与图谱免费开放']
  },
  {
    role: 'ADMIN',
    badge: '全部权限',
    label: '管理员',
    price: '当前免费开放',
    dailyReports: '不限次',
    llmTokens: '不限次',
    description: '管理员默认拥有全部权限，当前阶段同样免费开放全部服务，且不受使用次数限制。',
    recommendedFor: '适合平台维护、全功能演示与管理验证',
    highlights: ['全部页面与能力可用', '问答与测算不限次', '全量联调与演示权限']
  }
]

export default {
  name: 'carbonTrade',
  data() {
    return {
      marketMetrics: [
        {
          key: 'cets_avg',
          label: '全国碳市场均价',
          value: '62.36 元/吨',
          note: '2025 年配额全年交易均价',
          date: '生态环境部 · 2026-01-01',
          tag: '官方',
          url: 'https://www.mee.gov.cn/ywgz/ydqhbh/wsqtkz/202601/t20260101_1139528.shtml'
        },
        {
          key: 'cets_close',
          label: '全国碳市场收盘价',
          value: '74.63 元/吨',
          note: '2025 年底收盘价',
          date: '生态环境部 · 2026-01-01',
          tag: '官方',
          url: 'https://www.mee.gov.cn/ywgz/ydqhbh/wsqtkz/202601/t20260101_1139528.shtml'
        },
        {
          key: 'ccer_avg',
          label: 'CCER 均价参考',
          value: '70.76 元/吨',
          note: '2025 年全年交易均价',
          date: '生态环境部 · 2026-01-01',
          tag: '官方',
          url: 'https://www.mee.gov.cn/ywgz/ydqhbh/wsqtkz/202601/t20260101_1139528.shtml'
        },
        {
          key: 'agri_method',
          label: '农业相关方法学',
          value: '2 项已发布',
          note: '规模化猪场粪污沼气回收利用工程、农业废弃物集中处理工程',
          date: '生态环境部办公厅 / 农业农村部办公厅 · 2025-12-17',
          tag: '政策',
          url: 'https://www.mee.gov.cn/xxgk2018/xxgk/xxgk06/202512/t20251217_1138026.html'
        }
      ],
      audienceRoles: [
        {
          key: 'farmer',
          code: 'A1',
          title: '农户 / 合作社',
          tag: '适合聚合参与',
          points: [
            '地块较集中，愿意记录农事数据',
        '适合开展收益测算与项目研判',
            '更适合通过合作社或服务机构聚合开发'
          ],
    action: '建议先完成项目测算，再结合智能问答研判适配路径。'
        },
        {
          key: 'enterprise',
          code: 'A2',
          title: '农业企业',
          tag: '适合独立开发',
          points: [
            '适合种植基地、养殖场、农业废弃物处理场景',
            '适合先做项目测算、知识检索与方案咨询',
            '更适合企业合作方案的问答额度与服务支持'
          ],
          action: '建议先完成测算，再结合知识服务判断项目推进方式。'
        },
        {
          key: 'government',
          code: 'A3',
          title: '政府 / 园区',
          tag: '适合区域采购',
          points: [
            '适合县域试点、区域咨询与政策研究场景',
            '适合统一查看市场参考、项目类型与测算逻辑',
            '适合区域平台建设与公共服务场景'
          ],
          action: '建议以区域试点咨询和统一展示口径为主。'
        }
      ],
      capabilityCards: [
        {
          key: 'identify',
          index: '01',
          title: '项目识别',
          description: '基于作物、区域、措施与活动数据判断当前场景更接近哪类农业减排或增汇项目。',
          output: '输出：项目类型建议 / 适配判断'
        },
        {
          key: 'estimate',
          index: '02',
          title: '碳量测算',
    description: '按面积、年限与参考系数生成减排量或增汇量区间，用于项目前期测算。',
          output: '输出：碳量参考值 / 收益区间'
        },
        {
          key: 'mrv',
          index: '03',
          title: '知识服务',
          description: '结合智能问答、知识检索与图谱信息，辅助理解项目场景、措施含义与相关概念。',
          output: '输出：问答结果 / 关联知识'
        },
        {
          key: 'market',
          index: '04',
          title: '规则参考与路径说明',
          description: '展示项目识别、方法学匹配、初步测算到后续核证转化的参考路径，避免把平台误写成交易所。',
          output: '输出：规则参考 / 路径说明'
        }
      ],
      projectCatalog: PROJECT_CATALOG,
      membershipPlans: MEMBERSHIP_PLANS,
      featureMatrix: [
        {
          name: '基础收益测算',
          tiers: { USER: '支持', ADMIN: '支持' }
        },
        {
          name: '智能问答次数',
          tiers: { USER: '不限次', ADMIN: '不限次' }
        },
        {
          name: '知识检索与百科浏览',
          tiers: { USER: '支持', ADMIN: '支持' }
        },
        {
          name: '图谱查询与可视化',
          tiers: { USER: '支持', ADMIN: '支持' }
        },
        {
          name: '咨询与合作支持',
          tiers: { USER: '支持', ADMIN: '支持' }
        }
      ],
      flowSteps: [
        {
          index: '01',
          title: '数据采集与基线识别',
          description: '先明确项目边界、基础活动数据和对比基线，这是后续项目判断的前提。',
          support: '平台支持：基础数据整理与字段识别'
        },
        {
          index: '02',
          title: '方法学匹配与项目筛选',
          description: '按场景识别更接近哪类农业减排或增汇项目，判断是否具备继续开发基础。',
          support: '平台支持：项目类型建议与规则说明'
        },
        {
          index: '03',
          title: '碳量初步核算',
          description: '先按参考测算规则完成收益区间测算，为项目判断与进一步咨询提供依据。',
          support: '平台支持：三档收益区间展示'
        },
        {
          index: '04',
          title: '审定 / 核证 / 登记',
          description: '真实项目需要由专业机构完成审定、核证和登记工作，平台不直接替代这一环节。',
          support: '平台支持：前期资料辅助整理'
        },
        {
          index: '05',
          title: '交易转化 / 碳普惠应用',
          description: '在符合规则的前提下完成市场转化或区域试点应用，形成碳资产价值表达。',
          support: '平台支持：参与路径说明与政务 / 企业方案'
        }
      ],
      sourceLinks: [
        {
          title: '生态环境部：2025 年全国碳市场平稳有序运行',
          note: '用于页面中的全国碳市场均价、收盘价与 CCER 均价参考。',
          date: '2026-01-01',
          url: 'https://www.mee.gov.cn/ywgz/ydqhbh/wsqtkz/202601/t20260101_1139528.shtml'
        },
        {
          title: '生态环境部办公厅、农业农村部办公厅：发布 2 项农业相关方法学',
          note: '用于页面中的农业项目政策基础说明。',
          date: '2025-12-17',
          url: 'https://www.mee.gov.cn/xxgk2018/xxgk/xxgk06/202512/t20251217_1138026.html'
        },
        {
          title: '阿里云市场：中碳碳盘查 Agent 公开价格',
          note: '用于企业级低碳 SaaS 价格带参考，不作为国家标准价格。',
          date: '公开商品页',
          url: 'https://market.aliyun.com/detail/cmgj00072144'
        },
        {
          title: 'CDP 中国官网：披露管理费 FAQ',
          note: '用于企业/机构低碳服务分层机制参考。',
          date: '公开费用页',
          url: 'https://www.cdp.net/zh/faqs'
        }
      ],
      influenceFactors: [
        '方法学适配情况',
        '项目规模与聚合方式',
        '活动数据完整度',
        '核证与开发成本',
        '成交价格波动'
      ],
      form: {
        measureType: 'straw_return',
        areaMu: 500,
        years: 3,
        carbonPrice: 70.76,
        participantMode: 'aggregate'
      },
      activeMarketTab: 'cets_avg',
      marketExpanded: false,
      activeOverviewTab: 'membership',
      activeClosingTab: 'flow',
      flowExpanded: false,
      openSourceIndex: 0,
      currentRole: 'USER',
      currentMembership: buildUserMembershipViewModel({
        role: 'USER',
        quota: {
          dailyReportLimit: 999999,
          dailyReportUsed: 0,
          llmTokensLeft: 999999999
        }
      }, '平台用户'),
      userQuota: {
        limit: 999999,
        used: 0,
        llmTokensLeft: 999999999
      },
      result: null,
      calculating: false
    }
  },
  computed: {
    calcProjectOptions() {
      return this.projectCatalog.filter(item => item.calcSupported)
    },
    calcSupportedCount() {
      return this.calcProjectOptions.length
    },
    activeMarketMetric() {
      return this.marketMetrics.find(item => item.key === this.activeMarketTab) || this.marketMetrics[0]
    },
    overviewTabs() {
      return [
        { key: 'project', label: '项目类型' },
        { key: 'membership', label: '使用额度与服务支持' },
        { key: 'capability', label: '平台能力' },
        { key: 'audience', label: '适用对象' }
      ]
    },
    activeOverviewTabLabel() {
      const current = this.overviewTabs.find(item => item.key === this.activeOverviewTab)
      return current ? current.label : '核心信息'
    },
    selectedProject() {
      return this.projectCatalog.find(item => item.key === this.form.measureType) || this.calcProjectOptions[0]
    },
    activePlan() {
      return this.membershipPlans.find(item => item.role === normalizeRole(this.currentRole)) || this.membershipPlans[0]
    },
    quotaRemaining() {
      return Math.max(0, (this.userQuota.limit || 0) - (this.userQuota.used || 0))
    },
    visibleFlowSteps() {
      return this.flowExpanded ? this.flowSteps : this.flowSteps.slice(0, 3)
    },
    hiddenFlowCount() {
      return Math.max(0, this.flowSteps.length - 3)
    },
    llmTokensHint() {
      return formatQuotaTokenHint(this.userQuota.llmTokensLeft)
    }
  },
  mounted() {
    this.fetchUserMe()
  },
  methods: {
    isPlanActive(role) {
      return normalizeRole(this.currentRole) === role
    },
    async fetchUserMe() {
      const token = sessionStorage.getItem('access_token')
      const fallbackName =
        sessionStorage.getItem('user_name') ||
        sessionStorage.getItem('user_account') ||
      '平台用户'
      if (!token) {
        this.currentMembership = buildUserMembershipViewModel({
          role: 'USER',
          quota: this.userQuota
        }, fallbackName)
        return
      }
      try {
        const { data: resp } = await axios.get(`${API_BASE}${API_PATHS.USER_ME}`, {
          headers: { Authorization: `Bearer ${token}` }
        })
        if (resp.code !== 0 || !resp.data) return
        this.currentMembership = buildUserMembershipViewModel(resp.data, fallbackName)
        this.currentRole = this.currentMembership.roleKey
        this.userQuota = {
          limit: this.currentMembership.quotaLimit || 999999,
          used: this.currentMembership.quotaUsed || 0,
          llmTokensLeft: this.currentMembership.llmTokensLeft || 999999999
        }
      } catch (_) {
        this.currentMembership = buildUserMembershipViewModel({
          role: 'USER',
          quota: this.userQuota
        }, fallbackName)
      }
    },
    scrollToSection(refName) {
      const node = this.$refs[refName]
      if (!node || typeof node.scrollIntoView !== 'function') return
      node.scrollIntoView({ behavior: 'smooth', block: 'start' })
    },
    openOverviewTab(tabKey) {
      this.activeOverviewTab = tabKey
      this.$nextTick(() => {
        this.scrollToSection('overviewSection')
      })
    },
    toggleSource(index) {
      this.openSourceIndex = this.openSourceIndex === index ? -1 : index
    },
    async calculate() {
      this.calculating = true
      try {
        const payload = {
          measureType: this.form.measureType,
          areaMu: Number(this.form.areaMu) || 0,
          years: Math.max(1, Number(this.form.years) || 1),
          carbonPrice: Number(this.form.carbonPrice) || 0
        }
        const { data } = await axios.post(
          `${API_BASE}${API_PATHS.PORTAL_CARBON_TRADE_ESTIMATE}`,
          payload
        )
        this.result = this.normalizeResult(data, payload)
      } catch (e) {
        console.error(e)
        this.result = this.normalizeResult(null, {
          measureType: this.form.measureType,
          areaMu: Number(this.form.areaMu) || 0,
          years: Math.max(1, Number(this.form.years) || 1),
          carbonPrice: Number(this.form.carbonPrice) || 0
        })
        this.$message.warning('接口返回失败，已使用内置参考规则生成估算结果')
      } finally {
        this.calculating = false
      }
    },
    normalizeResult(data, payload) {
      const project = this.projectCatalog.find(item => item.key === payload.measureType) || this.projectCatalog[0]
      const area = Number(payload.areaMu) || 0
      const years = Math.max(1, Number(payload.years) || 1)
      const price = Number(payload.carbonPrice) || 0
      const factorMap = {
        straw_return: 0.035,
        reduced_fertilizer: 0.022,
        conservation_tillage: 0.03,
        water_management: 0.018
      }
      const baseFactor = Number(data && data.factorPerMuYear) || factorMap[payload.measureType] || 0.03
      const totalCO2e = Number(data && data.totalCO2e) || area * years * baseFactor
      const tradeable = Number(data && data.tradeable) || totalCO2e * 0.9
      const revenue = Number(data && data.revenue) || tradeable * price
      let scenarios = Array.isArray(data && data.scenarios) ? data.scenarios : []
      if (!scenarios.length) {
        scenarios = project.multipliers.map((multiplier, index) => {
          const names = ['保守估算', '中性估算', '理想估算']
          const keys = ['conservative', 'neutral', 'optimistic']
          const scenarioTotal = totalCO2e * multiplier
          const scenarioTradeable = tradeable * multiplier
          return {
            key: keys[index],
            label: names[index],
            multiplier,
            totalCO2e: scenarioTotal,
            tradeable: scenarioTradeable,
            revenue: scenarioTradeable * price
          }
        })
      }
      return {
        ruleType: (data && data.ruleType) || '参考估算',
        totalCO2e,
        tradeable,
        revenue,
        assumptions: (data && data.assumptions) || [
          '当前结果用于项目前期评估，不等同于核证签发口径。',
          '默认按 90% 可交易比例进行模拟，用于形成可交易碳量参考。',
          '建议结合真实项目数据、专业咨询与后续核证流程进一步判断可行性。'
        ],
        scenarios
      }
    },
    formatNumber(value) {
      return Number(value || 0).toFixed(2)
    },
    formatMultiplier(value) {
      return Number(value || 0).toFixed(2)
    },
    formatCurrency(value) {
      return `${Number(value || 0).toFixed(2)} 元`
    }
  }
}
</script>

<style scoped>
.trade-page {
  --ink: #173229;
  --muted: #62766a;
  --line: rgba(23, 50, 41, 0.12);
  --card: rgba(255, 252, 247, 0.94);
  --paper: #f6f3ea;
  --wash: #eef4ea;
  --wash-deep: #dde9db;
  --accent: #2e6b45;
  --accent-deep: #1f4d32;
  --gold: #b28b45;
  --shadow: 0 18px 48px rgba(18, 42, 33, 0.08);
  min-height: calc(100vh - 63px);
  padding: 18px 18px 36px;
  color: var(--ink);
  background:
    radial-gradient(circle at top left, rgba(178, 139, 69, 0.08), transparent 30%),
    linear-gradient(180deg, #f7f5ef 0%, #edf3ec 60%, #f4f2e9 100%);
  box-sizing: border-box;
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
}

.trade-page::before {
  content: "";
  position: fixed;
  inset: 0;
  pointer-events: none;
  background-image: linear-gradient(rgba(23, 50, 41, 0.018) 1px, transparent 1px);
  background-size: 100% 28px;
  opacity: 0.28;
}

.hero-shell,
.section-shell {
  position: relative;
  z-index: 1;
}

.hero-shell {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(300px, 0.9fr);
  gap: 20px;
  margin-bottom: 16px;
}

.hero-copy,
.plan-panel,
.metric-card,
.audience-card,
.capability-card,
.project-card,
.form-panel,
.result-panel,
.plan-card,
.flow-card,
.cta-card,
.source-panel {
  background: var(--card);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}

.hero-copy {
  position: relative;
  border-radius: 18px;
  padding: 24px 24px 22px;
  overflow: hidden;
}

.hero-copy::after {
  content: "";
  position: absolute;
  right: 18px;
  top: 18px;
  width: 160px;
  height: 160px;
  background:
    radial-gradient(circle, rgba(46, 107, 69, 0.24), transparent 62%),
    radial-gradient(circle at 65% 35%, rgba(178, 139, 69, 0.28), transparent 58%);
  filter: blur(6px);
  opacity: 0.9;
}

.hero-kicker,
.section-kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(46, 107, 69, 0.08);
  color: var(--accent-deep);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.hero-copy h1,
.section-header h2,
.project-card h3,
.plan-card h3,
.cta-card h3,
.source-panel h3,
.metric-value {
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
}

.hero-copy h1 {
  position: relative;
  z-index: 1;
  margin: 14px 0 10px;
  font-size: 36px;
  line-height: 1.18;
  letter-spacing: 0;
}

.hero-lead,
.hero-note,
.section-header p,
.audience-card ul,
.capability-card p,
.project-card p,
.plan-description,
.flow-card p,
.cta-card p,
.source-item p {
  color: var(--muted);
}

.hero-lead {
  position: relative;
  z-index: 1;
  max-width: 760px;
  margin: 0;
  font-size: 14px;
  line-height: 1.75;
}

.hero-actions {
  position: relative;
  z-index: 1;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 18px;
}

.solid-btn,
.ghost-btn,
.mini-btn,
.text-link {
  transition: all 0.2s ease;
}

.solid-btn,
.ghost-btn,
.mini-btn {
  border-radius: 10px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}

.solid-btn {
  border: 1px solid var(--accent);
  background: linear-gradient(135deg, var(--accent), #437850);
  color: #f7f8f2;
  padding: 12px 18px;
}

.solid-btn:hover {
  background: linear-gradient(135deg, var(--accent-deep), #336541);
}

.ghost-btn {
  border: 1px solid rgba(46, 107, 69, 0.2);
  background: rgba(255, 255, 255, 0.54);
  color: var(--accent-deep);
  padding: 12px 18px;
}

.ghost-btn:hover,
.ghost-btn.dark {
  background: rgba(46, 107, 69, 0.08);
}

.mini-btn {
  margin-top: 16px;
  padding: 10px 14px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.hero-note {
  position: relative;
  z-index: 1;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed rgba(23, 50, 41, 0.18);
  font-size: 12px;
  line-height: 1.6;
}

.hero-side {
  display: grid;
  gap: 12px;
}

.plan-panel {
  border-radius: 18px;
  padding: 18px;
  color: #f4f5ef;
  background:
    linear-gradient(180deg, rgba(20, 44, 33, 0.96), rgba(27, 62, 44, 0.96)),
    linear-gradient(135deg, rgba(178, 139, 69, 0.18), transparent 50%);
}

.account-pill {
  display: inline-flex;
  align-items: baseline;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.1);
}

.account-pill span {
  font-size: 12px;
  color: rgba(244, 245, 239, 0.64);
}

.account-pill strong {
  font-size: 13px;
  color: #fff;
}

.panel-label {
  margin-top: 14px;
  font-size: 12px;
  color: rgba(244, 245, 239, 0.65);
  letter-spacing: 0.08em;
}

.panel-title {
  margin-top: 6px;
  font-size: 24px;
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
}

.panel-subtitle {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.6;
  color: rgba(244, 245, 239, 0.72);
}

.stage-note {
  margin-top: 10px;
  font-size: 12px;
  line-height: 1.6;
  color: rgba(244, 245, 239, 0.82);
}

.panel-meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.meta-name {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: rgba(244, 245, 239, 0.62);
}

.panel-meta strong {
  font-size: 16px;
}

.panel-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.panel-tags span {
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  font-size: 12px;
}

.panel-tip {
  margin-top: 10px;
  color: rgba(244, 245, 239, 0.78);
  font-size: 12px;
  line-height: 1.6;
}

.market-mini-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.mini-metric {
  border-radius: 14px;
  padding: 14px;
  border: 1px solid var(--line);
  background: rgba(255, 252, 247, 0.82);
}

.mini-metric strong {
  display: block;
  margin-top: 8px;
  font-size: 19px;
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
}

.mini-metric small,
.metric-label {
  display: block;
  margin-top: 6px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.section-shell {
  margin-top: 12px;
}

.tab-shell {
  padding: 0 0 2px;
}

.section-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 10px;
}

.section-header h2 {
  margin: 8px 0 0;
  font-size: 24px;
  line-height: 1.25;
}

.section-header p {
  max-width: 620px;
  margin: 0;
  font-size: 14px;
  line-height: 1.8;
}

.tab-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.compact-tab-nav {
  margin-bottom: 0;
}

.tab-chip {
  min-height: 34px;
  padding: 0 14px;
  border: 1px solid rgba(23, 50, 41, 0.12);
  border-radius: 999px;
  background: rgba(255, 252, 247, 0.72);
  color: var(--muted);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.tab-chip.active {
  border-color: rgba(46, 107, 69, 0.22);
  background: rgba(46, 107, 69, 0.08);
  color: var(--accent-deep);
  box-shadow: inset 0 0 0 1px rgba(46, 107, 69, 0.05);
}

.market-grid,
.audience-grid,
.capability-grid,
.project-grid,
.plan-grid,
.flow-grid,
.source-cta-grid {
  display: grid;
  gap: 12px;
}

.market-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.market-pill,
.market-focus-card,
.collapse-btn {
  border: 1px solid var(--line);
}

.market-pill {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(255, 252, 247, 0.82);
  cursor: pointer;
  text-align: left;
}

.market-pill strong {
  font-size: 18px;
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
  color: var(--accent-deep);
}

.market-pill-label {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.5;
}

.market-pill.active {
  border-color: rgba(46, 107, 69, 0.24);
  background: rgba(46, 107, 69, 0.08);
  box-shadow: inset 0 0 0 1px rgba(46, 107, 69, 0.04);
}

.market-focus-card {
  margin-top: 10px;
  border-radius: 14px;
  padding: 14px 16px;
  background: var(--card);
  box-shadow: var(--shadow);
}

.market-focus-main {
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(260px, 1.05fr);
  gap: 16px;
  align-items: end;
}

.market-focus-side {
  display: grid;
  gap: 6px;
  justify-items: start;
}

.market-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.metric-card {
  border-radius: 14px;
  padding: 14px;
}

.metric-top,
.project-head,
.plan-top,
.scenario-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.metric-top a,
.text-link,
.source-item {
  color: var(--accent-deep);
  text-decoration: none;
}

.metric-tag,
.project-badge,
.plan-chip,
.support-tag {
  display: inline-flex;
  align-items: center;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.metric-tag,
.project-badge,
.plan-chip {
  background: rgba(46, 107, 69, 0.08);
  color: var(--accent-deep);
}

.metric-value {
  margin-top: 14px;
  font-size: 28px;
}

.metric-name {
  margin-top: 6px;
  font-weight: 700;
}

.metric-note,
.metric-date {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--muted);
}

.audience-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.audience-card,
.capability-card,
.project-card,
.plan-card,
.flow-card,
.cta-card,
.source-panel {
  border-radius: 14px;
  padding: 16px;
}

.audience-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 10px;
}

.role-code,
.capability-index,
.flow-index,
.empty-code {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(46, 107, 69, 0.1);
  color: var(--accent-deep);
  font-weight: 800;
}

.audience-head h3,
.capability-card h3,
.project-card h3,
.form-panel h3,
.result-panel h3,
.plan-card h3,
.flow-card h3,
.cta-card h3 {
  margin: 0;
  font-size: 17px;
}

.audience-head span,
.capability-output,
.project-card strong,
.result-panel span,
.flow-support,
.plan-cta {
  color: var(--accent-deep);
}

.audience-card ul,
.plan-points,
.result-block ul {
  margin: 0;
  padding-left: 18px;
  line-height: 1.7;
  font-size: 13px;
}

.audience-foot {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  color: var(--accent-deep);
  font-weight: 700;
}

.capability-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.capability-card p {
  margin: 10px 0 12px;
  font-size: 13px;
  line-height: 1.7;
}

.capability-output {
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  font-weight: 700;
}

.project-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.project-card {
  position: relative;
  overflow: hidden;
}

.project-card.active {
  border-color: rgba(46, 107, 69, 0.34);
  box-shadow: 0 18px 48px rgba(46, 107, 69, 0.12);
}

.project-card.active::after {
  content: "";
  position: absolute;
  inset: 0 0 auto 0;
  height: 4px;
  background: linear-gradient(90deg, var(--accent), var(--gold));
}

.support-on {
  background: rgba(46, 107, 69, 0.12);
  color: var(--accent-deep);
}

.support-off {
  background: rgba(178, 139, 69, 0.12);
  color: #7c5d20;
}

.project-card p {
  margin: 10px 0;
  font-size: 13px;
  line-height: 1.7;
}

.project-meta,
.project-lines,
.plan-quota,
.result-hero,
.panel-meta,
.source-cta-grid {
  display: grid;
  gap: 12px;
}

.project-meta,
.project-lines,
.plan-quota {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.project-meta span,
.project-lines span,
.plan-quota span,
.result-hero span,
.result-block h4,
.result-empty p,
.source-item span {
  display: block;
  font-size: 12px;
  color: var(--muted);
}

.project-meta strong,
.project-lines strong,
.plan-quota strong {
  display: block;
  margin-top: 5px;
  font-size: 13px;
  line-height: 1.6;
}

.estimate-grid {
  display: grid;
  grid-template-columns: minmax(320px, 0.9fr) minmax(0, 1.1fr);
  gap: 12px;
}

.panel-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.panel-header span {
  font-size: 12px;
  color: var(--muted);
}

.form-panel label {
  display: block;
  margin: 10px 0 5px;
  font-size: 13px;
  color: var(--ink);
  font-weight: 700;
}

.form-panel input,
.form-panel select {
  width: 100%;
  min-height: 40px;
  border: 1px solid rgba(23, 50, 41, 0.14);
  border-radius: 10px;
  padding: 0 12px;
  background: rgba(255, 255, 255, 0.8);
  color: var(--ink);
  box-sizing: border-box;
}

.two-col {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.measure-summary {
  margin-top: 14px;
  padding: 12px;
  border-radius: 12px;
  background: linear-gradient(180deg, rgba(46, 107, 69, 0.06), rgba(178, 139, 69, 0.05));
  border: 1px solid rgba(46, 107, 69, 0.1);
}

.summary-line {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 6px 0;
  font-size: 13px;
}

.summary-line + .summary-line {
  border-top: 1px dashed rgba(23, 50, 41, 0.1);
}

.wide {
  width: 100%;
  margin-top: 14px;
}

.wide[disabled] {
  opacity: 0.72;
  cursor: not-allowed;
}

.result-panel {
  display: flex;
  flex-direction: column;
}

.result-hero {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.result-hero > div {
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.68);
  border: 1px solid rgba(23, 50, 41, 0.08);
}

.result-hero strong,
.scenario-main {
  display: block;
  margin-top: 4px;
  font-size: 21px;
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
}

.scenario-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 10px;
}

.scenario-card {
  padding: 12px;
  border-radius: 12px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.8), rgba(238, 244, 234, 0.9));
  border: 1px solid rgba(23, 50, 41, 0.08);
}

.scenario-sub {
  margin-top: 6px;
  font-size: 12px;
  color: var(--muted);
}

.result-block {
  margin-top: 10px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(23, 50, 41, 0.07);
}

.result-block h4,
.result-empty h4 {
  margin: 0 0 8px;
  font-size: 15px;
}

.result-empty {
  min-height: 320px;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  padding: 8px 4px;
}

.result-empty p {
  margin: 8px 0 0;
  max-width: 420px;
  line-height: 1.8;
}

.membership-shell .section-header {
  margin-bottom: 16px;
}

.membership-stack {
  display: grid;
  gap: 10px;
}

.experience-banner {
  padding: 12px 14px;
  border: 1px solid rgba(46, 107, 69, 0.12);
  border-radius: 12px;
  background: rgba(46, 107, 69, 0.06);
  color: var(--accent-deep);
  font-size: 13px;
  line-height: 1.6;
}

.plan-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.compact-plan-grid {
  gap: 10px;
}

.plan-card.active {
  border-color: rgba(46, 107, 69, 0.34);
  background: linear-gradient(180deg, rgba(46, 107, 69, 0.08), rgba(255, 252, 247, 0.94));
}

.plan-price {
  font-size: 18px;
  font-weight: 800;
  color: var(--accent-deep);
}

.plan-description {
  margin: 10px 0 12px;
  min-height: 56px;
  font-size: 13px;
  line-height: 1.65;
}

.plan-points {
  margin-top: 12px;
  font-size: 13px;
}

.compact-points {
  margin-top: 10px;
}

.compact-points li + li {
  margin-top: 2px;
}

.plan-cta {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  font-weight: 700;
}

.source-toggle,
.closing-topbar {
  display: flex;
}

.source-toggle,
.source-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.source-toggle span,
.source-toggle span,
.source-detail p {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}

.flow-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.flow-header-actions {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 10px;
}

.action-rail {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.action-pill {
  min-height: 34px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1px solid rgba(23, 50, 41, 0.12);
  background: rgba(255, 252, 247, 0.78);
  color: var(--accent-deep);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  text-decoration: none;
}

.action-pill.solid {
  border-color: var(--accent);
  background: linear-gradient(135deg, var(--accent), #437850);
  color: #f7f8f2;
}

.action-pill.link {
  display: inline-flex;
  align-items: center;
}

.collapse-btn {
  min-height: 34px;
  padding: 0 14px;
  border-radius: 999px;
  background: rgba(255, 252, 247, 0.72);
  color: var(--accent-deep);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.flow-timeline {
  display: grid;
  gap: 10px;
}

.flow-item {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 12px;
}

.flow-rail {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.flow-line {
  flex: 1;
  width: 1px;
  margin-top: 8px;
  background: rgba(23, 50, 41, 0.12);
}

.flow-item:last-child .flow-line {
  opacity: 0;
}

.flow-card {
  min-height: auto;
}

.flow-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.flow-brief {
  min-width: 180px;
  text-align: right;
  font-size: 12px;
  line-height: 1.5;
  color: var(--accent-deep);
}

.flow-card p {
  margin: 8px 0 0;
  font-size: 13px;
  line-height: 1.7;
}

.flow-fold-note {
  margin-top: 8px;
  font-size: 12px;
  color: var(--muted);
}

.source-cta-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.cta-card .text-link {
  display: inline-block;
  margin-top: 14px;
  font-weight: 700;
}

.source-panel {
  margin-top: 12px;
}

.compact-source-panel {
  margin-top: 0;
}

.source-list {
  display: grid;
  gap: 12px;
}

.accordion-list {
  gap: 8px;
}

.source-item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  padding: 10px 0;
  border-top: 1px dashed rgba(23, 50, 41, 0.1);
}

.accordion-item {
  display: block;
  padding: 0;
  border-top: 0;
  border-radius: 12px;
  border: 1px solid rgba(23, 50, 41, 0.08);
  background: rgba(255, 255, 255, 0.62);
  overflow: hidden;
}

.source-toggle {
  width: 100%;
  padding: 12px 14px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.source-toggle strong {
  display: block;
  font-size: 14px;
}

.source-toggle em {
  font-style: normal;
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-deep);
}

.source-detail {
  padding: 0 14px 14px;
  border-top: 1px dashed rgba(23, 50, 41, 0.1);
}

.source-detail p {
  margin: 10px 0 8px;
}

.source-item:first-child {
  border-top: 0;
  padding-top: 0;
}

.source-item strong {
  font-size: 14px;
}

.source-item p {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 1440px) {
  .market-strip,
  .market-grid,
  .plan-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .flow-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1180px) {
  .hero-shell,
  .estimate-grid,
  .source-cta-grid,
  .audience-grid,
  .capability-grid,
  .project-grid,
  .plan-grid,
  .flow-grid {
    grid-template-columns: 1fr;
  }

  .market-strip,
  .market-grid,
  .scenario-list,
  .result-hero {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .market-focus-main {
    grid-template-columns: 1fr;
    align-items: start;
  }

  .closing-topbar {
    flex-direction: column;
    align-items: flex-start;
  }

  .flow-card-head {
    flex-direction: column;
  }

  .flow-brief {
    min-width: auto;
    text-align: left;
  }

  .section-header {
    flex-direction: column;
    align-items: flex-start;
  }
}

@media (max-width: 820px) {
  .trade-page {
    padding: 14px 12px 28px;
  }

  .hero-copy {
    padding: 18px 16px 16px;
  }

  .hero-copy h1 {
    font-size: 28px;
  }

  .panel-meta,
  .market-mini-grid,
  .market-strip,
  .market-grid,
  .two-col,
  .project-meta,
  .project-lines,
  .plan-quota,
  .result-hero,
  .scenario-list,
  .matrix-header,
  .matrix-row {
    grid-template-columns: 1fr;
  }

  .matrix-header span:not(:first-child),
  .matrix-row span:not(:first-child) {
    text-align: left;
  }

  .action-rail {
    flex-direction: column;
  }

  .flow-item {
    grid-template-columns: 36px minmax(0, 1fr);
  }

  .source-item {
    grid-template-columns: 1fr;
  }
}
</style>
