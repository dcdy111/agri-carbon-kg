/**
 * Agent API：统一从 Spring Boot 后端出口请求，再由后端代理到 Flask agent_service。
 */
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

function ensureSuccess(data, fallbackMessage) {
  if (!data || data.success !== true || data.data == null) {
    throw new Error((data && data.error) || fallbackMessage)
  }
  return data.data
}

function normalizeAssistantMeta(meta) {
  const raw = meta || {}
  const reasoning = raw.reasoningChain || raw.reasoning_chain || {}
  return {
    graph: raw.graph || null,
    reasoningChain: Array.isArray(raw.reasoningChain)
      ? raw.reasoningChain
      : (Array.isArray(reasoning.display_steps) ? reasoning.display_steps : []),
    evidence: Array.isArray(raw.evidence) ? raw.evidence : [],
    calculation: raw.calculation || null,
    answerBlocks: Array.isArray(raw.answerBlocks)
      ? raw.answerBlocks
      : (Array.isArray(raw.answer_blocks) ? raw.answer_blocks : []),
    memory: raw.memory || null,
    ontologyPayload: raw.ontologyPayload || raw.ontology_payload || null,
    timings: raw.timings || null
  }
}

export async function sendToAgent(question, options = {}) {
  const payload = {
    message: question || '',
    session_id: options.sessionId ? String(options.sessionId) : undefined,
    context_docs: options.contextDocs || undefined,
    user_key: options.userKey ? String(options.userKey) : undefined,
    session_title: options.sessionTitle ? String(options.sessionTitle) : undefined
  }

  const { data } = await axios.post(`${API_BASE}${API_PATHS.AGENT_CHAT}`, payload)
  const agentData = ensureSuccess(data, 'Agent 返回结果为空')
  const graph = agentData.graph || null
  const reasoning = agentData.reasoning_chain || {}

  return {
    intent: agentData.intent || '',
    response: agentData.response || '',
    graph,
    graphData: graph && graph.knowledge_graph ? graph.knowledge_graph : null,
    calculation: agentData.calculation || null,
    reasoningChain: Array.isArray(reasoning.display_steps) ? reasoning.display_steps : [],
    reasoningRaw: reasoning,
    evidence: Array.isArray(agentData.evidence) ? agentData.evidence : [],
    answerBlocks: Array.isArray(agentData.answer_blocks) ? agentData.answer_blocks : [],
    ontologyPayload: agentData.ontology_payload || null,
    memory: agentData.memory || null,
    normalizer: agentData.normalizer || null,
    subAgents: agentData.sub_agents || {}
  }
}

export async function fetchAgentHistory(sessionId) {
  const { data } = await axios.get(`${API_BASE}${API_PATHS.AGENT_HISTORY}`, {
    params: { session_id: sessionId }
  })
  const payload = ensureSuccess(data, 'Agent 历史为空')
  const messages = Array.isArray(payload.messages) ? payload.messages : []
  return messages.map(item => ({
    role: item.role,
    content: item.content || '',
    timestamp: item.created_at || null,
    meta: item.role === 'assistant' ? normalizeAssistantMeta(item.meta) : item.meta || null
  }))
}

export async function fetchAgentSessions(userKey) {
  const { data } = await axios.get(`${API_BASE}${API_PATHS.AGENT_SESSIONS}`, {
    params: { user_key: userKey }
  })
  const payload = ensureSuccess(data, 'Agent 会话列表为空')
  return Array.isArray(payload.sessions) ? payload.sessions : []
}

export async function saveAgentSession({ sessionId, userKey, title }) {
  const { data } = await axios.post(`${API_BASE}${API_PATHS.AGENT_SESSION_SAVE}`, {
    session_id: sessionId,
    user_key: userKey,
    title
  })
  return ensureSuccess(data, '保存 Agent 会话失败')
}

export async function deleteAgentSession({ sessionId, userKey }) {
  const { data } = await axios.post(`${API_BASE}${API_PATHS.AGENT_SESSION_DELETE}`, {
    session_id: sessionId,
    user_key: userKey
  })
  return ensureSuccess(data, '删除 Agent 会话失败')
}
