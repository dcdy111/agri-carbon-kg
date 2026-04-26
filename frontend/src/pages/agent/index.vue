<template>
  <div class="agent-container">
    <!-- 左侧对话列表 -->
    <div class="agent-sidebar">
      <div class="sidebar-header">
        <div class="logo-area">
          <button class="home-btn" @click="goBack" title="返回主页">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
              <path d="M9 22V12h6v10"/>
            </svg>
          </button>
          <img class="agent-logo" src="@/assets/image/brand-logo.png" alt="智禾碳枢 Logo" />
          <div class="logo-copy">
            <span class="logo-text">智禾碳枢</span>
            <span class="logo-subtext">Carbon Intelligence</span>
          </div>
        </div>
        <button class="new-chat-btn" @click="createNewChat">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-linecap="round"/>
          </svg>
          <span>新建对话</span>
        </button>
      </div>

      <div class="conversation-list">
        <div 
          v-for="chat in conversations" 
          :key="chat.id"
          :class="['conversation-item', { active: currentChatId === chat.id }]"
          @click="switchChat(chat.id)"
        >
          <div class="conv-info">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
            </svg>
            <span class="conv-title" v-if="!chat.editing" @dblclick="startEditChat(chat)">
              {{ chat.title }}
            </span>
            <input 
              v-else
              v-model="chat.title"
              class="conv-title-input"
              @blur="saveEditChat(chat)"
              @keyup.enter="saveEditChat(chat)"
              autofocus
            />
          </div>
          <div class="conv-actions" v-if="!chat.editing">
            <button class="conv-action-btn" @click.stop="startEditChat(chat)" title="重命名">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                <path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
              </svg>
            </button>
            <button class="conv-action-btn delete" @click.stop="deleteChat(chat.id)" title="删除">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
              </svg>
            </button>
          </div>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="user-info">
          <div class="user-avatar">{{ meInitial }}</div>
          <div class="user-detail">
            <div class="user-name">{{ meName || '访客' }}</div>
            <div class="user-plan">{{ meTier }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 中间对话区 -->
    <div class="agent-chat">
      <div class="chat-header">
        <h2>农业碳汇智能问答</h2>
        <p>提供农业碳汇计算、碳排放分析与知识问答服务</p>
      </div>

      <div class="chat-messages" ref="messagesContainer">
        <div v-if="currentMessages.length === 0" class="empty-chat">
          <div class="empty-icon">💬</div>
          <div class="empty-title">智能问答服务</div>
          <div class="empty-desc">输入问题后生成问答结果</div>
        </div>
        <div v-for="(msg, idx) in currentMessages" :key="idx" class="message" :class="msg.role">
          <div class="message-avatar">{{ msg.role === 'user' ? meInitial : 'AI' }}</div>
          <div class="message-content">
            <div
              class="message-text rich-text"
              :class="{ streaming: !!msg.isStreaming }"
              v-html="renderRichText(msg.content)"
            ></div>
            <div v-if="msg.role === 'assistant' && msg.meta && msg.meta.answerBlocks && msg.meta.answerBlocks.length" class="message-blocks">
              <div
                v-for="(block, blockIdx) in msg.meta.answerBlocks"
                :key="`${idx}-${blockIdx}`"
                class="answer-block"
                :class="`answer-block-${block.type || 'default'}`"
              >
                <div class="answer-block-title">{{ block.title || '结果' }}</div>
                <div class="answer-block-content rich-text" v-html="renderRichText(block.content)"></div>
              </div>
            </div>
          </div>
        </div>
        <div v-if="loading" class="message assistant">
          <div class="message-avatar">AI</div>
          <div class="message-content">
            <div class="thinking-indicator">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="thinking-text">结果生成中...</span>
            </div>
          </div>
        </div>
      </div>

      <div class="chat-input-area">
        <div class="quick-questions" v-if="displayQuickQuestions.length">
          <div class="quick-questions-label">问题建议</div>
          <button 
            v-for="q in displayQuickQuestions" 
            :key="q.text"
            class="quick-btn"
            @click="sendQuickQuestion(q.text)"
          >
            <span class="quick-btn-tag">{{ q.tag }}</span>
            <span class="quick-btn-text">{{ q.text }}</span>
          </button>
        </div>

        <div class="input-wrapper">
          <div class="input-container">
              <textarea
                v-model="userInput"
                @keydown.enter.prevent="sendMessage"
                placeholder="请输入问题"
                rows="2"
                ref="inputTextarea"
                :disabled="loading || isStreaming"
              ></textarea>
              <div class="input-actions">
                <button class="send-btn" @click="sendMessage" :disabled="loading || isStreaming || !userInput.trim()">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 右侧面板 -->
    <div class="agent-sidepanel">
      <!-- 实时知识图谱 -->
      <div class="panel-section graph-section">
        <div class="section-header">
          <div class="section-title">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2d5a3b" stroke-width="1.5">
              <circle cx="12" cy="12" r="3" stroke="currentColor"/>
              <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M19.07 4.93l-2.12 2.12M7.05 16.95l-2.12 2.12" stroke="currentColor"/>
            </svg>
            <span>实时知识图谱</span>
          </div>
          <button
            v-if="currentGraphData && currentGraphData.knowledge_graph"
            class="graph-preview-btn"
            @click="openGraphPreview"
          >
            预览
          </button>
        </div>
        <div class="graph-container" v-if="currentGraphData" @dblclick="openGraphPreview">
          <div class="graph-summary-card">
            <div class="graph-summary-top">
              <div class="graph-focus-block">
                <div class="graph-summary-label">焦点实体</div>
                <div class="graph-focus-name">{{ getGraphFocusEntity() }}</div>
              </div>
              <div class="graph-stats">
                <div class="graph-stat-item">
                  <span class="graph-stat-value">{{ getGraphPreviewNodes().length }}</span>
                  <span class="graph-stat-label">节点</span>
                </div>
                <div class="graph-stat-item">
                  <span class="graph-stat-value">{{ getGraphPreviewEdges().length }}</span>
                  <span class="graph-stat-label">关系</span>
                </div>
              </div>
            </div>

            <div class="graph-summary-text">
              {{ currentGraphData.summary || '当前显示问题焦点实体对应的局部知识图谱。' }}
            </div>

            <div v-if="getGraphPreviewNodes().length" class="graph-node-tags">
              <span
                v-for="node in getGraphPreviewNodes()"
                :key="node.id || node.label"
                class="graph-node-tag"
              >
                <span class="graph-node-dot" :style="{ backgroundColor: getNodeColor(node) }"></span>
                {{ formatNodeLabel(node.label || node.name, false) }}
              </span>
            </div>

            <div v-if="getGraphPreviewEdges().length" class="graph-relation-list">
              <div
                v-for="edge in getGraphPreviewEdges()"
                :key="edge.id || `${edge.source}-${edge.relation}-${edge.target}`"
                class="graph-relation-item"
              >
                <span class="graph-relation-entity">{{ edge.source_label || edge.source }}</span>
                <span class="graph-relation-arrow">→</span>
                <span class="graph-relation-name">{{ edge.relation || '关联' }}</span>
                <span class="graph-relation-arrow">→</span>
                <span class="graph-relation-entity">{{ edge.target_label || edge.target }}</span>
              </div>
            </div>

            <div class="graph-compact-hint">
              <div class="graph-compact-title">知识图谱预览</div>
              <div class="graph-compact-text">
                可切换查看完整图谱。
              </div>
              <button class="graph-compact-btn" @click.stop="openGraphPreview">查看完整图谱</button>
            </div>
          </div>
        </div>
        <div v-else class="empty-graph">
          <span>问答结果返回后显示知识图谱</span>
        </div>
      </div>

      <!-- 证据链 -->
      <div class="panel-section evidence-section">
        <div class="section-header">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2d5a3b" stroke-width="1.5">
            <path d="M9 12l2 2 4-4" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M12 3l7 4v5c0 5-3.5 8-7 9-3.5-1-7-4-7-9V7l7-4z" stroke="currentColor"/>
          </svg>
          <span>证据链</span>
        </div>
        <div class="evidence-container" v-if="currentEvidence.length">
          <div v-if="groupedEvidence.strong.length" class="evidence-group">
            <div class="evidence-group-title">强证据</div>
            <div
              class="evidence-card"
              :class="[`evidence-card-${item.level || 'medium'}`, `evidence-card-type-${item.type || 'default'}`]"
              v-for="(item, idx) in groupedEvidence.strong"
              :key="`strong-${idx}`"
            >
              <div class="evidence-top">
                <div class="evidence-top-main">
                  <span class="evidence-title">{{ item.title }}</span>
                  <div class="evidence-meta-row">
                    <span class="evidence-level" :class="`evidence-level-${item.level || 'medium'}`">
                      {{ formatEvidenceLevel(item.level) }}
                    </span>
                    <span class="evidence-type" v-if="item.type">
                      {{ formatEvidenceType(item.type) }}
                    </span>
                    <span class="evidence-tag" v-if="item.tag">{{ item.tag }}</span>
                  </div>
                </div>
              </div>
              <div class="evidence-text">{{ item.text }}</div>
              <div class="evidence-condition" v-if="item.condition">适用条件：{{ item.condition }}</div>
              <div class="evidence-source-row">
                <div class="evidence-source" v-if="item.source">来源：{{ item.source }}</div>
                <a
                  v-if="canOpenEvidenceLink(item)"
                  class="evidence-link"
                  :href="item.link"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  查看来源
                </a>
              </div>
            </div>
          </div>

          <div v-if="groupedEvidence.medium.length" class="evidence-group evidence-group-collapsible">
            <button class="evidence-group-toggle" @click="showSupportingEvidence = !showSupportingEvidence">
              <span class="evidence-group-title">结构依据</span>
              <span class="evidence-group-toggle-text">{{ showSupportingEvidence ? '收起' : `展开 ${groupedEvidence.medium.length} 条` }}</span>
            </button>
            <div v-if="showSupportingEvidence" class="evidence-group-body">
              <div
                class="evidence-card"
                :class="[`evidence-card-${item.level || 'medium'}`, `evidence-card-type-${item.type || 'default'}`]"
                v-for="(item, idx) in groupedEvidence.medium"
                :key="`medium-${idx}`"
              >
                <div class="evidence-top">
                  <div class="evidence-top-main">
                    <span class="evidence-title">{{ item.title }}</span>
                    <div class="evidence-meta-row">
                      <span class="evidence-level" :class="`evidence-level-${item.level || 'medium'}`">
                        {{ formatEvidenceLevel(item.level) }}
                      </span>
                      <span class="evidence-type" v-if="item.type">
                        {{ formatEvidenceType(item.type) }}
                      </span>
                      <span class="evidence-tag" v-if="item.tag">{{ item.tag }}</span>
                    </div>
                  </div>
                </div>
                <div class="evidence-text">{{ item.text }}</div>
                <div class="evidence-condition" v-if="item.condition">适用条件：{{ item.condition }}</div>
                <div class="evidence-source-row">
                  <div class="evidence-source" v-if="item.source">来源：{{ item.source }}</div>
                  <a
                    v-if="canOpenEvidenceLink(item)"
                    class="evidence-link"
                    :href="item.link"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    查看来源
                  </a>
                </div>
              </div>
            </div>
          </div>

          <div v-if="groupedEvidence.weak.length" class="evidence-group">
            <div class="evidence-group-title">当前说明</div>
            <div
              class="evidence-card"
              :class="[`evidence-card-${item.level || 'medium'}`, `evidence-card-type-${item.type || 'default'}`]"
              v-for="(item, idx) in groupedEvidence.weak"
              :key="`weak-${idx}`"
            >
              <div class="evidence-top">
                <div class="evidence-top-main">
                  <span class="evidence-title">{{ item.title }}</span>
                  <div class="evidence-meta-row">
                    <span class="evidence-level" :class="`evidence-level-${item.level || 'medium'}`">
                      {{ formatEvidenceLevel(item.level) }}
                    </span>
                    <span class="evidence-type" v-if="item.type">
                      {{ formatEvidenceType(item.type) }}
                    </span>
                    <span class="evidence-tag" v-if="item.tag">{{ item.tag }}</span>
                  </div>
                </div>
              </div>
              <div class="evidence-text">{{ item.text }}</div>
              <div class="evidence-source-row">
                <div class="evidence-source" v-if="item.source">来源：{{ item.source }}</div>
                <a
                  v-if="canOpenEvidenceLink(item)"
                  class="evidence-link"
                  :href="item.link"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  查看来源
                </a>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="empty-evidence">
          <span v-if="currentMessages.length">当前结果未返回可展示证据</span>
          <span v-else>问答结果返回后显示证据链</span>
        </div>
      </div>

      <!-- 计算结果 -->
      <div class="panel-section calculation-section">
        <div class="section-header">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2d5a3b" stroke-width="1.5">
            <path d="M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" stroke="currentColor"/>
            <path d="M8 7h8M8 11h3M8 15h3M14 11h2M14 15h2" stroke="currentColor" stroke-linecap="round"/>
          </svg>
          <span>计算结果</span>
        </div>
        <div class="calculation-container" v-if="currentCalculation && currentCalculation.result">
          <div class="calculation-kind" v-if="currentCalculation.kind">
            {{ currentCalculation.kind === 'computed_result' ? '算子计算结果' : '知识库因子结果' }}
          </div>
          <div class="calculation-value">
            {{ formatPanelValue(currentCalculation.result.value) }}
            <span class="calculation-unit">{{ currentCalculation.result.unit }}</span>
          </div>
          <div class="calculation-operator" v-if="currentCalculation.operator">
            算子：{{ currentCalculation.operator }}
          </div>
          <div class="calculation-formula" v-if="currentCalculation.result.formula">
            公式：{{ currentCalculation.result.formula }}
          </div>
          <div class="calculation-description" v-if="currentCalculation.result.description">
            {{ currentCalculation.result.description }}
          </div>
        </div>
        <div v-else-if="currentCalculation && currentCalculation.error" class="calculation-container">
          <div class="calculation-error">{{ currentCalculation.error }}</div>
        </div>
        <div v-else class="empty-calculation">
          <span>当前结果未包含计算信息</span>
        </div>
      </div>

      <!-- 推理逻辑 -->
      <div class="panel-section reasoning-section">
        <div class="section-header">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2d5a3b" stroke-width="1.5">
            <path d="M2 12h4l2-5 3 10 2-7 3 4 2-3 2 5" stroke="currentColor" fill="none"/>
          </svg>
          <span>推理逻辑 & 计算过程</span>
        </div>
        <div class="reasoning-container" v-if="currentReasoningChain && currentReasoningChain.length">
          <div class="reasoning-step" v-for="(step, idx) in currentReasoningChain" :key="idx">
            <div class="step-marker" :class="step.status || 'done'">{{ idx + 1 }}</div>
            <div class="step-main">
              <div class="step-head">
                <span class="step-type">{{ formatStepType(step.type) }}</span>
                <span class="step-status" :class="step.status || 'done'">{{ formatStepStatus(step.status) }}</span>
              </div>
              <div class="step-title">{{ step.title || `步骤 ${idx + 1}` }}</div>
              <div class="step-content">{{ step.content }}</div>
            </div>
          </div>
        </div>
        <div v-else class="empty-reasoning">
          <span>问答结果返回后显示推理过程</span>
        </div>
      </div>
    </div>

    <div v-if="graphPreviewVisible" class="graph-preview-mask" @click.self="closeGraphPreview">
      <div class="graph-preview-dialog">
        <div class="graph-preview-header">
          <div class="graph-preview-title">知识图谱预览</div>
          <button class="graph-preview-close" @click="closeGraphPreview">关闭</button>
        </div>
        <div class="graph-preview-body">
          <div ref="graphPreviewChart" class="graph-preview-chart"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import { authHeaders } from '@/utils/authHeaders.js'
import { clearAuthSession, hasActiveSession, isAuthError } from '@/utils/sessionAuth'
import {
  deleteAgentSession,
  fetchAgentHistory,
  fetchAgentSessions,
  saveAgentSession,
  sendToAgent
} from '@/utils/agentApi'

function createChatSessionId() {
  return `chat_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
}

export default {
  name: 'AgentPage',
  data() {
    return {
      conversations: [],
      currentChatId: null,
      userInput: '',
      loading: false,
      isStreaming: false,
      currentGraphData: null,
      currentReasoningChain: null,
      currentEvidence: [],
      currentCalculation: null,
      showSupportingEvidence: false,
      graphChart: null,
      graphPreviewChart: null,
      graphPreviewVisible: false,
      streamTimer: null,
      quickQuestions: {
        initial: [
          { tag: '计算', text: '重庆 100 亩水稻产量 5000kg，碳汇量是多少？' },
          { tag: '因子', text: '西南地区单季稻甲烷排放因子是多少？' },
          { tag: '措施', text: '秸秆还田为什么能提升农业碳汇？' },
          { tag: '解释', text: '氮肥施用为什么会带来 N2O 排放？' },
          { tag: '对比', text: '水稻和玉米的碳汇能力有什么差异？' },
          { tag: '应用', text: '做农田碳汇核算时至少需要哪些基础参数？' }
        ],
        calculation: [
          { tag: '追问', text: '把计算过程一步一步展开给我看' },
          { tag: '参数', text: '如果产量变成 6500kg，结果会变成多少？' },
          { tag: '地区', text: '同样条件下，换成四川地区结果会有差异吗？' },
          { tag: '依据', text: '这次计算使用的是哪一个因子和公式？' },
          { tag: '扩展', text: '如果再考虑氮肥施用带来的排放，净碳效应怎么分析？' },
          { tag: '对比', text: '同面积下，水稻和小麦的碳汇量哪个更高？' }
        ],
        knowledge: [
          { tag: '因子', text: '这个结论对应的因子数值和单位分别是什么？' },
          { tag: '证据', text: '这个说法的来源依据是什么？' },
          { tag: '条件', text: '这个因子适用于哪些地区或种植条件？' },
          { tag: '对比', text: '不同作物在碳汇或排放上有什么关键差异？' },
          { tag: '图谱', text: '围绕这个实体再展示一层相关关系给我看' },
          { tag: '应用', text: '如果把这个知识用于实际核算，需要补哪些参数？' }
        ]
      },
      meUserKey: '',
      meName: '',
      meTier: '',
      meInitial: '访'
    }
  },
  computed: {
    currentMessages() {
      const chat = this.conversations.find(c => c.id === this.currentChatId)
      return chat ? chat.messages : []
    },
    displayQuickQuestions() {
      if (this.currentCalculation && (this.currentCalculation.result || this.currentCalculation.error)) {
        return this.quickQuestions.calculation
      }
      if (this.currentEvidence.length || this.currentGraphData || (this.currentReasoningChain && this.currentReasoningChain.length)) {
        return this.quickQuestions.knowledge
      }
      return this.quickQuestions.initial
    },
    groupedEvidence() {
      const groups = { strong: [], medium: [], weak: [] }
      ;(this.currentEvidence || []).forEach(item => {
        const level = item && item.level ? item.level : 'medium'
        if (level === 'strong') groups.strong.push(item)
        else if (level === 'weak') groups.weak.push(item)
        else groups.medium.push(item)
      })
      const byPriority = (a, b) => {
        const pa = Number.isFinite(Number(a && a.priority)) ? Number(a.priority) : 999
        const pb = Number.isFinite(Number(b && b.priority)) ? Number(b.priority) : 999
        if (pa !== pb) return pa - pb
        const ta = a && a.title ? String(a.title) : ''
        const tb = b && b.title ? String(b.title) : ''
        return ta.localeCompare(tb, 'zh-CN')
      }
      groups.strong.sort(byPriority)
      groups.medium.sort(byPriority)
      groups.weak.sort(byPriority)
      return groups
    }
  },
  async mounted() {
    await this.fetchMe()
    await this.loadConversations()
    if (this.conversations.length === 0) {
      await this.createNewChat()
    }
    window.addEventListener('resize', this.handleWindowResize)
    this.scheduleGraphRender()
  },
  beforeUnmount() {
    this.clearStreamTimer()
    window.removeEventListener('resize', this.handleWindowResize)
    if (this.graphChart) this.graphChart.dispose()
    if (this.graphPreviewChart) this.graphPreviewChart.dispose()
  },
  methods: {
    scheduleGraphRender() {
      if (!this.currentGraphData) return
      this.$nextTick(() => {
        this.renderGraph()
        window.setTimeout(() => this.handleWindowResize(), 80)
        window.setTimeout(() => this.renderGraph(), 220)
      })
    },
    buildUserKey(meData = {}) {
      if (meData.id != null && String(meData.id).trim()) return `uid:${String(meData.id).trim()}`
      if (meData.account && String(meData.account).trim()) return `account:${String(meData.account).trim()}`
      if (meData.realname && String(meData.realname).trim()) return `name:${String(meData.realname).trim()}`
      return ''
    },
    dedupeConversations(records = []) {
      const seen = new Set()
      return (records || []).filter(item => {
        const id = String(item && item.id ? item.id : '')
        if (!id || seen.has(id)) return false
        seen.add(id)
        return true
      })
    },
    normalizeSessionRecord(record = {}) {
      return {
        id: record.session_id || createChatSessionId(),
        title: record.title || '新对话',
        messages: [],
        createdAt: record.created_at || new Date().toISOString(),
        updatedAt: record.updated_at || record.created_at || new Date().toISOString(),
        lastMessage: record.last_message || '',
        panelState: null,
        editing: false,
        hydrated: false
      }
    },
    async hydrateChatFromHistory(chat) {
      if (!chat || !chat.id) return
      const messages = await fetchAgentHistory(chat.id)
      chat.messages = messages
      chat.hydrated = true
      const assistant = [...messages].reverse().find(item => item.role === 'assistant' && item.meta)
      chat.panelState = assistant && assistant.meta ? {
        graph: assistant.meta.graph || null,
        reasoningChain: assistant.meta.reasoningChain || [],
        evidence: assistant.meta.evidence || [],
        calculation: assistant.meta.calculation || null
      } : null
    },
    clearStreamTimer() {
      if (this.streamTimer) {
        clearInterval(this.streamTimer)
        this.streamTimer = null
      }
      this.isStreaming = false
    },
    resetCurrentPanelState() {
      this.currentGraphData = null
      this.currentReasoningChain = []
      this.currentEvidence = []
      this.currentCalculation = null
      this.showSupportingEvidence = false
      if (this.graphChart) {
        this.graphChart.dispose()
        this.graphChart = null
      }
      if (this.graphPreviewChart) {
        this.graphPreviewChart.dispose()
        this.graphPreviewChart = null
      }
      this.graphPreviewVisible = false
    },
    streamAssistantReply(message, finalPayload, currentChat) {
      this.clearStreamTimer()
      const fullText = finalPayload.response || ''
      const chars = Array.from(fullText)
      const total = chars.length
      const step = total > 360 ? 6 : total > 180 ? 4 : total > 90 ? 2 : 1
      const interval = total > 240 ? 12 : 18
      let cursor = 0

      this.isStreaming = true
      message.isStreaming = true
      message.content = ''

      const finalize = () => {
        message.content = fullText
        message.isStreaming = false
        message.meta = {
          graph: finalPayload.graph || null,
          reasoningChain: finalPayload.reasoningChain || [],
          evidence: finalPayload.evidence || [],
          calculation: finalPayload.calculation || null,
          answerBlocks: finalPayload.answerBlocks || [],
          memory: finalPayload.memory || null,
          ontologyPayload: finalPayload.ontologyPayload || null,
          timings: finalPayload.timings || null
        }

        currentChat.panelState = {
          graph: finalPayload.graph || null,
          reasoningChain: finalPayload.reasoningChain || [],
          evidence: finalPayload.evidence || [],
          calculation: finalPayload.calculation || null
        }

        if (currentChat.id === this.currentChatId) {
          this.currentGraphData = finalPayload.graph || null
          this.currentReasoningChain = finalPayload.reasoningChain || []
          this.currentEvidence = finalPayload.evidence || []
          this.currentCalculation = finalPayload.calculation || null
          this.showSupportingEvidence = false
          if (this.currentGraphData) {
            this.scheduleGraphRender()
          }
        }

        this.clearStreamTimer()
        this.saveConversations()
        this.$nextTick(() => this.scrollToBottom())
      }

      if (!total) {
        finalize()
        return
      }

      this.streamTimer = setInterval(() => {
        cursor = Math.min(total, cursor + step)
        message.content = chars.slice(0, cursor).join('')
        this.$nextTick(() => this.scrollToBottom())
        if (cursor >= total) {
          finalize()
        }
      }, interval)
    },
    async fetchMe() {
      try {
        if (!hasActiveSession()) return
        const { data: resp } = await axios.get(`${API_BASE}${API_PATHS.USER_ME}`, { headers: authHeaders() })
        if (resp.code !== 0 || !resp.data) return
        const d = resp.data
        this.meUserKey = this.buildUserKey(d)
        if (d.realname && String(d.realname).trim()) {
          this.meName = String(d.realname).trim()
          this.meInitial = this.meName.charAt(0)
        } else if (d.account) {
          this.meName = d.account
          this.meInitial = String(d.account).charAt(0) || '访'
        }
        const role = String(d.role || '').toUpperCase()
        this.meTier = role === 'ADMIN' ? '管理员' : '普通用户'
      } catch (error) {
        if (isAuthError(error)) {
          clearAuthSession()
        }
      }
      },
    goBack() {
      this.$router.push('/userhome/welcome')
    },
    async loadConversations() {
      if (!this.meUserKey) {
        this.conversations = []
        this.currentChatId = null
        this.applyLatestPanelData(null)
        return
      }

      try {
        const sessions = await fetchAgentSessions(this.meUserKey)
        this.conversations = this.dedupeConversations(sessions.map(item => this.normalizeSessionRecord(item)))
        this.currentChatId = this.conversations[0]?.id || null
        if (this.conversations[0]) {
          await this.hydrateChatFromHistory(this.conversations[0])
        }
        this.applyLatestPanelData(this.conversations[0] || null)
      } catch (error) {
        console.error('加载后端会话失败:', error)
        this.conversations = []
        this.currentChatId = null
        this.applyLatestPanelData(null)
      }
    },
    saveConversations() {
      this.conversations = this.dedupeConversations(this.conversations)
    },
    async createNewChat() {
      this.clearStreamTimer()
      const existingEmptyChat = this.conversations.find(chat =>
        (!chat.messages || chat.messages.length === 0) && (chat.title || '').trim() === '新对话'
      )
      if (existingEmptyChat) {
        this.currentChatId = existingEmptyChat.id
        this.applyLatestPanelData(existingEmptyChat)
        this.saveConversations()
        return
      }
      const newChat = {
        id: createChatSessionId(),
        title: '新对话',
        messages: [],
        createdAt: new Date().toISOString(),
        panelState: null
      }
      this.conversations.unshift(newChat)
      this.conversations = this.dedupeConversations(this.conversations)
      this.currentChatId = newChat.id
      this.resetCurrentPanelState()
      if (this.meUserKey) {
        try {
          await saveAgentSession({ sessionId: newChat.id, userKey: this.meUserKey, title: newChat.title })
        } catch (error) {
          console.error('创建后端会话失败:', error)
        }
      }
      this.saveConversations()
    },
    async switchChat(chatId) {
      this.clearStreamTimer()
      this.currentChatId = chatId
      const chat = this.conversations.find(c => c.id === chatId)
      if (chat && this.meUserKey && !chat.hydrated) {
        try {
          await this.hydrateChatFromHistory(chat)
        } catch (error) {
          console.error('加载会话历史失败:', error)
        }
      }
      this.applyLatestPanelData(chat)
      this.saveConversations()
    },
    startEditChat(chat) {
      chat.editing = true
      this.saveConversations()
    },
    async saveEditChat(chat) {
      chat.editing = false
      if (!chat.title.trim()) chat.title = '新对话'
      if (this.meUserKey) {
        try {
          await saveAgentSession({ sessionId: chat.id, userKey: this.meUserKey, title: chat.title })
        } catch (error) {
          console.error('保存后端会话失败:', error)
        }
      }
      this.saveConversations()
    },
    async deleteChat(chatId) {
      if (this.conversations.length === 1) {
        await this.createNewChat()
      }
      const index = this.conversations.findIndex(c => c.id === chatId)
      if (index !== -1) {
        if (this.meUserKey) {
          try {
            await deleteAgentSession({ sessionId: chatId, userKey: this.meUserKey })
          } catch (error) {
            console.error('删除后端会话失败:', error)
          }
        }
        this.conversations.splice(index, 1)
        if (this.currentChatId === chatId) {
          this.currentChatId = this.conversations[0]?.id || null
        }
        const currentChat = this.conversations.find(c => c.id === this.currentChatId)
        if (currentChat && this.meUserKey && !currentChat.hydrated) {
          try {
            await this.hydrateChatFromHistory(currentChat)
          } catch (error) {
            console.error('删除后刷新会话历史失败:', error)
          }
        }
        this.applyLatestPanelData(currentChat || null)
        this.saveConversations()
      }
    },
    sendQuickQuestion(question) {
      this.userInput = question
      this.sendMessage()
    },
    async sendMessage() {
      if (!this.userInput.trim() || this.isStreaming) return

      const currentChat = this.conversations.find(c => c.id === this.currentChatId)
      if (!currentChat) return

      const userMessage = {
        role: 'user',
        content: this.userInput,
        timestamp: new Date().toISOString()
      }
      currentChat.messages.push(userMessage)

      if (currentChat.messages.length === 1 && currentChat.title === '新对话') {
        const title = this.userInput.slice(0, 20) + (this.userInput.length > 20 ? '...' : '')
        currentChat.title = title
      }

      const question = this.userInput
      this.userInput = ''
      this.loading = true
      this.resetCurrentPanelState()
      currentChat.panelState = null
      this.saveConversations()
      this.$nextTick(() => this.scrollToBottom())

      try {
        if (this.meUserKey) {
          await saveAgentSession({ sessionId: currentChat.id, userKey: this.meUserKey, title: currentChat.title })
        }

        const response = await sendToAgent(question, {
          sessionId: currentChat.id,
          userKey: this.meUserKey,
          sessionTitle: currentChat.title
        })

        const assistantMsg = {
          role: 'assistant',
          content: '',
          meta: null,
          isStreaming: true,
          timestamp: new Date().toISOString()
        }
        currentChat.messages.push(assistantMsg)
        this.saveConversations()
        this.$nextTick(() => this.scrollToBottom())
        this.streamAssistantReply(assistantMsg, response, currentChat)
      } catch (error) {
        console.error('Agent 请求失败:', error)
        currentChat.messages.push({
          role: 'assistant',
          content: '请求处理异常，请稍后重试。'
        })
        this.saveConversations()
      } finally {
        this.loading = false
        this.$nextTick(() => this.scrollToBottom())
      }
    },
    handleWindowResize() {
      if (this.graphChart) this.graphChart.resize()
      if (this.graphPreviewChart) this.graphPreviewChart.resize()
    },
    getGraphFocusEntity() {
      return this.currentGraphData?.focus_entity || '当前问题焦点'
    },
    getGraphPreviewNodes(limit = 6) {
      const graph = (this.currentGraphData && this.currentGraphData.knowledge_graph) || {}
      const nodes = Array.isArray(graph.nodes) ? graph.nodes : []
      return nodes.slice(0, limit)
    },
    getGraphPreviewEdges(limit = 4) {
      const graph = (this.currentGraphData && this.currentGraphData.knowledge_graph) || {}
      const edges = graph.edges || graph.links || []
      return Array.isArray(edges) ? edges.slice(0, limit) : []
    },
    getGraphRenderData(isPreview = false) {
      const graph = (this.currentGraphData && this.currentGraphData.knowledge_graph) || {}
      const allNodes = graph.nodes || []
      const allLinks = graph.links || graph.edges || []
      if (isPreview || allNodes.length <= 7) {
        return { nodes: allNodes, links: allLinks }
      }

      const priorityMap = {
        '作物': 100,
        '计算结果': 95,
        '因子值': 90,
        '温室气体': 85,
        '地区': 80,
        '面积': 70,
        '产量': 68,
        '证据来源': 40,
        '证据卡': 35
      }
      const sortedNodes = [...allNodes]
        .sort((a, b) => {
          const aType = a.type || a.entity_type || ''
          const bType = b.type || b.entity_type || ''
          const aScore = (a.is_focus ? 1000 : 0) + (priorityMap[aType] || 10)
          const bScore = (b.is_focus ? 1000 : 0) + (priorityMap[bType] || 10)
          return bScore - aScore
        })
        .slice(0, 7)

      const keepIds = new Set(sortedNodes.map(node => node.id))
      const links = allLinks.filter(link => keepIds.has(link.source) && keepIds.has(link.target))
      return { nodes: sortedNodes, links }
    },
    formatNodeLabel(label, isPreview = false) {
      if (!label) return ''
      const text = String(label)
      const max = isPreview ? 14 : 8
      return text.length > max ? `${text.slice(0, max)}…` : text
    },
    buildGraphOption(isPreview = false) {
      if (!this.currentGraphData || !this.currentGraphData.knowledge_graph) return null

      const { nodes: sourceNodes, links: sourceLinks } = this.getGraphRenderData(isPreview)
      const nodes = sourceNodes.map(node => ({
        ...node,
        value: node.type || node.entity_type || '',
        symbolSize: isPreview
          ? (node.symbolSize || (node.is_focus ? 64 : 36))
          : Math.max(22, Math.min(node.symbolSize || (node.is_focus ? 52 : 28), node.is_focus ? 52 : 28)),
        x: undefined,
        y: undefined,
        itemStyle: {
          color: this.getNodeColor(node),
          borderColor: '#ffffff',
          borderWidth: node.is_focus ? 3 : 1.5,
          shadowBlur: node.is_focus ? 14 : 6,
          shadowColor: 'rgba(45, 90, 59, 0.22)'
        },
        label: {
          show: true,
          formatter: () => this.formatNodeLabel(node.label || node.name, isPreview),
          color: '#24422e',
          fontSize: isPreview ? (node.is_focus ? 16 : 12) : (node.is_focus ? 13 : 11),
          fontWeight: node.is_focus ? 700 : 500,
          width: isPreview ? (node.is_focus ? 116 : 90) : (node.is_focus ? 76 : 62),
          overflow: 'truncate',
          lineHeight: 16,
          backgroundColor: 'rgba(255,255,255,0.86)',
          padding: [3, 6],
          borderRadius: 8,
          position: isPreview ? 'right' : 'right',
          distance: node.is_focus ? 10 : 7
        }
      }))
      const links = sourceLinks.map(link => ({
        ...link,
        label: { show: false },
      }))

      return {
        animationDuration: 350,
        animationDurationUpdate: 350,
        tooltip: {
          backgroundColor: 'rgba(24, 42, 31, 0.92)',
          borderWidth: 0,
          textStyle: { color: '#f4fbf4', fontSize: 12 },
          formatter: (params) => {
            if (params.dataType === 'edge') {
              const source = params.data.source_label || params.data.source
              const target = params.data.target_label || params.data.target
              const relation = params.data.relation || '关联'
              return `${source} → ${target}<br/>关系：${relation}`
            }
            return `${params.data.label || params.data.name}<br/>类型：${params.data.type || '概念'}`
          }
        },
        series: [{
          type: 'graph',
          layout: isPreview ? 'force' : 'circular',
          data: nodes,
          links,
          roam: isPreview,
          draggable: isPreview,
          left: isPreview ? '7%' : '14%',
          right: isPreview ? '7%' : '14%',
          top: isPreview ? '8%' : '15%',
          bottom: isPreview ? '8%' : '15%',
          labelLayout: {
            hideOverlap: true,
            moveOverlap: 'shiftY'
          },
          label: {
            position: 'right',
            distance: 8
          },
          edgeSymbol: ['none', 'arrow'],
          edgeSymbolSize: isPreview ? 8 : 6,
          lineStyle: {
            color: '#a6bca8',
            curveness: isPreview ? 0.18 : 0.12,
            width: isPreview ? 1.5 : 1.1,
            opacity: isPreview ? 0.82 : 0.55
          },
          edgeLabel: {
            show: false
          },
          emphasis: {
            focus: 'adjacency',
            lineStyle: { width: 2.4, opacity: 0.95 },
            label: { show: true }
          },
          circular: {
            rotateLabel: false
          },
          force: {
            initLayout: 'circular',
            repulsion: isPreview ? 980 : 760,
            edgeLength: isPreview ? [96, 148] : [72, 104],
            gravity: isPreview ? 0.06 : 0.09,
            friction: 0.18
          },
          scaleLimit: isPreview ? { min: 0.45, max: 2.8 } : { min: 0.9, max: 1.2 }
        }]
      }
    },
    renderGraph() {
      if (!this.$refs.graphChart || !this.currentGraphData || !this.currentGraphData.knowledge_graph) return
      if (this.graphChart) this.graphChart.dispose()
      const option = this.buildGraphOption(false)
      if (!option) return
      this.graphChart = echarts.init(this.$refs.graphChart)
      this.graphChart.setOption(option)
      this.graphChart.resize()
    },
    renderGraphPreview() {
      if (!this.$refs.graphPreviewChart || !this.currentGraphData || !this.currentGraphData.knowledge_graph) return
      if (this.graphPreviewChart) this.graphPreviewChart.dispose()
      const option = this.buildGraphOption(true)
      if (!option) return
      this.graphPreviewChart = echarts.init(this.$refs.graphPreviewChart)
      this.graphPreviewChart.setOption(option)
      this.graphPreviewChart.resize()
    },
    openGraphPreview() {
      if (!this.currentGraphData || !this.currentGraphData.knowledge_graph) return
      this.graphPreviewVisible = true
      this.$nextTick(() => {
        this.renderGraphPreview()
        if (this.graphPreviewChart) this.graphPreviewChart.resize()
      })
    },
    closeGraphPreview() {
      this.graphPreviewVisible = false
      if (this.graphPreviewChart) {
        this.graphPreviewChart.dispose()
        this.graphPreviewChart = null
      }
      this.scheduleGraphRender()
    },
    applyLatestPanelData(chat) {
      const panelState = chat && chat.panelState
      if (panelState) {
        this.currentGraphData = panelState.graph || null
        this.currentReasoningChain = panelState.reasoningChain || []
        this.currentEvidence = panelState.evidence || []
        this.currentCalculation = panelState.calculation || null
      } else {
        const messages = chat && Array.isArray(chat.messages) ? chat.messages : []
        const assistant = [...messages].reverse().find(item => item.role === 'assistant' && item.meta)
        this.currentGraphData = assistant && assistant.meta ? assistant.meta.graph || null : null
        this.currentReasoningChain = assistant && assistant.meta ? assistant.meta.reasoningChain || [] : []
        this.currentEvidence = assistant && assistant.meta ? assistant.meta.evidence || [] : []
        this.currentCalculation = assistant && assistant.meta ? assistant.meta.calculation || null : null
      }
      this.showSupportingEvidence = false
      if (this.currentGraphData) {
        this.scheduleGraphRender()
      } else if (this.graphChart) {
        this.graphChart.dispose()
        this.graphChart = null
      }
    },
    formatPanelValue(value) {
      if (typeof value === 'number') return value.toFixed(2)
      return value
    },
    formatEvidenceLevel(level) {
      const map = {
        strong: '强证据',
        medium: '结构依据',
        weak: '弱证据'
      }
      return map[level] || '结构依据'
    },
    formatEvidenceType(type) {
      const map = {
        factor: '因子',
        evidence_card: '证据卡',
        relation: '关系',
        operator_rule: '规则',
        parameter_source: '参数',
        web_source: '联网',
        fallback: '说明'
      }
      return map[type] || type || '证据'
    },
    canOpenEvidenceLink(item) {
      return Boolean(item && typeof item.link === 'string' && /^https?:\/\//.test(item.link))
    },
    formatStepType(type) {
      const map = {
        intent: '意图识别',
        extract: '结构抽取',
        retrieve: '知识检索',
        compute: '算子计算',
        evidence: '证据支撑',
        answer: '回答生成'
      }
      return map[type] || '处理步骤'
    },
    formatStepStatus(status) {
      const map = {
        done: '完成',
        success: '完成',
        running: '处理中',
        clarification_needed: '待补充',
        failed: '失败'
      }
      return map[status] || '完成'
    },
    escapeHtml(text) {
      return String(text || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;')
    },
    renderRichText(text) {
      const source = String(text || '').replace(/\r\n/g, '\n')
      if (!source.trim()) return ''

      const lines = source.split('\n')
      let html = ''
      let inList = false

      const closeListIfNeeded = () => {
        if (inList) {
          html += '</ul>'
          inList = false
        }
      }

      const renderInline = (value) => this.escapeHtml(value)
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')

      for (const rawLine of lines) {
        const line = rawLine.trim()
        if (!line) {
          closeListIfNeeded()
          continue
        }

        const bulletMatch = line.match(/^([-*•]|\d+\.)\s+(.+)$/)
        if (bulletMatch) {
          if (!inList) {
            html += '<ul>'
            inList = true
          }
          html += `<li>${renderInline(bulletMatch[2])}</li>`
          continue
        }

        closeListIfNeeded()
        html += `<p>${renderInline(line)}</p>`
      }

      closeListIfNeeded()
      return html
    },
    getNodeColor(node) {
      const type = node.type || node.entity_type || ''
      if (type.includes('地区')) return '#7dbb91'
      if (type.includes('温室气体')) return '#f1a66a'
      if (type.includes('措施')) return '#77aee6'
      if (type.includes('作物')) return '#2d5a3b'
      return '#8ca78f'
    },
    scrollToBottom() {
      const container = this.$refs.messagesContainer
      if (container) container.scrollTop = container.scrollHeight
    }
  }
}
</script>

<style scoped>
.agent-container {
  display: flex;
  height: 100vh;
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  overflow: hidden;
  min-width: 0;
}

/* ========== 左侧对话列表 ========== */

/* 对话详情区域 */
.conv-details {
  flex: 1;
  overflow: hidden;
}

.conv-time {
  display: block;
  font-size: 10px;
  color: rgba(255, 255, 255, 0.5);
  margin-top: 2px;
}

/* 三个小点按钮 */
.more-btn {
  background: none !important;
  opacity: 0.6;
}

.more-btn:hover {
  opacity: 1;
  background: none !important;
}

/* 下拉菜单 */
.dropdown {
  position: relative;
}

.dropdown-menu {
  position: absolute;
  right: 0;
  top: 100%;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  min-width: 120px;
  z-index: 100;
  overflow: hidden;
  margin-top: 4px;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  font-size: 12px;
  color: #333;
  cursor: pointer;
  transition: background 0.2s;
}

.dropdown-item:hover {
  background: #f0f0f0;
}

.dropdown-item.danger {
  color: #e74c3c;
}

.dropdown-item.danger:hover {
  background: #fee;
}

/* 置顶对话样式 */
.conversation-item[data-pinned="true"] {
  background: rgba(255, 255, 255, 0.08);
}

.agent-sidebar {
  width: clamp(220px, 16vw, 280px);
  min-width: 220px;
  background: linear-gradient(180deg, #2d5a3b 0%, #1a3a25 100%);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid rgba(255,255,255,0.15);
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.home-btn {
  background: rgba(255,255,255,0.15);
  border: none;
  border-radius: 8px;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: white;
  transition: all 0.2s;
}

.home-btn:hover {
  background: rgba(255,255,255,0.25);
}

.agent-logo {
  width: 34px;
  height: 34px;
  object-fit: contain;
  flex-shrink: 0;
}

.logo-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.logo-text {
  font-size: 18px;
  font-weight: 600;
  color: white;
}

.logo-subtext {
  font-size: 10px;
  line-height: 1.2;
  color: rgba(255, 255, 255, 0.64);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.new-chat-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px;
  background: rgba(255,255,255,0.15);
  border: 1px solid rgba(255,255,255,0.2);
  border-radius: 12px;
  color: white;
  cursor: pointer;
  transition: all 0.2s;
}

.new-chat-btn:hover {
  background: rgba(255,255,255,0.25);
}

.conversation-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.conversation-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  color: rgba(255,255,255,0.85);
}

.conversation-item:hover {
  background: rgba(255,255,255,0.1);
}

.conversation-item.active {
  background: rgba(255,255,255,0.2);
  color: white;
}

.conv-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  overflow: hidden;
}

.conv-title {
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conv-title-input {
  background: rgba(255,255,255,0.2);
  border: none;
  border-radius: 4px;
  padding: 4px 6px;
  color: white;
  font-size: 13px;
  width: 120px;
}

.conv-actions {
  display: flex;
  gap: 6px;
  opacity: 0;
  transition: opacity 0.2s;
}

.conversation-item:hover .conv-actions {
  opacity: 1;
}

.conv-action-btn {
  background: none;
  border: none;
  color: rgba(255,255,255,0.6);
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
}

.conv-action-btn:hover {
  background: rgba(255,255,255,0.2);
  color: white;
}

.conv-action-btn.delete:hover {
  color: #ff6b6b;
}

.sidebar-footer {
  padding: 16px 20px;
  border-top: 1px solid rgba(255,255,255,0.1);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-avatar {
  width: 36px;
  height: 36px;
  background: #c8e6c9;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  color: #2d5a3b;
}

.user-name {
  color: white;
  font-size: 14px;
  font-weight: 500;
}

.user-plan {
  color: #ffd93d;
  font-size: 11px;
}

/* ========== 中间对话区 ========== */
.agent-chat {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: white;
  margin: 16px;
  border-radius: 20px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.08);
  overflow: hidden;
}

.chat-header {
  padding: 20px 24px;
  border-bottom: 1px solid #e8ecef;
  background: #f8faf8;
}

.chat-header h2 {
  margin: 0 0 6px;
  font-size: 20px;
  color: #2d5a3b;
}

.chat-header p {
  margin: 0;
  font-size: 13px;
  color: #8892a0;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.empty-chat {
  text-align: center;
  padding: 80px 20px;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-title {
  font-size: 18px;
  font-weight: 500;
  color: #5a7a5a;
  margin-bottom: 8px;
}

.empty-desc {
  font-size: 14px;
  color: #9aae9a;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #c8e6c9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  color: #2d5a3b;
  flex-shrink: 0;
}

.message.user .message-avatar {
  background: #c8e6c9;
  color: #2d5a3b;
}

.message-content {
  max-width: 70%;
}

.message.user .message-content {
  background: #c8e6c9;
  color: #2d5a3b;
  padding: 10px 16px;
  border-radius: 18px;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-content {
  background: #f0f5f0;
  padding: 10px 16px;
  border-radius: 18px;
  border-bottom-left-radius: 4px;
}

.message-text {
  line-height: 1.5;
  font-size: 14px;
  white-space: pre-wrap;
}

.rich-text :deep(p) {
  margin: 0 0 8px;
}

.rich-text :deep(p:last-child) {
  margin-bottom: 0;
}

.rich-text :deep(ul) {
  margin: 0;
  padding-left: 18px;
}

.rich-text :deep(li) {
  margin: 0 0 6px;
}

.rich-text :deep(li:last-child) {
  margin-bottom: 0;
}

.rich-text :deep(strong) {
  font-weight: 700;
  color: #223f2c;
}

.rich-text :deep(code) {
  padding: 1px 6px;
  border-radius: 6px;
  background: rgba(45, 90, 59, 0.08);
  font-size: 12px;
  color: #23402d;
}

.message-text.streaming::after {
  content: '';
  display: inline-block;
  width: 1px;
  height: 1.1em;
  margin-left: 2px;
  vertical-align: -2px;
  background: #2d5a3b;
  animation: typing-caret 0.9s steps(1) infinite;
}

.thinking-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
}

.thinking-indicator .dot {
  width: 8px;
  height: 8px;
  background: #2d5a3b;
  border-radius: 50%;
  animation: thinking 1.4s infinite;
}

.thinking-indicator .dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-indicator .dot:nth-child(3) { animation-delay: 0.4s; }

.thinking-text {
  font-size: 13px;
  color: #5a7a5a;
  margin-left: 6px;
}

@keyframes thinking {
  0%, 60%, 100% { transform: scale(0.8); opacity: 0.5; }
  30% { transform: scale(1.2); opacity: 1; }
}

@keyframes typing-caret {
  0%, 48% { opacity: 1; }
  50%, 100% { opacity: 0; }
}

.message-blocks {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.answer-block {
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(255,255,255,0.72);
  border: 1px solid rgba(45, 90, 59, 0.12);
}

.answer-block-title {
  font-size: 12px;
  font-weight: 700;
  color: #2d5a3b;
  margin-bottom: 4px;
}

.answer-block-content {
  font-size: 12px;
  line-height: 1.55;
  color: #39503d;
}

/* 输入区域 */
.chat-input-area {
  padding: 16px 20px;
  border-top: 1px solid #e8ecef;
  background: #fafbfa;
}

.quick-questions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
  align-items: center;
}

.quick-questions-label {
  font-size: 12px;
  font-weight: 700;
  color: #6b7f70;
  margin-right: 2px;
}

.quick-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f3f8f3;
  border: 1px solid #d5e6d5;
  border-radius: 999px;
  font-size: 12px;
  color: #2d5a3b;
  cursor: pointer;
  transition: all 0.2s;
  max-width: min(100%, 320px);
  text-align: left;
}

.quick-btn:hover {
  background: #2d5a3b;
  color: white;
  border-color: #2d5a3b;
  transform: translateY(-1px);
  box-shadow: 0 8px 18px rgba(45, 90, 59, 0.12);
}

.quick-btn-tag {
  flex: 0 0 auto;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(45, 90, 59, 0.08);
  color: #2d5a3b;
  font-size: 11px;
  font-weight: 700;
}

.quick-btn:hover .quick-btn-tag {
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
}

.quick-btn-text {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  line-height: 1.45;
}

.input-wrapper {
  background: white;
  border: 1px solid #c8dcc8;
  border-radius: 20px;
  overflow: hidden;
  transition: all 0.2s;
}

.input-wrapper:focus-within {
  border-color: #2d5a3b;
  box-shadow: 0 0 0 2px rgba(45,90,59,0.1);
}

.input-container {
  display: flex;
  align-items: flex-end;
  padding: 10px 12px;
}

.input-container textarea {
  flex: 1;
  border: none;
  padding: 8px 0;
  font-family: inherit;
  font-size: 14px;
  resize: none;
  outline: none;
  min-height: 56px;
  max-height: 120px;
}

.input-container textarea:disabled {
  background: transparent;
  color: #8ba08d;
  cursor: not-allowed;
}

.input-actions {
  display: flex;
  margin-left: 8px;
}

.send-btn {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #2d5a3b;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  transition: all 0.2s;
}

.send-btn:hover:not(:disabled) {
  background: #1a3a25;
  transform: scale(1.05);
}

.send-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.send-btn svg {
  color: white;
}

/* ========== 右侧面板 ========== */
.agent-sidepanel {
  width: clamp(300px, 24vw, 380px);
  min-width: 300px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px 16px 16px 0;
  flex-shrink: 0;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scroll-padding-bottom: 16px;
}

.panel-section {
  background: white;
  border-radius: 20px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  overflow: hidden;
  flex: 0 0 auto;
  min-height: 0;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 14px 16px;
  background: #f8faf8;
  border-bottom: 1px solid #e0ece0;
}

.section-header span {
  font-size: 14px;
  font-weight: 600;
  color: #2d5a3b;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.graph-preview-btn {
  border: 1px solid #d7e8db;
  background: #f7fbf7;
  color: #2d5a3b;
  border-radius: 999px;
  padding: 4px 10px;
  font-size: 12px;
  line-height: 1.2;
  cursor: pointer;
  transition: all 0.2s;
}

.graph-preview-btn:hover {
  background: #edf7ef;
}

.debug-tools {
  margin-left: auto;
  display: flex;
  gap: 6px;
}

.debug-btn {
  background: #e8f0e8;
  border: none;
  border-radius: 6px;
  padding: 4px 8px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.debug-btn:hover {
  background: #2d5a3b;
  color: white;
}

.graph-section {
  min-height: 360px;
  display: flex;
  flex-direction: column;
}

.graph-container {
  flex: 1;
  padding: 14px 16px 16px;
  min-height: 280px;
  cursor: zoom-in;
}

.graph-summary-card {
  height: 100%;
  min-height: 248px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px;
  border-radius: 16px;
  background: linear-gradient(180deg, rgba(245, 250, 246, 0.96), rgba(239, 247, 240, 0.92));
  border: 1px solid #e0ebe2;
}

.graph-summary-top {
  display: flex;
  align-items: stretch;
  justify-content: space-between;
  gap: 12px;
}

.graph-focus-block {
  flex: 1;
  min-width: 0;
}

.graph-summary-label {
  font-size: 12px;
  color: #6c8572;
  margin-bottom: 6px;
}

.graph-focus-name {
  font-size: 20px;
  line-height: 1.3;
  font-weight: 700;
  color: #24422e;
  word-break: break-word;
}

.graph-stats {
  display: flex;
  gap: 10px;
}

.graph-stat-item {
  min-width: 68px;
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(255,255,255,0.9);
  border: 1px solid #e0ebe2;
  text-align: center;
}

.graph-stat-value {
  display: block;
  font-size: 18px;
  font-weight: 700;
  color: #24422e;
}

.graph-stat-label {
  display: block;
  margin-top: 4px;
  font-size: 11px;
  color: #6f8674;
}

.graph-summary-text {
  font-size: 13px;
  line-height: 1.65;
  color: #4d6654;
}

.graph-node-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.graph-node-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(255,255,255,0.92);
  border: 1px solid #dbe8de;
  font-size: 12px;
  color: #2f4a37;
}

.graph-node-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.graph-relation-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.graph-relation-item {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(255,255,255,0.86);
  border: 1px solid #e1ece3;
  font-size: 12px;
  line-height: 1.5;
  color: #35503d;
}

.graph-relation-entity,
.graph-relation-name {
  min-width: 0;
  word-break: break-word;
}

.graph-relation-name {
  color: #2d5a3b;
  font-weight: 600;
}

.graph-relation-arrow {
  color: #8aa28f;
  flex-shrink: 0;
}

.graph-compact-hint {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 4px;
}

.graph-compact-title {
  font-size: 14px;
  font-weight: 600;
  color: #24422e;
}

.graph-compact-text {
  font-size: 12px;
  line-height: 1.6;
  color: #587161;
}

.graph-compact-btn {
  align-self: flex-start;
  border: 1px solid #cfe3d3;
  background: #eff8f1;
  color: #2d5a3b;
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  cursor: pointer;
}

.graph-preview-mask {
  position: fixed;
  inset: 0;
  background: rgba(18, 32, 24, 0.52);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 3000;
  padding: 24px;
}

.graph-preview-dialog {
  width: min(1100px, 92vw);
  height: min(760px, 88vh);
  background: #ffffff;
  border-radius: 24px;
  box-shadow: 0 20px 80px rgba(16, 28, 20, 0.26);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.graph-preview-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 22px;
  border-bottom: 1px solid #edf3ed;
}

.graph-preview-title {
  font-size: 16px;
  font-weight: 700;
  color: #1f3d2a;
}

.graph-preview-close {
  border: 1px solid #d8e5db;
  background: #f7fbf7;
  color: #2d5a3b;
  border-radius: 999px;
  padding: 6px 12px;
  cursor: pointer;
}

.graph-preview-body {
  flex: 1;
  min-height: 0;
  padding: 18px;
}

.graph-preview-chart {
  width: 100%;
  height: 100%;
  min-height: 420px;
}

.empty-graph, .empty-reasoning, .empty-evidence, .empty-calculation {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  color: #9aae9a;
  font-size: 13px;
  text-align: center;
}

.debug-info {
  padding: 8px 12px;
  background: #f5f5f5;
  border-top: 1px solid #e0ece0;
  font-size: 11px;
}

.debug-info details summary {
  cursor: pointer;
  color: #2d5a3b;
}

.debug-info pre {
  margin: 8px 0 0;
  padding: 8px;
  background: #eee;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 10px;
}

.reasoning-section {
  display: flex;
  flex-direction: column;
  min-height: 320px;
}

.evidence-container,
.calculation-container {
  padding: 16px;
}

.evidence-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 280px;
  overflow-y: auto;
}

.evidence-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.evidence-group-collapsible {
  border: 1px solid #e3ebe3;
  border-radius: 14px;
  background: #fafcfa;
  padding: 8px;
}

.evidence-group-title {
  font-size: 12px;
  font-weight: 700;
  color: #2b4a34;
  letter-spacing: 0;
}

.evidence-group-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  border: none;
  background: transparent;
  padding: 2px 2px 0;
  cursor: pointer;
  text-align: left;
}

.evidence-group-toggle-text {
  flex-shrink: 0;
  font-size: 12px;
  color: #5c725f;
}

.evidence-group-body {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.evidence-card {
  border: 1px solid #e0ece0;
  border-radius: 14px;
  padding: 12px;
  background: #fbfdfb;
  position: relative;
}

.evidence-card-strong {
  border-color: #bcd9c1;
  background: linear-gradient(180deg, #fbfefb 0%, #f3faf3 100%);
}

.evidence-card-medium {
  border-color: #d6e5d7;
  background: #fbfdfb;
}

.evidence-card-weak {
  border-color: #e7ece7;
  background: #fcfdfc;
}

.evidence-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}

.evidence-top-main {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.evidence-title {
  font-size: 13px;
  font-weight: 700;
  color: #254b31;
}

.evidence-meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.evidence-level,
.evidence-type,
.evidence-tag {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  line-height: 1.4;
  flex-shrink: 0;
}

.evidence-level-strong {
  background: #dff3e2;
  color: #215a33;
}

.evidence-level-medium {
  background: #eef4ef;
  color: #4f6855;
}

.evidence-level-weak {
  background: #f3f4f3;
  color: #748074;
}

.evidence-type {
  background: #eef6ef;
  color: #47614d;
}

.evidence-tag {
  background: #edf6ee;
  color: #2d5a3b;
}

.evidence-text {
  font-size: 13px;
  line-height: 1.55;
  color: #405040;
}

.evidence-condition,
.evidence-source {
  margin-top: 8px;
  font-size: 12px;
  color: #748574;
}

.evidence-source-row {
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.evidence-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #2b6a45;
  text-decoration: none;
  font-weight: 600;
}

.evidence-link:hover {
  color: #1f5235;
  text-decoration: underline;
}

.calculation-value {
  font-size: 24px;
  font-weight: 700;
  color: #20492e;
}

.calculation-kind,
.calculation-operator {
  font-size: 12px;
  color: #708470;
  margin-bottom: 8px;
}

.calculation-unit {
  margin-left: 6px;
  font-size: 13px;
  font-weight: 500;
  color: #617561;
}

.calculation-formula,
.calculation-description {
  margin-top: 8px;
  font-size: 13px;
  line-height: 1.5;
  color: #4a5c4a;
}

.calculation-error {
  font-size: 13px;
  line-height: 1.6;
  color: #a04646;
}

.reasoning-container {
  padding: 16px;
  overflow-y: auto;
  max-height: 360px;
}

.reasoning-step {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.step-marker {
  width: 24px;
  height: 24px;
  background: #2d5a3b;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: bold;
  flex-shrink: 0;
}

.step-marker.failed {
  background: #c45d5d;
}

.step-marker.clarification_needed {
  background: #d48f2f;
}

.step-main {
  flex: 1;
  min-width: 0;
}

.step-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.step-type,
.step-status {
  font-size: 11px;
  line-height: 1;
  padding: 4px 8px;
  border-radius: 999px;
}

.step-type {
  background: #edf6ee;
  color: #2d5a3b;
}

.step-status {
  background: #eef2ee;
  color: #5d705d;
}

.step-status.failed {
  background: #f8e3e3;
  color: #a04646;
}

.step-status.clarification_needed {
  background: #fff0d7;
  color: #a76b00;
}

.step-title {
  font-size: 13px;
  font-weight: 600;
  color: #24422e;
  margin-bottom: 4px;
}

.step-content {
  font-size: 13px;
  line-height: 1.5;
  color: #444;
}

/* 滚动条 */
.chat-messages::-webkit-scrollbar,
.conversation-list::-webkit-scrollbar,
.agent-sidepanel::-webkit-scrollbar,
.reasoning-container::-webkit-scrollbar,
.evidence-container::-webkit-scrollbar {
  width: 4px;
}

.chat-messages::-webkit-scrollbar-track,
.conversation-list::-webkit-scrollbar-track,
.agent-sidepanel::-webkit-scrollbar-track,
.reasoning-container::-webkit-scrollbar-track,
.evidence-container::-webkit-scrollbar-track {
  background: #e8ece8;
}

.chat-messages::-webkit-scrollbar-thumb,
.conversation-list::-webkit-scrollbar-thumb,
.agent-sidepanel::-webkit-scrollbar-thumb,
.reasoning-container::-webkit-scrollbar-thumb {
  background: #b0c4b0;
  border-radius: 4px;
}

@media (max-width: 1440px) {
  .agent-sidepanel {
    width: 320px;
    min-width: 320px;
  }

  .agent-sidebar {
    width: 240px;
    min-width: 240px;
  }

  .graph-container {
    height: 228px;
    min-height: 228px;
  }

  .reasoning-container {
    max-height: 320px;
  }
}

@media (max-width: 1200px) {
  .agent-sidebar {
    width: 200px;
    min-width: 200px;
  }

  .agent-sidepanel {
    width: 284px;
    min-width: 284px;
    gap: 12px;
  }

  .agent-chat {
    margin: 12px;
    border-radius: 16px;
  }

  .panel-section {
    border-radius: 16px;
  }

  .graph-container {
    height: 210px;
    min-height: 210px;
  }
}

@media (max-width: 1280px) {
  .agent-container {
    display: grid;
    grid-template-columns: 200px minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr) auto;
    overflow-y: auto;
    overflow-x: hidden;
  }

  .agent-sidebar {
    grid-column: 1;
    grid-row: 1 / span 2;
    width: auto;
    min-width: 0;
    min-height: 100vh;
  }

  .agent-chat {
    grid-column: 2;
    grid-row: 1;
    margin: 12px 12px 0;
    min-height: 0;
  }

  .agent-sidepanel {
    grid-column: 2;
    grid-row: 2;
    width: auto;
    min-width: 0;
    padding: 12px;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
    overflow: visible;
  }

  .graph-section,
  .reasoning-section {
    grid-column: 1 / -1;
  }

  .reasoning-container {
    max-height: 260px;
  }
}

@media (max-width: 960px) {
  .agent-container {
    display: block;
    height: auto;
    min-height: 100vh;
    overflow: auto;
  }

  .agent-sidebar,
  .agent-chat,
  .agent-sidepanel {
    width: auto;
    min-width: 0;
  }

  .agent-sidebar {
    min-height: auto;
  }

  .agent-chat {
    margin: 12px;
  }

  .agent-sidepanel {
    display: flex;
    padding: 0 12px 12px;
  }

  .graph-container {
    height: auto;
    min-height: 0;
    padding: 16px;
  }

  .graph-chart {
    display: none;
  }

  .graph-compact-hint {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 4px 0;
  }
}
</style>
