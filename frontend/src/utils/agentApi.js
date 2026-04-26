/**
 * Agent API：统一从 Spring Boot 后端出口请求，再由后端代理到 Flask agent_service。
 */
import axios from 'axios'
import { API_BASE, API_PATHS } from '@/config/api.js'

export async function sendToAgent(question, options = {}) {
  const payload = {
    message: question || '',
    session_id: options.sessionId ? String(options.sessionId) : undefined,
    context_docs: options.contextDocs || undefined
  }

  const { data } = await axios.post(`${API_BASE}${API_PATHS.AGENT_CHAT}`, payload)
  if (!data || data.success !== true || !data.data) {
    throw new Error((data && data.error) || 'Agent 返回结果为空')
  }

  const agentData = data.data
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
