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
          <svg width="28" height="28" viewBox="0 0 32 32" fill="none">
            <path d="M16 2L4 10L16 18L28 10L16 2Z" stroke="#fff" stroke-width="1.5" fill="none"/>
            <path d="M4 16L16 24L28 16" stroke="#fff" stroke-width="1.5" fill="none"/>
            <path d="M4 22L16 30L28 22" stroke="#fff" stroke-width="1.5" fill="none"/>
          </svg>
          <span class="logo-text">智禾碳枢</span>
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
        <h2>AI 智能助手</h2>
        <p>支持碳汇计算、碳排放分析、农业知识问答</p>
      </div>

      <div class="chat-messages" ref="messagesContainer">
        <div v-if="currentMessages.length === 0" class="empty-chat">
          <div class="empty-icon">💬</div>
          <div class="empty-title">开始对话</div>
          <div class="empty-desc">输入问题，AI 智能助手为您解答</div>
        </div>
        <div v-for="(msg, idx) in currentMessages" :key="idx" class="message" :class="msg.role">
          <div class="message-avatar">{{ msg.role === 'user' ? meInitial : 'AI' }}</div>
          <div class="message-content">
            <div class="message-text" :class="{ streaming: !!msg.isStreaming }">{{ msg.content }}</div>
            <div v-if="msg.role === 'assistant' && msg.meta && msg.meta.answerBlocks && msg.meta.answerBlocks.length" class="message-blocks">
              <div
                v-for="(block, blockIdx) in msg.meta.answerBlocks"
                :key="`${idx}-${blockIdx}`"
                class="answer-block"
                :class="`answer-block-${block.type || 'default'}`"
              >
                <div class="answer-block-title">{{ block.title || '结果' }}</div>
                <div class="answer-block-content">{{ block.content }}</div>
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
              <span class="thinking-text">正在思考...</span>
            </div>
          </div>
        </div>
      </div>

      <div class="chat-input-area">
        <div class="quick-questions" v-if="quickQuestions.length">
          <button 
            v-for="q in quickQuestions" 
            :key="q"
            class="quick-btn"
            @click="sendQuickQuestion(q)"
          >
            {{ q }}
          </button>
        </div>

        <div class="input-wrapper">
          <div class="input-container">
              <textarea
                v-model="userInput"
                @keydown.enter.prevent="sendMessage"
                placeholder="输入您的问题... (按 Enter 发送)"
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
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2d5a3b" stroke-width="1.5">
            <circle cx="12" cy="12" r="3" stroke="currentColor"/>
            <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M19.07 4.93l-2.12 2.12M7.05 16.95l-2.12 2.12" stroke="currentColor"/>
          </svg>
          <span>实时知识图谱</span>
        </div>
        <div class="graph-container" v-if="currentGraphData">
          <div ref="graphChart" class="graph-chart"></div>
        </div>
        <div v-else class="empty-graph">
          <span>发送消息后，知识图谱将在此显示</span>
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
          <div class="evidence-card" v-for="(item, idx) in currentEvidence" :key="idx">
            <div class="evidence-top">
              <span class="evidence-title">{{ item.title }}</span>
              <span class="evidence-tag" v-if="item.tag">{{ item.tag }}</span>
            </div>
            <div class="evidence-text">{{ item.text }}</div>
            <div class="evidence-source" v-if="item.source">来源：{{ item.source }}</div>
          </div>
        </div>
        <div v-else class="empty-evidence">
          <span>发送消息后，证据支撑将在此显示</span>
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
          <span>当前问答无计算结果</span>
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
          <span>发送消息后，推理过程将在此显示</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'
import { adminAuthHeaders } from '@/utils/adminAuth.js'
import { sendToAgent } from '@/utils/agentApi'

const STORAGE_KEY = 'agent_conversations'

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
      graphChart: null,
      streamTimer: null,
      quickQuestions: [
        '西南地区单季稻甲烷排放因子是多少？',
        '重庆100亩水稻产量5000kg的碳汇量是多少？',
        '秸秆还田为什么能提升农业碳汇？'
      ],
      meName: '',
      meTier: '',
      meInitial: '访'
    }
  },
  computed: {
    currentMessages() {
      const chat = this.conversations.find(c => c.id === this.currentChatId)
      return chat ? chat.messages : []
    }
  },
  mounted() {
    this.loadConversations()
    if (this.conversations.length === 0) {
      this.createNewChat()
    }
    this.fetchMe()
  },
  beforeUnmount() {
    this.clearStreamTimer()
  },
  methods: {
    clearStreamTimer() {
      if (this.streamTimer) {
        clearInterval(this.streamTimer)
        this.streamTimer = null
      }
      this.isStreaming = false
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
          if (this.currentGraphData) {
            this.$nextTick(() => this.renderGraph())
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
        const token = sessionStorage.getItem('access_token')
        if (!token) return
        const { data: resp } = await axios.get(`${API_BASE}${API_PATHS.USER_ME}`, { headers: adminAuthHeaders() })
        if (resp.code !== 0 || !resp.data) return
        const d = resp.data
        if (d.realname && String(d.realname).trim()) {
          this.meName = String(d.realname).trim()
          this.meInitial = this.meName.charAt(0)
        } else if (d.account) {
          this.meName = d.account
          this.meInitial = String(d.account).charAt(0) || '访'
        }
        const tier = d.tier
        if (tier === 'FREE' || tier === 'free') this.meTier = '免费会员'
        else if (tier) this.meTier = String(tier)
      } catch (_) { /* 未登录 */ }
    },
    goBack() {
      this.$router.push('/userhome/welcome')
    },
    loadConversations() {
      const saved = localStorage.getItem(STORAGE_KEY)
      if (saved) {
        this.conversations = JSON.parse(saved)
      } else {
        this.conversations = [{
          id: createChatSessionId(),
        title: '新对话',
        messages: [],
        createdAt: new Date().toISOString(),
        panelState: null
      }]
      }
      this.currentChatId = this.conversations[0]?.id || null
      this.applyLatestPanelData(this.conversations[0] || null)
    },
    saveConversations() {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.conversations))
    },
    createNewChat() {
      this.clearStreamTimer()
      const newChat = {
        id: createChatSessionId(),
        title: '新对话',
        messages: [],
        createdAt: new Date().toISOString(),
        panelState: null
      }
      this.conversations.unshift(newChat)
      this.currentChatId = newChat.id
      this.currentGraphData = null
      this.currentReasoningChain = null
      this.currentEvidence = []
      this.currentCalculation = null
      this.saveConversations()
    },
    switchChat(chatId) {
      this.clearStreamTimer()
      this.currentChatId = chatId
      const chat = this.conversations.find(c => c.id === chatId)
      this.applyLatestPanelData(chat)
      this.saveConversations()
    },
    startEditChat(chat) {
      chat.editing = true
      this.saveConversations()
    },
    saveEditChat(chat) {
      chat.editing = false
      if (!chat.title.trim()) chat.title = '新对话'
      this.saveConversations()
    },
    deleteChat(chatId) {
      if (this.conversations.length === 1) {
        this.createNewChat()
      }
      const index = this.conversations.findIndex(c => c.id === chatId)
      if (index !== -1) {
        this.conversations.splice(index, 1)
        if (this.currentChatId === chatId) {
          this.currentChatId = this.conversations[0]?.id || null
        }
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
      this.saveConversations()
      this.$nextTick(() => this.scrollToBottom())

      try {
        const response = await sendToAgent(question, { sessionId: currentChat.id })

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
          content: '抱歉，处理请求时出现错误，请稍后重试。'
        })
        this.saveConversations()
      } finally {
        this.loading = false
        this.$nextTick(() => this.scrollToBottom())
      }
    },
    renderGraph() {
      if (!this.$refs.graphChart || !this.currentGraphData || !this.currentGraphData.knowledge_graph) return
      if (this.graphChart) this.graphChart.dispose()
      
      const graph = this.currentGraphData.knowledge_graph || {}
      const nodes = (graph.nodes || []).map(node => ({
        ...node,
        value: node.type || node.entity_type || '',
        symbolSize: node.symbolSize || (node.is_focus ? 58 : 34),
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
          color: '#24422e',
          fontSize: node.is_focus ? 15 : 12,
          fontWeight: node.is_focus ? 700 : 500,
          width: node.is_focus ? 84 : 72,
          overflow: 'truncate',
          lineHeight: 16,
          backgroundColor: 'rgba(255,255,255,0.86)',
          padding: [3, 6],
          borderRadius: 8
        }
      }))
      const links = graph.links || graph.edges || []

      this.graphChart = echarts.init(this.$refs.graphChart)
      const option = {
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
          layout: 'force',
          data: nodes,
          links,
          roam: true,
          draggable: true,
          labelLayout: {
            hideOverlap: true,
            moveOverlap: 'shiftY'
          },
          label: {
            position: 'right',
            distance: 8
          },
          edgeSymbol: ['none', 'arrow'],
          edgeSymbolSize: 7,
          lineStyle: { color: '#a6bca8', curveness: 0.26, width: 1.3, opacity: 0.78 },
          edgeLabel: {
            show: false
          },
          emphasis: {
            focus: 'adjacency',
            lineStyle: { width: 2.4, opacity: 0.95 },
            label: { show: true }
          },
          force: {
            repulsion: 1080,
            edgeLength: [130, 210],
            gravity: 0.04,
            friction: 0.18
          },
          scaleLimit: { min: 0.6, max: 2.2 }
        }]
      }
      this.graphChart.setOption(option)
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
      if (this.currentGraphData) {
        this.$nextTick(() => this.renderGraph())
      }
    },
    formatPanelValue(value) {
      if (typeof value === 'number') return value.toFixed(2)
      return value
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
  width: 280px;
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

.logo-text {
  font-size: 18px;
  font-weight: 600;
  color: white;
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
}

.quick-btn {
  padding: 6px 14px;
  background: #e8f0e8;
  border: 1px solid #c8dcc8;
  border-radius: 20px;
  font-size: 12px;
  color: #2d5a3b;
  cursor: pointer;
  transition: all 0.2s;
}

.quick-btn:hover {
  background: #2d5a3b;
  color: white;
  border-color: #2d5a3b;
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
  width: 380px;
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
}

.section-header {
  display: flex;
  align-items: center;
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
  min-height: 340px;
  display: flex;
  flex-direction: column;
}

.graph-container {
  flex: 1;
  padding: 12px;
  height: 280px;
  min-height: 280px;
}

.graph-chart {
  width: 100%;
  height: 100%;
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

.evidence-card {
  border: 1px solid #e0ece0;
  border-radius: 14px;
  padding: 12px;
  background: #fbfdfb;
}

.evidence-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}

.evidence-title {
  font-size: 13px;
  font-weight: 600;
  color: #254b31;
}

.evidence-tag {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 999px;
  background: #edf6ee;
  color: #2d5a3b;
  font-size: 11px;
}

.evidence-text {
  font-size: 13px;
  line-height: 1.55;
  color: #405040;
}

.evidence-source {
  margin-top: 8px;
  font-size: 12px;
  color: #748574;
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
  .agent-container {
    min-width: 1380px;
  }

  .agent-sidepanel {
    width: 360px;
  }

  .graph-container {
    height: 260px;
    min-height: 260px;
  }

  .reasoning-container {
    max-height: 320px;
  }
}
</style>
