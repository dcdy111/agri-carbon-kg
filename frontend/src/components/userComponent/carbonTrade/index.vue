<template>
  <div class="trade-page">
    <section class="hero-shell">
      <div class="hero-copy">
        <div class="hero-kicker">农业碳资产服务</div>
        <h1>农业碳资产开发，让低碳耕作变成可衡量收益</h1>
        <p class="hero-lead">
          基于农业数据、知识图谱与碳效算子，提供项目识别、减排/增汇测算、收益预估、
          项目简报与交易路径辅助，页面定位为业务辅助平台而非交易所。
        </p>
        <div class="hero-actions">
          <button class="solid-btn" @click="scrollToSection('estimateSection')">开始收益测算</button>
          <button class="ghost-btn" @click="openOverviewTab('project')">查看适配项目</button>
          <button class="ghost-btn" @click="scrollToSection('flowSection')">了解参与路径</button>
        </div>
        <div class="hero-note">
          当前页面结果用于项目初筛与比赛展示，不构成实际收益承诺。实际项目收益受方法学适配、
          核证成本、项目规模、聚合方式与成交价格影响。
        </div>
      </div>

      <aside class="hero-side">
        <div class="plan-panel">
          <div class="panel-label">当前会员权益</div>
          <div class="panel-title">{{ activePlan.label }}</div>
          <div class="panel-meta">
            <div>
              <span class="meta-name">今日报告额度</span>
              <strong>{{ quotaRemaining }} / {{ userQuota.limit }}</strong>
            </div>
            <div>
              <span class="meta-name">LLM 额度参考</span>
              <strong>{{ llmTokensHint }}</strong>
            </div>
          </div>
          <div class="panel-tags">
            <span v-for="item in activePlan.highlights.slice(0, 3)" :key="item">{{ item }}</span>
          </div>
          <div class="panel-tip">{{ activePlan.description }}</div>
          <button class="mini-btn" @click="openOverviewTab('membership')">
            查看完整权益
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

    <section class="section-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">市场参考</span>
          <h2>市场参考</h2>
        </div>
      </div>

      <div class="market-grid">
        <article v-for="metric in marketMetrics" :key="metric.key" class="metric-card">
          <div class="metric-top">
            <span class="metric-tag">{{ metric.tag }}</span>
            <a :href="metric.url" target="_blank" rel="noopener noreferrer">来源</a>
          </div>
          <div class="metric-value">{{ metric.value }}</div>
          <div class="metric-name">{{ metric.label }}</div>
          <div class="metric-note">{{ metric.note }}</div>
          <div class="metric-date">{{ metric.date }}</div>
        </article>
      </div>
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
              {{ project.calcSupported ? '在线测算支持' : '项目开发展示' }}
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
        <div class="plan-grid compact-plan-grid">
          <article
            v-for="plan in membershipPlans"
            :key="plan.tier"
            :class="['plan-card', { active: isPlanActive(plan.tier) }]"
          >
            <div class="plan-top">
              <div>
                <span class="plan-chip">{{ plan.badge }}</span>
                <h3>{{ plan.label }}</h3>
              </div>
              <span class="plan-price">{{ plan.price }}</span>
            </div>
            <div class="plan-quota">
              <div><span>每日报告</span><strong>{{ plan.dailyReports }}</strong></div>
              <div><span>额度参考</span><strong>{{ plan.llmTokens }}</strong></div>
            </div>
            <ul class="plan-points compact-points">
              <li v-for="item in plan.highlights" :key="item">{{ item }}</li>
            </ul>
          </article>
        </div>

        <div class="feature-matrix compact-matrix">
          <div class="matrix-header">
            <span>能力项</span>
            <span v-for="plan in membershipPlans" :key="plan.tier">{{ plan.label }}</span>
          </div>
          <div v-for="feature in featureMatrix" :key="feature.name" class="matrix-row">
            <span>{{ feature.name }}</span>
            <span v-for="plan in membershipPlans" :key="feature.name + plan.tier">
              {{ feature.tiers[plan.tier] }}
            </span>
          </div>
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
            <h4>先做一次项目初筛</h4>
            <p>
              输入面积、年限与碳价后，系统会按平台演示规则给出三档收益区间，
              用于比赛展示和项目可行性初步判断。
            </p>
          </div>
        </article>
      </div>
    </section>

    <section ref="flowSection" class="section-shell flow-shell">
      <div class="section-header">
        <div>
          <span class="section-kicker">参与路径</span>
          <h2>参与路径</h2>
        </div>
      </div>

      <div class="flow-grid">
        <article v-for="step in flowSteps" :key="step.index" class="flow-card">
          <div class="flow-index">{{ step.index }}</div>
          <h3>{{ step.title }}</h3>
          <p>{{ step.description }}</p>
          <div class="flow-support">{{ step.support }}</div>
        </article>
      </div>
    </section>

    <section class="section-shell source-shell">
      <div class="source-cta-grid">
        <article class="cta-card">
          <span class="section-kicker">下一步</span>
          <h3>生成项目可行性简报</h3>
          <p>适合农户、合作社和企业先完成项目初筛，再进入更深的核算或申报环节。</p>
          <button class="solid-btn" @click="scrollToSection('estimateSection')">先做测算</button>
        </article>

        <article class="cta-card">
          <span class="section-kicker">会员升级</span>
          <h3>查看专业版 / 企业版 / 政务版</h3>
          <p>高级测算、批量项目管理、区域看板与公众开放能力统一放在会员与服务结构里表达。</p>
          <button class="ghost-btn dark" @click="scrollToSection('membershipSection')">查看权益</button>
        </article>

        <article class="cta-card">
          <span class="section-kicker">官方入口</span>
          <h3>进入全国碳排放权交易系统</h3>
          <p>外部市场入口仅作信息参考。你们页面定位为项目辅助服务，不替代交易平台本身。</p>
          <a class="text-link" href="https://www.cets.org.cn/" target="_blank" rel="noopener noreferrer">
            打开 CETS 官网
          </a>
        </article>
      </div>

      <div class="source-panel">
        <div class="panel-header">
          <h3>数据来源与口径说明</h3>
          <span>优先使用官方公开数据</span>
        </div>
        <div class="source-list">
          <a
            v-for="source in sourceLinks"
            :key="source.title"
            :href="source.url"
            target="_blank"
            rel="noopener noreferrer"
            class="source-item"
          >
            <div>
              <strong>{{ source.title }}</strong>
              <p>{{ source.note }}</p>
            </div>
            <span>{{ source.date }}</span>
          </a>
        </div>
      </div>
    </section>
  </div>
</template>

<script>
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

const PROJECT_CATALOG = [
  {
    key: 'straw_return',
    badge: 'P01',
    name: '秸秆还田',
    scene: '种植业固碳与土壤质量提升场景',
    target: '农户 / 合作社 / 种植基地',
    summary: '适合用于展示土壤有机质提升、地力改良和低碳耕作叙事，适合作为种植端项目初筛入口。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['增汇量参考', '收益区间'],
    ruleLabel: '平台演示规则',
    calcSupported: true,
    multipliers: [0.82, 1.0, 1.18]
  },
  {
    key: 'reduced_fertilizer',
    badge: 'P02',
    name: '减量施肥',
    scene: '投入优化与氧化亚氮减排场景',
    target: '农户 / 农技人员 / 合作社',
    summary: '适合在比赛中体现“农业碳效”概念，把资源投入优化和减排收益联系起来。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['减排量参考', '收益区间'],
    ruleLabel: '平台演示规则',
    calcSupported: true,
    multipliers: [0.8, 1.0, 1.15]
  },
  {
    key: 'conservation_tillage',
    badge: 'P03',
    name: '保护性耕作',
    scene: '少免耕与土壤碳汇提升场景',
    target: '合作社 / 规模经营主体 / 企业',
    summary: '适合强调“土壤碳汇 + 长周期管理”的逻辑，页面上更适合做区间收益表达，不适合写成固定承诺。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['增汇量参考', '收益区间'],
    ruleLabel: '平台演示规则',
    calcSupported: true,
    multipliers: [0.84, 1.0, 1.2]
  },
  {
    key: 'water_management',
    badge: 'P04',
    name: '节水灌溉优化',
    scene: '水稻甲烷减排与水资源管理场景',
    target: '水稻种植主体 / 合作社 / 区域试点',
    summary: '适合连接农业减排、方法学适配和聚合开发，页面中可作为最直观的项目故事线。',
    inputs: ['面积', '周期', '碳价'],
    outputs: ['减排量参考', '收益区间'],
    ruleLabel: '平台演示规则',
    calcSupported: true,
    multipliers: [0.78, 1.0, 1.22]
  },
  {
    key: 'manure_biogas',
    badge: 'P05',
    name: '规模化猪场粪污沼气回收利用工程',
    scene: '养殖工程减排项目',
    target: '养殖企业 / 园区 / 政务试点',
    summary: '该类场景已有农业相关方法学公开发布，更适合企业版或政务版叙事，不建议在面积表单中直接粗算。',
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
    summary: '适合展示你们平台从项目识别、档案整理到后续企业/政务协作的商业化能力。',
    inputs: ['处理规模', '项目边界', '运行周期'],
    outputs: ['项目匹配建议', '开发路径说明'],
    ruleLabel: '官方方法学已发布',
    calcSupported: false
  }
]

const MEMBERSHIP_PLANS = [
  {
    tier: 'FREE',
    badge: '基础试用',
    label: '免费版',
    price: '0 元',
    dailyReports: '5 次 / 日',
    llmTokens: '12 万',
    description: '面向比赛演示、普通农户体验和基础查询场景。',
    recommendedFor: '适合个人体验与比赛展示',
    highlights: ['基础收益测算', '基础问答与可视化', '公共案例浏览']
  },
  {
    tier: 'PRO',
    badge: '推荐方案',
    label: '专业版',
    price: '299 元 / 年',
    dailyReports: '30 次 / 日',
    llmTokens: '60 万',
    description: '面向合作社骨干、农技人员和小型经营主体，强调分析深度与报告能力。',
    recommendedFor: '适合合作社与农技人员',
    highlights: ['高级图上计算', '专业版 PDF 报告', '历史项目档案']
  },
  {
    tier: 'ENTERPRISE',
    badge: '企业协作',
    label: '企业版',
    price: '6800 元 / 年起',
    dailyReports: '200 次 / 日',
    llmTokens: '240 万',
    description: '面向农业企业、养殖企业和项目开发机构，强调多项目协作与台账管理。',
    recommendedFor: '适合企业项目开发',
    highlights: ['批量项目测算', '多账号协作', '企业碳资产台账']
  },
  {
    tier: 'GOV',
    badge: '区域开放',
    label: '政务版',
    price: '1 万 - 3 万元 / 年 / 县域',
    dailyReports: '999 次 / 日',
    llmTokens: '500 万',
    description: '面向县域、园区和农业主管部门，强调区域治理、公众开放和监管视图。',
    recommendedFor: '适合县域采购与公共服务',
    highlights: ['区域看板', '公众端开放能力', '专题页面与培训支持']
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
            '适合先做收益测算和项目初筛',
            '更适合通过合作社或服务机构聚合开发'
          ],
          action: '推荐动作：先做项目测算，再进入聚合项目方案。'
        },
        {
          key: 'enterprise',
          code: 'A2',
          title: '农业企业',
          tag: '适合独立开发',
          points: [
            '适合种植基地、养殖场、农业废弃物处理场景',
            '需要多项目管理、台账沉淀和档案输出',
            '更适合企业版路径和专题服务'
          ],
          action: '推荐动作：生成项目简报，进入企业版协作路径。'
        },
        {
          key: 'government',
          code: 'A3',
          title: '政府 / 园区',
          tag: '适合区域采购',
          points: [
            '适合县域试点、碳普惠、区域看板场景',
            '需要统一口径、专题页面和公众开放能力',
            '更适合政务版或区域采购叙事'
          ],
          action: '推荐动作：优先展示区域平台与公共服务能力。'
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
          description: '按面积、年限与演示系数生成减排量或增汇量参考区间，用于比赛演示与项目初筛。',
          output: '输出：碳量参考值 / 收益区间'
        },
        {
          key: 'mrv',
          index: '03',
          title: 'MRV 辅助',
          description: '围绕记录、追溯、简报和项目档案做辅助表达，支撑后续核证与项目开发叙事。',
          output: '输出：过程说明 / 简报要点'
        },
        {
          key: 'market',
          index: '04',
          title: '市场路径辅助',
          description: '展示从项目识别到核证登记再到市场转化的完整路径，避免把平台误写成交易所。',
          output: '输出：参与路径 / 后续建议'
        }
      ],
      projectCatalog: PROJECT_CATALOG,
      membershipPlans: MEMBERSHIP_PLANS,
      featureMatrix: [
        {
          name: '基础收益测算',
          tiers: { FREE: '支持', PRO: '支持', ENTERPRISE: '支持', GOV: '支持' }
        },
        {
          name: '专业版 PDF 报告',
          tiers: { FREE: '受限', PRO: '支持', ENTERPRISE: '支持', GOV: '支持' }
        },
        {
          name: '批量项目台账',
          tiers: { FREE: '不含', PRO: '不含', ENTERPRISE: '支持', GOV: '支持' }
        },
        {
          name: '多账号协作',
          tiers: { FREE: '不含', PRO: '不含', ENTERPRISE: '支持', GOV: '支持' }
        },
        {
          name: '区域看板与公众开放',
          tiers: { FREE: '不含', PRO: '不含', ENTERPRISE: '不含', GOV: '支持' }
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
          description: '用平台演示规则先完成收益区间测算，为比赛展示或项目立项提供依据。',
          support: '平台支持：三档收益区间与简报素材'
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
          note: '用于企业/机构低碳服务分层收费参考。',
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
      currentTier: 'FREE',
      userQuota: {
        limit: 5,
        used: 0,
        llmTokensLeft: 120000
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
    selectedProject() {
      return this.projectCatalog.find(item => item.key === this.form.measureType) || this.calcProjectOptions[0]
    },
    activePlan() {
      return this.membershipPlans.find(item => item.tier === this.normalizeTier(this.currentTier)) || this.membershipPlans[0]
    },
    quotaRemaining() {
      return Math.max(0, (this.userQuota.limit || 0) - (this.userQuota.used || 0))
    },
    llmTokensHint() {
      const n = Number(this.userQuota.llmTokensLeft || 0)
      if (n >= 10000) return `${Math.round(n / 10000)} 万`
      return `${n}`
    }
  },
  mounted() {
    this.fetchUserMe()
  },
  methods: {
    normalizeTier(tier) {
      const value = (tier || 'FREE').toUpperCase()
      if (value === 'ENT') return 'ENTERPRISE'
      return value
    },
    isPlanActive(tier) {
      return this.normalizeTier(this.currentTier) === tier
    },
    async fetchUserMe() {
      const token = sessionStorage.getItem('access_token')
      if (!token) return
      try {
        const { data: resp } = await axios.get(`${API_BASE}${API_PATHS.USER_ME}`, {
          headers: { Authorization: `Bearer ${token}` }
        })
        if (resp.code !== 0 || !resp.data) return
        const d = resp.data
        const q = d.quota || {}
        this.currentTier = this.normalizeTier(d.tier)
        this.userQuota = {
          limit: Number(q.dailyReportLimit) || 5,
          used: Number(q.dailyReportUsed) || 0,
          llmTokensLeft: Number(q.llmTokensLeft) || 120000
        }
      } catch (_) {
        // 忽略，保持免费版占位
      }
    },
    scrollToSection(refName) {
      const node = this.$refs[refName]
      if (!node || typeof node.scrollIntoView !== 'function') return
      node.scrollIntoView({ behavior: 'smooth', block: 'start' })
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
        this.$message.warning('接口返回失败，已使用前端演示规则生成估算结果')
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
        ruleType: (data && data.ruleType) || '平台演示估算',
        totalCO2e,
        tradeable,
        revenue,
        assumptions: (data && data.assumptions) || [
          '当前结果用于项目初筛与比赛展示，不等同于核证签发口径。',
          '默认按 90% 可交易比例进行模拟，适合表达“项目转化后收益参考”。',
          '建议在企业版或政务版叙事中结合项目档案、专家核证与台账管理一起展示。'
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

.panel-label {
  font-size: 12px;
  color: rgba(244, 245, 239, 0.65);
  letter-spacing: 0.08em;
}

.panel-title {
  margin-top: 6px;
  font-size: 24px;
  font-family: "Source Han Serif SC", "Noto Serif SC", "STSong", serif;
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

.plan-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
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

.plan-cta {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  font-weight: 700;
}

.feature-matrix {
  margin-top: 12px;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--line);
  background: rgba(255, 252, 247, 0.92);
}

.matrix-header,
.matrix-row {
  display: grid;
  grid-template-columns: 1.6fr repeat(4, minmax(0, 1fr));
}

.matrix-header span,
.matrix-row span {
  padding: 11px 12px;
  border-bottom: 1px solid rgba(23, 50, 41, 0.08);
  font-size: 12px;
}

.matrix-header {
  background: rgba(46, 107, 69, 0.08);
  font-weight: 800;
}

.matrix-row span:not(:first-child),
.matrix-header span:not(:first-child) {
  text-align: center;
}

.flow-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.flow-card {
  min-height: 210px;
}

.flow-card p {
  margin: 10px 0 12px;
  font-size: 13px;
  line-height: 1.7;
}

.flow-support {
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  font-weight: 700;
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

.source-list {
  display: grid;
  gap: 12px;
}

.source-item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  padding: 10px 0;
  border-top: 1px dashed rgba(23, 50, 41, 0.1);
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

  .market-grid,
  .scenario-list,
  .result-hero {
    grid-template-columns: repeat(2, minmax(0, 1fr));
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

  .source-item {
    grid-template-columns: 1fr;
  }
}
</style>
