/**
 * Agent API：调用后端同步问答（与旧 mock 规则一致，便于后续替换大模型）。
 */
import axios from 'axios'
import { API_BASE } from '@/config/api.js'

export async function sendToAgent(question, files = []) {
  const fileNames =
    files && files.length > 0 ? files.map((f) => f && f.name).filter(Boolean) : []
  const { data } = await axios.post(`${API_BASE}/api/v1/agent/chat`, {
    question: question || '',
    fileNames
  })

  const graph = data.graph || (data.graphData ? { knowledge_graph: data.graphData } : null)
  const reasoningChain = Array.isArray(data.reasoning_chain)
    ? data.reasoning_chain
    : Array.isArray(data.reasoningChain)
      ? data.reasoningChain
      : []

  return {
    type: data.type || 'qa',
    content: data.response || data.content || '',
    response: data.response || data.content || '',
    graph,
    graphData: graph && graph.knowledge_graph ? graph.knowledge_graph : data.graphData,
    calculation: data.calculation || null,
    reasoningChain,
    evidence: Array.isArray(data.evidence) ? data.evidence : [],
    answerBlocks: Array.isArray(data.answer_blocks) ? data.answer_blocks : []
  }
}
